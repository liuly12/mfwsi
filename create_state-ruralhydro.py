# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:32:49 2026

@author: leyan
"""

# %%
from core.templates import StateTemplate
from core.factory import StateBuilder
################################
# 例1.1 soil
################################
# Soil 类
statetemplate = StateTemplate(class_name='Soil', base_class='ContainerState')

statetemplate.add_attr(attr_name = 'storage', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '土壤水')
statetemplate.add_attr(attr_name = 'actual_infiltration', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际入渗')

statetemplate.add_attr(attr_name = 'attempted_infiltration', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '降雨入流')
statetemplate.add_attr(attr_name = 'potential_et', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '参考蒸发')

statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
statetemplate.add_attr(attr_name = 'effective_precipitation', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '蓄满产流')
statetemplate.add_attr(attr_name = 'infiltration_excess', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '超渗产流')

statetemplate.add_attr(attr_name = 'depth', attr_type = 'parameters', attr_value = 1, attr_unit = 'm', attr_doc = '深度')
statetemplate.add_attr(attr_name = 'area', attr_type = 'parameters', attr_value = 10, attr_unit = 'm2', attr_doc = '面积')
statetemplate.add_attr(attr_name = 'total_porosity', attr_type = 'parameters', attr_value = 0.45, attr_unit = '0-1', attr_doc = '总孔隙率，后续会自动转换为m3')
statetemplate.add_attr(attr_name = 'field_capacity', attr_type = 'parameters', attr_value = 0.3, attr_unit = '0-1', attr_doc = '田间持水能力，后续会自动转换为m3')
statetemplate.add_attr(attr_name = 'wilting_point', attr_type = 'parameters', attr_value = 0.15, attr_unit = '0-1', attr_doc = '凋萎系数，后续会自动转换为m3')
statetemplate.add_attr(attr_name = 'infiltration_capacity', attr_type = 'parameters', attr_value = 40, attr_unit = 'mm', attr_doc = '每日入渗能力，后续会自动转换为m3')

def validate_waterparcel(self):
    """重新初始化所有waterparcel里面的waterqualityindicators""" 
    pass

def transform_into_volume(self):
    """无量纲/mm参数转换为体积m3"""
    soil_volume = self.depth * self.area
    self.total_porosity *= soil_volume
    self.field_capacity *= soil_volume
    self.wilting_point *= soil_volume
    
    self.infiltration_capacity *= constants.MM_TO_M * self.area

def water_balance(self):
    """水量平衡"""
    # 计算入渗量
    infiltration_capacity = min(self.infiltration_capacity, self.total_porosity - self.storage.volume) # [m3] 动态更新入渗能力
    self.actual_infiltration = self.attempted_infiltration.copy() # [WaterParcel] 默认均可入渗
    self.infiltration_excess = self.storage.generate_blank_waterparcel() # 空[WaterParcel] # 需要设计一个空的
    if self.attempted_infiltration.volume > infiltration_capacity:
        self.infiltration_excess = self.actual_infiltration.remove_proportion(self.attempted_infiltration.volume - infiltration_capacity)
    
    # 计算潜在土壤含水量
    potential_storage = self.storage.copy()
    potential_storage.mix(self.actual_infiltration)
    potential_storage.remove(self.potential_et)
    
    # 分类讨论[计算变量均为WaterParcel]
    if potential_storage.volume > self.field_capacity: # [m3]
        self.actual_et = self.potential_et
        self.effective_precipitation = potential_storage.remove_proportion(potential_storage.volume - self.field_capacity)
        self.storage = potential_storage
    else:
        self.effective_precipitation = self.storage.generate_blank_waterparcel() # 空[WaterParcel]
        if potential_storage.volume < self.wilting_point: # [m3]
            self.actual_et = self.potential_et.copy()
            self.actual_et.remove_proportion(self.wilting_point - potential_storage.volume) # 移除凋萎系数下不能被蒸发的部分
            self.storage.mix(self.actual_infiltration)
            self.storage.remove(self.actual_et)
        else:
            self.actual_et = self.potential_et
            self.storage = potential_storage

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_waterparcel, transform_into_volume])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [water_balance])
statetemplate.set_behaviour_running_order(['water_balance', 'state:storage'])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
Soil = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(Soil)
StateBuilder.clean_dynamic_module('Soil')
# %%
################################
# 例1.2 Surface
################################
statetemplate = StateTemplate(class_name='LandUnit', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'rainfall', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '降雨')
statetemplate.add_attr(attr_name = 'reference_et', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '参考蒸发')
statetemplate.add_attr(attr_name = 'temperature', attr_type = 'inputs', attr_value = 20, attr_unit = 'oC', attr_doc = '土壤温度')

statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
statetemplate.add_attr(attr_name = 'surface_runoff', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '有效降水转化')
statetemplate.add_attr(attr_name = 'subsurface_runoff', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '直接地表径流')
statetemplate.add_attr(attr_name = 'percolation', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '直接地表径流')

statetemplate.add_attr(attr_name = 'area', attr_type = 'parameters', attr_value = 1, attr_unit = 'm2', attr_doc = '面积')

statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
LandUnit = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(LandUnit, folder_path = 'lib/states/landunits')
StateBuilder.clean_dynamic_module('LandUnit')
# %%
################################
# 例1.2 pervious surface
################################
import core.utilities as utilities
statetemplate = StateTemplate(class_name='PerviousLand', base_class='LandUnit')
statetemplate.add_attr(attr_name = 'soil', attr_type = 'states', attr_value = {'_class': 'Soil', 'init_config': {'area': utilities.DeferredExpr("{self.area}", depends=["self.area"]),
                                                                                                                 'depth': utilities.DeferredExpr("{vegetation.rooting_depth}", depends=["vegetation.rooting_depth"])},
                                                                               'acquire_keys': {('PerviousLand', 'attempted_infiltration'): 'attempted_infiltration',
                                                                                                ('PerviousLand', 'potential_et'): 'potential_et'},
                                                                               # 'publish_keys': ['field_capacity', 'wilting_point', 'storage']
                                                                               }, attr_unit = '-', attr_doc = '土壤')
statetemplate.add_attr(attr_name = 'vegetation', attr_type = 'states', attr_value = {'_class': 'Vegetation', 'init_config': {}}, attr_unit = '-', attr_doc = '植被')
statetemplate.add_attr(attr_name = 'canopy_storage', attr_type = 'states', attr_value = {'_class': 'OpenSurfaceTank', 'init_config': {'area': utilities.DeferredExpr("{self.area}", depends=["self.area"]),
                                                                                                                                      'depth': utilities.DeferredExpr("{self.canopy_interception_depth}", depends=["self.canopy_interception_depth"])},
                                                                                         'acquire_keys': {('PerviousLand', 'rainfall'): 'inflow',
                                                                                                          ('PerviousLand', 'reference_et'): 'potential_et',
                                                                                                          },
                                                                                         # 'publish_keys': ['et_depletion_factor', 'crop_factor', 'current_stage']
                                                                                         }, attr_unit = '-', attr_doc = '冠层截留')

statetemplate.add_attr(attr_name = 'irrigation', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '灌溉')
statetemplate.add_attr(attr_name = 'irrigation_demand', attr_type = 'outputs', attr_value = 0, attr_unit = 'm3', attr_doc = '灌溉需求')
statetemplate.add_attr(attr_name = 'irrigation_efficiency', attr_type = 'parameters', attr_value = 1, attr_unit = '(0-1]', attr_doc = '灌溉效率')
statetemplate.add_attr(attr_name = 'maximum_allowable_depletion_fraction', attr_type = 'parameters', attr_value = 0, attr_unit = '0-1', attr_doc = '管理者设定的允许耗竭比例（0~1），若指定 0.6，则耗竭到 TAW 的 60% 时触发灌溉（比 RAW 更激进/保守）；若为None，则不灌溉')

statetemplate.add_attr(attr_name = 'canopy_interception_depth', attr_type = 'parameters', attr_value = 0.001, attr_unit = 'm', attr_doc = '截留深度')
# statetemplate.add_attr(attr_name = 'infiltration_capacity', attr_type = 'parameters', attr_value = 40, attr_unit = 'mm', attr_doc = '入渗能力，后续会自动转换为m3s')
statetemplate.add_attr(attr_name = 'surface_runoff_coefficient', attr_type = 'parameters', attr_value = 0.25, attr_unit = '0-1', attr_doc = '地表产流系数 = surface / effective_precipitation')
statetemplate.add_attr(attr_name = 'percolation_coefficient', attr_type = 'parameters', attr_value = 0.1, attr_unit = '0-1', attr_doc = '地下产流系数 = percolation / (subsurface + percolation)')

def calculate_potential_et(self):
    """计算潜在蒸发量及灌溉需求，考虑植被生长状态"""
    # total_available_water & readily_available_water & crop_water_stress_coefficient
    total_available_water = self.soil.field_capacity - self.soil.wilting_point # [m3] 植物总共可以获取的水总量
    readily_available_water = total_available_water * self.vegetation.et_depletion_factor # [m3] 植物马上可以获取的水总量
    root_zone_depletion = max(0, self.soil.field_capacity - self.soil.storage.volume) # [m3] 如果土壤水高于田间持水量则无depletion
    if root_zone_depletion < readily_available_water:
        crop_water_stress_coefficient = 1 # [0-1] 无胁迫，完全蒸发，potential_et不变
    else:
        crop_water_stress_coefficient = max(0, (total_available_water - root_zone_depletion) / ((1 - self.vegetation.et_depletion_factor) * total_available_water)) # # [0-1] 有胁迫，不完全蒸发，potential_et减少
    
    potential_et = self.reference_et.copy()
    potential_et.volume *= self.vegetation.crop_factor * crop_water_stress_coefficient # [m3]
    self.publish(('PerviousLand', 'potential_et'), potential_et, self._bulletinboard)
    
    # potential_evapotransipiration & irrigation demand
    net_irrigation_demand = 0.0
    if self.maximum_allowable_depletion_fraction is not None:
        if self.vegetation.current_stage == 'fallow':
            pass  # 休耕期不灌溉，保持 0
        else:
            maximum_allowable_depletion = total_available_water * self.maximum_allowable_depletion_fraction
            if root_zone_depletion > maximum_allowable_depletion:
                net_irrigation_demand = root_zone_depletion - maximum_allowable_depletion
    self.irrigation_demand = net_irrigation_demand / self.irrigation_efficiency

def calculate_attempted_infiltration(self):
    """计算计划入渗"""
    attempted_infiltration = self.canopy_storage.outflow
    attempted_infiltration.mix(self.irrigation)
    self.publish(('PerviousLand', 'attempted_infiltration'), attempted_infiltration, self._bulletinboard)

def partition_effective_precipitation(self):
    
    # 综合植物蒸发与冠层截留蒸发
    self.actual_et = self.soil.actual_et
    self.actual_et.mix(self.canopy_storage.actual_et)
    # 分配有效降水至径流产流[计算变量均为WaterParcel]
    effective_precipitation = self.soil.effective_precipitation
    self.surface_runoff = effective_precipitation.remove_proportion(effective_precipitation.volume * self.surface_runoff_coefficient)
    self.surface_runoff.mix(self.soil.infiltration_excess) # 超渗产流 + 蓄满产流
    self.percolation = effective_precipitation.remove_proportion(effective_precipitation.volume * self.percolation_coefficient)
    self.subsurface_runoff = effective_precipitation

statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [calculate_potential_et, calculate_attempted_infiltration, partition_effective_precipitation])
statetemplate.set_behaviour_running_order(['state:vegetation', 'state:canopy_storage', 'calculate_potential_et', 'calculate_attempted_infiltration', 'state:soil', 'partition_effective_precipitation'])
statetemplate.dep_manager.register('Soil', 'lib.nodes.soil', 'Soil')
statetemplate.dep_manager.register('Vegetation', 'lib.nodes.vegetation', 'Vegetation')
statetemplate.dep_manager.register('LandUnit', 'lib.states.landunits.landunit', 'LandUnit')
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('OpenSurfaceTank', 'lib.nodes.opensurfacetank', 'OpenSurfaceTank')
PerviousLand = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(PerviousLand, folder_path = 'lib/states/landunits')
StateBuilder.clean_dynamic_module('PerviousLand')
# %%
################################
# 例1.4 RuralHydro
################################
statetemplate = StateTemplate(class_name='RuralHydro', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'rainfall', attr_type = 'inputs', attr_value = 0, attr_unit = 'mm', attr_doc = '降雨')
statetemplate.add_attr(attr_name = 'reference_et', attr_type = 'inputs', attr_value = 0, attr_unit = 'mm', attr_doc = '参考蒸发')
statetemplate.add_attr(attr_name = 'temperature', attr_type = 'inputs', attr_value = 20, attr_unit = 'oC', attr_doc = '土壤温度')

statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
statetemplate.add_attr(attr_name = 'surface_runoff', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地表径流')
statetemplate.add_attr(attr_name = 'subsurface_runoff', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地下径流')
statetemplate.add_attr(attr_name = 'percolation', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地下补给')

statetemplate.add_attr(attr_name = 'surface_runoff_routing_tank', attr_type = 'states', attr_value = {'_class': 'RoutingTank', 'init_config': {},
                                                                                                      'acquire_keys': {('RuralHydro', 'total_perviousland_surface_runoff_generation'): 'inflow'}
                                                                                                      }, attr_unit = '-', attr_doc = '地表径流滞留水箱')
statetemplate.add_attr(attr_name = 'subsurface_runoff_routing_tank', attr_type = 'states', attr_value = {'_class': 'RoutingTank', 'init_config': {},
                                                                                                         'acquire_keys': {('RuralHydro', 'total_perviousland_subsurface_runoff_generation'): 'inflow'}}, attr_unit = '-', attr_doc = '地下径流滞留水箱')
statetemplate.add_attr(attr_name = 'percolation_routing_tank', attr_type = 'states', attr_value = {'_class': 'RoutingTank', 'init_config': {},
                                                                                                   'acquire_keys': {('RuralHydro', 'total_perviousland_percolation_generation'): 'inflow'}}, attr_unit = '-', attr_doc = '地下水补给滞留水箱')

statetemplate.add_attr(
    attr_name='landunits',
    attr_type='states',
    attr_value={
        'family': 'LandUnits.perviousland',
        'default_items': [],  # ★ 默认指标
        'init_config_per_item': {
        },
        'items': [],  # 用户创建时可覆盖
    },
    attr_doc='地面列表'
)

def validate_settings(self):
    """根据配置初始化土地单元实例"""
    # 注册acquire_keys
    for landunit in self.landunits:
        acquire_keys = {('RuralHydro', 'rainfall_'+landunit._name): 'rainfall',
                        ('RuralHydro', 'reference_et_'+landunit._name): 'reference_et',
                        }
        self._register_acquire_keys(landunit._name, acquire_keys)
    # 注册behaviour_running_order
    self._behaviour_running_order = ['prepare_climate'] + ['state:'+landunit._name for landunit in self.landunits] + ['aggregate_for_routing', 'state:surface_runoff_routing_tank', 'state:subsurface_runoff_routing_tank', 'state:percolation_routing_tank', 'update_outputs']
    
def prepare_climate(self):
    """准备气候数据"""
    # [WaterParcel]
    for landunit in self.landunits:
        rainfall = self.percolation.generate_blank_waterparcel()
        rainfall.volume = landunit.area * self.rainfall * constants.MM_TO_M
        self.publish(('RuralHydro', 'rainfall_'+landunit._name), rainfall, self._bulletinboard)
        reference_et = self.percolation.generate_blank_waterparcel()
        reference_et.volume = landunit.area * self.reference_et * constants.MM_TO_M
        self.publish(('RuralHydro', 'reference_et_'+landunit._name), reference_et, self._bulletinboard)

def aggregate_for_routing(self):
    """流域尺度上集合过程"""
    total_perviousland_surface_runoff_generation = self.actual_et.generate_blank_waterparcel()
    total_perviousland_subsurface_runoff_generation = self.actual_et.generate_blank_waterparcel()
    total_perviousland_percolation_generation = self.actual_et.generate_blank_waterparcel()
    for landunit in self.landunits:
        total_perviousland_surface_runoff_generation.mix(self._bulletinboard[(landunit._name, 'surface_runoff')])
        total_perviousland_subsurface_runoff_generation.mix(self._bulletinboard[(landunit._name, 'subsurface_runoff')])
        total_perviousland_percolation_generation.mix(self._bulletinboard[(landunit._name, 'percolation')])
    self.publish(('RuralHydro', 'total_perviousland_surface_runoff_generation'), total_perviousland_surface_runoff_generation, self._bulletinboard)
    self.publish(('RuralHydro', 'total_perviousland_subsurface_runoff_generation'), total_perviousland_subsurface_runoff_generation, self._bulletinboard)
    self.publish(('RuralHydro', 'total_perviousland_percolation_generation'), total_perviousland_percolation_generation, self._bulletinboard)

def update_outputs(self):
    """更新输出"""
    self.actual_et.empty()
    for landunit in self.landunits:
        self.actual_et.mix(self._bulletinboard[(landunit._name, 'actual_et')])
    self.surface_runoff = self.surface_runoff_routing_tank.outflow.copy()
    self.subsurface_runoff = self.subsurface_runoff_routing_tank.outflow.copy()
    self.percolation = self.percolation_routing_tank.outflow.copy()

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_settings])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [prepare_climate, aggregate_for_routing, update_outputs])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
statetemplate.dep_manager.register('LandUnits', 'lib.states.landunits')
statetemplate.dep_manager.register('RoutingTank', 'lib.nodes.routingtank', 'RoutingTank')
RuralHydro = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(RuralHydro)
StateBuilder.clean_dynamic_module('RuralHydro')
from lib.nodes.ruralhydro.ruralhydro import RuralHydro


from datetime import datetime
rural_catchment = RuralHydro(
    # ── 基础配置 ──
    name='RuralCatchment_01',
    t=datetime.now(),
    delta_t=3600,  # 1小时步长
    # ── 子状态：透水面列表 ──
    landunits=[
        {
            '_class': 'PerviousLand',
            'name': 'pervious_hill',
            'area': 15000.0,
            'soil': {
                'field_capacity': 0.30,
                'wilting_point': 0.10,
                'storage': {'volume': 22},
            },
        },
        {
            '_class': 'PerviousLand',
            'name': 'pervious_valley',
            'area': 10000.0,
            'soil': {
                'field_capacity': 0.28,
                'wilting_point': 0.08,
                'storage': {'volume': 220},
            },
            'vegetation': {
                'crop_stage_days': {'initial': (0, 60), 'development': (61, 180), 'mature': (181, 250), 'harvest': (251, 290)},
                'max_crop_factors_per_stage': {'initial': 0.1, 'development': 1.05, 'mature': 1.07},
                'et_depletion_factor': 0.58,
                'rooting_depth': 2
            },
        },
    ]
    )

# %%
def print_instance_attributes(obj):
    """打印实例所有属性和值"""
    for attr in dir(obj):
        # 过滤魔术方法
        if not attr.startswith('__'):  
            value = getattr(obj, attr)
            print(f"{attr}: {value}")
print_instance_attributes(rural_catchment)
print_instance_attributes(rural_catchment._state_index['pervious_hill'].soil.storage)
print_instance_attributes(rural_catchment._state_index['pervious_valley'].soil)
print_instance_attributes(rural_catchment._state_index['pervious_valley'].vegetation)
print_instance_attributes(rural_catchment._state_index['pervious_valley'].canopy_storage.capacity)
