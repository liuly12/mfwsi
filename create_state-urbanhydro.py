# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:32:49 2026

@author: leyan
"""

# %%
from core.templates import StateTemplate
from core.factory import StateBuilder
import core.utilities as utilities
# %%
################################
# 例1.3 impervious surface
################################
statetemplate = StateTemplate(class_name='ImperviousLand', base_class='LandUnit')

# ===== 状态 =====
statetemplate.add_attr(attr_name='depression_storage', attr_type='states',
                       attr_value={'_class': 'OpenSurfaceTank', 'init_config': {'area': utilities.DeferredExpr("{self.area}", depends=["self.area"]),
                                                                                'depth': utilities.DeferredExpr("{self.depression_storage_depth}", depends=["self.depression_storage_depth"])},
                                   'acquire_keys': {('ImperviousLand', 'potential_et'): 'potential_et',
                                                     ('ImperviousLand', 'rainfall'): 'inflow',
                                                     }
                                   },
                       attr_unit='-', attr_doc='地表洼蓄/积水量')
# ===== 参数 =====
statetemplate.add_attr(attr_name='depression_storage_depth', attr_type='parameters',
                       attr_value=0.002, attr_unit='m',
                       attr_doc='洼蓄深度容量，典型值 1.5~3 mm，不透水地表取低值')
statetemplate.add_attr(attr_name='evaporation_reduction_factor', attr_type='parameters',
                       attr_value=0.5, attr_unit='(0~1)',
                       attr_doc='地表蒸发折减系数，不透水地表蒸发能力弱于水面蒸发')

def calculate_potential_et(self):
    """
    不透水地表产流计算
    逻辑：降雨 → 填充洼蓄 → 产流 → 蒸发
    """
    potential_et = self.reference_et.copy()
    potential_et.remove_proportion(potential_et.volume * (1 - self.evaporation_reduction_factor)) # [m3]
    self.publish(('ImperviousLand', 'potential_et'), potential_et, self._bulletinboard)
    
def assign_runoffs(self):
    """赋值出流"""
    self.actual_et = self.depression_storage.actual_et
    self.surface_runoff = self.depression_storage.outflow
    self.subsurface_runoff.empty()
    self.percolation.empty()

statetemplate.add_behaviours(behaviour_type='run_behaviours',
                              behaviours=[calculate_potential_et, assign_runoffs])
statetemplate.set_behaviour_running_order(['calculate_potential_et', 'state:depression_storage', 'assign_runoffs'])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('LandUnit', 'lib.states.landunits.landunit', 'LandUnit')
statetemplate.dep_manager.register('OpenSurfaceTank', 'lib.nodes.opensurfacetank', 'OpenSurfaceTank')
ImperviousLand = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(ImperviousLand, folder_path = 'lib/states/landunits')
StateBuilder.clean_dynamic_module('ImperviousLand')
# %%
################################
# 例1.2 Households（生活污水生成模块）
################################
statetemplate = StateTemplate(class_name='Households', base_class='ContainerState')

# ===== 状态 =====
statetemplate.add_attr('storage', 'states',
                       {'_class': 'WaterParcel', 'init_config': {}},
                       'm³', '暂无实际蓄水（占位，保持一致性）')

# ===== 参数 =====
statetemplate.add_attr('population', 'parameters',
                       1000, 'capita', '服务人口')
statetemplate.add_attr('per_capita_water_use', 'parameters',
                       150, 'L/capita/day', '人均用水量')
statetemplate.add_attr('return_factor', 'parameters',
                       0.9, '(0~1)', '用水→排水系数（0.8=80%的水变成污水）')
# ===== 输出 =====
statetemplate.add_attr('wastewater', 'outputs',
                       {'_class': 'WaterParcel', 'init_config': {}},
                       'm³', '生成的污水量')

def generate_wastewater(self):
    """
    生成生活污水
    Q_wastewater = population × per_capita_water_use × return_factor
    """
    ww_flow = (
        self.population *
        self.per_capita_water_use *
        self.return_factor /
        constants.M3_TO_L  # L → m³
    )

    self.wastewater.empty()
    self.wastewater.volume = ww_flow


statetemplate.add_behaviours('run_behaviours', [generate_wastewater])

statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')

Households = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(Households)
StateBuilder.clean_dynamic_module('Households')
# %%
################################
# 例1.X SewerSystem（概念性排水系统 - Generic版本）
################################
statetemplate = StateTemplate(class_name='SewerSystem', base_class='ContainerState')

# ===== 状态 =====
statetemplate.add_attr(attr_name='storage', attr_type='states',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='管网系统当前蓄水量（管段+检查井调蓄总和）')

# ===== 输入（Generic：不区分来源，由上层 UrbanHydro 按比例分配）=====
statetemplate.add_attr(attr_name='inflow', attr_type='inputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='总入流（stormwater/wastewater 已由上层按比例混合）')

# ===== 参数 =====
statetemplate.add_attr(attr_name='total_storage_capacity', attr_type='parameters',
                       attr_value=1000.0, attr_unit='m³',
                       attr_doc='管网系统总调蓄容积（管段容积+检查井容积+调节池）')
statetemplate.add_attr(attr_name='max_outflow_rate', attr_type='parameters',
                       attr_value=43200, attr_unit='m³/day',
                       attr_doc='下游最大排放能力（WWTP处理上限 或 排河口过流能力）')
statetemplate.add_attr(attr_name='leakage_fraction', attr_type='parameters',
                       attr_value=0.0, attr_unit='(0~1)',
                       attr_doc='管网渗漏占当前蓄水量的比例（0=完全密封，0.05~0.15=老旧管网）')

# ===== 输出 =====
statetemplate.add_attr(attr_name='outflow', attr_type='outputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='受控出流（排向 WWTP 或河道）')
statetemplate.add_attr(attr_name='overflow', attr_type='outputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='超载溢流（CSO/雨水溢流，直接排河）')
statetemplate.add_attr(attr_name='leakage_to_groundwater', attr_type='outputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='管网渗漏损失（汇入地下水模块）')


def sewer_water_balance(self):
    """
    概念性排水系统水量平衡（Generic：不区分入流来源）
    
    物理过程链：
    1. 汇入 → 接收上层分配的总入流
    2. 出流 → 受下游处理/排放能力限制的有序排出
    3. 溢流 → 超出总调蓄容积的水溢流至河道
    4. 渗漏 → 管壁破损导致的水量损失到地下水
    """
    # ===== 1. 总入流 =====
    self.storage.mix(self.inflow)
    
    # ===== 2. 管网渗漏 =====
    leakage_vol = self.storage.volume * self.leakage_fraction
    self.leakage_to_groundwater = self.storage.remove_proportion(leakage_vol)

    # ===== 3. 受控出流 =====
    potential_outflow = min(self.max_outflow_rate, self.storage.volume)
    self.outflow = self.storage.remove_proportion(potential_outflow)

    # ===== 4. 溢流 =====
    self.overflow.empty()
    if self.storage.volume > self.total_storage_capacity:
        excess = self.storage.volume - self.total_storage_capacity
        self.overflow = self.storage.remove_proportion(excess)

statetemplate.add_behaviours(behaviour_type='run_behaviours',
                              behaviours=[sewer_water_balance])

statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')

SewerSystem = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(SewerSystem)
StateBuilder.clean_dynamic_module('SewerSystem')
# %%
################################
# 例1.4 UrbanHydro（不含污水处理模块）
################################
statetemplate = StateTemplate(class_name='UrbanHydro', base_class='ContainerState')

# ===== Inputs =====
statetemplate.add_attr('rainfall', 'inputs', 0, 'mm', '降雨')
statetemplate.add_attr('reference_et', 'inputs', 0, 'mm', '参考蒸发')
statetemplate.add_attr('temperature', 'inputs', 20, '°C', '气温')

# ===== Parameters =====
statetemplate.add_attr('combined_fraction', 'parameters', 0.6, '(0~1)', 
                       '合流制面积占比（0=全分流，1=全合流）')

# ===== States =====
statetemplate.add_attr('imperviousland', 'states', {
    '_class': 'ImperviousLand', 'init_config': {},
    'acquire_keys': {
        ('UrbanHydro', 'rainfall_imperviousland'): 'rainfall',
        ('UrbanHydro', 'reference_et_imperviousland'): 'reference_et',
    }
})

statetemplate.add_attr('households', 'states', {
    '_class': 'Households', 'init_config': {},
})

statetemplate.add_attr('combined_sewer', 'states', {
    '_class': 'SewerSystem', 'init_config': {},
    'acquire_keys': {
        ('UrbanHydro', 'inflow_combined'): 'inflow',
    }
})
statetemplate.add_attr('storm_sewer', 'states', {
    '_class': 'SewerSystem', 'init_config': {},
    'acquire_keys': {
        ('UrbanHydro', 'inflow_storm'): 'inflow',
    }
})
statetemplate.add_attr('sanitary_sewer', 'states', {
    '_class': 'SewerSystem', 'init_config': {},
    'acquire_keys': {
        ('UrbanHydro', 'inflow_sanitary'): 'inflow',
    }
})

# ===== Outputs =====
statetemplate.add_attr('actual_et', 'outputs', {'_class': 'WaterParcel', 'init_config': {}})
statetemplate.add_attr('sewage_to_wwtp', 'outputs', {'_class': 'WaterParcel', 'init_config': {}}, '排向 WWTP 的污水（需 arc 连接到 WWTP 节点）')
statetemplate.add_attr('cso_overflow', 'outputs', {'_class': 'WaterParcel', 'init_config': {}})
statetemplate.add_attr('storm_discharge', 'outputs', {'_class': 'WaterParcel', 'init_config': {}})
statetemplate.add_attr('leakage_to_gw', 'outputs', {'_class': 'WaterParcel', 'init_config': {}})

# ===== Behaviours =====

def validate_settings(self):
    pass

def prepare_climate(self):
    """气候数据 → imperviousland"""
    rainfall = self.actual_et.generate_blank_waterparcel()
    rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
    self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)

    et = self.actual_et.generate_blank_waterparcel()
    et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
    self.publish(('UrbanHydro', 'reference_et_imperviousland'), et, self._bulletinboard)

def distribute_inflows(self):
    """按合流/分流比例分配雨水和污水到三个管网"""
    stormwater = self.imperviousland.surface_runoff.copy()
    wastewater = self.households.wastewater.copy()
    
    # 合流部分
    sw_to_be_combined = stormwater.remove_proportion(stormwater.volume * self.combined_fraction)
    ww_to_be_combined = wastewater.remove_proportion(wastewater.volume * self.combined_fraction)
    sw_to_be_combined.mix(ww_to_be_combined)
    self.publish(('UrbanHydro', 'inflow_combined'), sw_to_be_combined, self._bulletinboard)
    
    # 分流-雨水管
    self.publish(('UrbanHydro', 'inflow_storm'), stormwater, self._bulletinboard)
    
    # 分流-污水管
    self.publish(('UrbanHydro', 'inflow_sanitary'), wastewater, self._bulletinboard)

def update_outputs(self):
    """汇总所有输出"""
    self.actual_et = self.imperviousland.actual_et.copy()
    
    # 排向 WWTP 的污水（合并合流管+污水管出流）
    self.sewage_to_wwtp = self.combined_sewer.outflow.copy()
    self.sewage_to_wwtp.mix(self.sanitary_sewer.outflow.copy())
    
    # CSO 溢流
    self.cso_overflow = self.combined_sewer.overflow.copy()
    
    # 雨水排放（storm_outflow + storm_overflow）
    self.storm_discharge = self.storm_sewer.outflow.copy()
    self.storm_discharge.mix(self.storm_sewer.overflow.copy())
    
    # 总渗漏
    self.leakage_to_gw = self.combined_sewer.leakage_to_groundwater.copy()
    self.leakage_to_gw.mix(self.storm_sewer.leakage_to_groundwater.copy())
    self.leakage_to_gw.mix(self.sanitary_sewer.leakage_to_groundwater.copy())

statetemplate.add_behaviours('initialise_behaviours', [validate_settings])
statetemplate.add_behaviours('run_behaviours', [
    prepare_climate, distribute_inflows, update_outputs
])
statetemplate.set_behaviour_running_order([
    'prepare_climate',
    'state:imperviousland',
    'state:households',
    'distribute_inflows',
    'state:combined_sewer',
    'state:storm_sewer',
    'state:sanitary_sewer',
    'update_outputs',
])

statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
statetemplate.dep_manager.register('ImperviousLand', 'lib.states.landunits.imperviousland', 'ImperviousLand')
statetemplate.dep_manager.register('Households', 'lib.nodes.households.households', 'Households')
statetemplate.dep_manager.register('SewerSystem', 'lib.nodes.sewersystem.sewersystem', 'SewerSystem')

UrbanHydro = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(UrbanHydro)
# # %%
# ################################
# # 例1.4 RuralHydro
# ################################
# statetemplate = StateTemplate(class_name='UrbanHydro', base_class='ContainerState')
# statetemplate.add_attr(attr_name = 'rainfall', attr_type = 'inputs', attr_value = 0, attr_unit = 'mm', attr_doc = '降雨')
# statetemplate.add_attr(attr_name = 'reference_et', attr_type = 'inputs', attr_value = 0, attr_unit = 'mm', attr_doc = '参考蒸发')
# statetemplate.add_attr(attr_name = 'temperature', attr_type = 'inputs', attr_value = 20, attr_unit = 'oC', attr_doc = '土壤温度')

# statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
# statetemplate.add_attr(attr_name = 'sewage_discharge', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '排水口出流')
# statetemplate.add_attr(attr_name = 'leakage', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地下渗漏')

# statetemplate.add_attr(attr_name = 'sewersystem', attr_type = 'states', attr_value = {'_class': 'SewerSystem', 'init_config': {},
#                                                                                                       'acquire_keys': {('imperviousland', 'surface_runoff'): 'stormwater_inflow'}
#                                                                                                       }, attr_unit = '-', attr_doc = '排水管网')
# statetemplate.add_attr(attr_name = 'imperviousland', attr_type = 'states', attr_value = {'_class': 'ImperviousLand', 'init_config': {},
#                                                                                                       'acquire_keys': {('UrbanHydro', 'rainfall_imperviousland'): 'rainfall',
#                                                                                                                        ('UrbanHydro', 'reference_et_imperviousland'): 'reference_et',
#                                                                                                                        }
#                                                                                                       }, attr_unit = '-', attr_doc = '排水管网')


# def validate_settings(self):
#     """根据配置初始化土地单元实例"""
#     pass

# def prepare_climate(self):
#     """准备气候数据"""
#     # [WaterParcel]
#     rainfall = self.actual_et.generate_blank_waterparcel()
#     rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
#     self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)
#     reference_et = self.actual_et.generate_blank_waterparcel()
#     reference_et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
#     self.publish(('UrbanHydro', 'reference_et_imperviousland'), reference_et, self._bulletinboard)

# def update_outputs(self):
#     """更新输出"""
#     self.actual_et = self.imperviousland.actual_et.copy()
#     self.sewage_discharge = self.sewersystem.outflow.copy()
#     self.sewage_discharge.mix(self.sewersystem.cso_overflow.copy())
#     self.leakage = self.sewersystem.leakage_to_groundwater.copy()

# statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_settings])
# statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [prepare_climate, update_outputs])
# statetemplate.set_behaviour_running_order(['prepare_climate', 'state:imperviousland', 'state:sewersystem', 'update_outputs'])
# statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
# statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
# statetemplate.dep_manager.register('ImperviousLand', 'lib.states.landunits.imperviousland', 'ImperviousLand')
# statetemplate.dep_manager.register('SewerSystem', 'lib.nodes.sewersystem.sewersystem', 'SewerSystem')
# UrbanHydro = StateBuilder.create_state_class(statetemplate)
# StateBuilder.generate_class_code(UrbanHydro)
# StateBuilder.clean_dynamic_module('UrbanHydro')