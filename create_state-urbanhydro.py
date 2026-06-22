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
# 例1.4 RuralHydro
################################
statetemplate = StateTemplate(class_name='UrbanHydro', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'rainfall', attr_type = 'inputs', attr_value = 0, attr_unit = 'mm', attr_doc = '降雨')
statetemplate.add_attr(attr_name = 'reference_et', attr_type = 'inputs', attr_value = 0, attr_unit = 'mm', attr_doc = '参考蒸发')
statetemplate.add_attr(attr_name = 'temperature', attr_type = 'inputs', attr_value = 20, attr_unit = 'oC', attr_doc = '土壤温度')

statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
statetemplate.add_attr(attr_name = 'sewage_discharge', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '排水口出流')
statetemplate.add_attr(attr_name = 'leakage', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地下渗漏')

statetemplate.add_attr(attr_name = 'sewersystem', attr_type = 'states', attr_value = {'_class': 'SewerSystem', 'init_config': {},
                                                                                                      'acquire_keys': {('imperviousland', 'surface_runoff'): 'stormwater_inflow'}
                                                                                                      }, attr_unit = '-', attr_doc = '排水管网')
statetemplate.add_attr(attr_name = 'imperviousland', attr_type = 'states', attr_value = {'_class': 'ImperviousLand', 'init_config': {},
                                                                                                      'acquire_keys': {('UrbanHydro', 'rainfall_imperviousland'): 'rainfall',
                                                                                                                       ('UrbanHydro', 'reference_et_imperviousland'): 'reference_et',
                                                                                                                       }
                                                                                                      }, attr_unit = '-', attr_doc = '排水管网')


def validate_settings(self):
    """根据配置初始化土地单元实例"""
    pass

def prepare_climate(self):
    """准备气候数据"""
    # [WaterParcel]
    rainfall = self.actual_et.generate_blank_waterparcel()
    rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
    self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)
    reference_et = self.actual_et.generate_blank_waterparcel()
    reference_et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
    self.publish(('UrbanHydro', 'reference_et_imperviousland'), reference_et, self._bulletinboard)

def update_outputs(self):
    """更新输出"""
    self.actual_et = self.imperviousland.actual_et.copy()
    self.sewage_discharge = self.sewersystem.outflow.copy()
    self.sewage_discharge.mix(self.sewersystem.cso_overflow.copy())
    self.leakage = self.sewersystem.leakage_to_groundwater.copy()

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_settings])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [prepare_climate, update_outputs])
statetemplate.set_behaviour_running_order(['prepare_climate', 'state:imperviousland', 'state:sewersystem', 'update_outputs'])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
statetemplate.dep_manager.register('ImperviousLand', 'lib.states.landunits.imperviousland', 'ImperviousLand')
statetemplate.dep_manager.register('SewerSystem', 'lib.nodes.sewersystem.sewersystem', 'SewerSystem')
UrbanHydro = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(UrbanHydro)
StateBuilder.clean_dynamic_module('UrbanHydro')