# -*- coding: utf-8 -*-
"""
Created on Wed May 20 14:51:36 2026

@author: leyan
"""

# %%
from core.templates import StateTemplate
from core.factory import StateBuilder
################################
# 例1.1 Closed Surface Tank
################################
statetemplate = StateTemplate(class_name='OpenSurfaceTank', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'storage', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '存储')
statetemplate.add_attr(attr_name = 'inflow', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际入流')
statetemplate.add_attr(attr_name = 'outflow', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际出流')
statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')

statetemplate.add_attr(attr_name = 'potential_et', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '计划蒸发')
statetemplate.add_attr(attr_name = 'area', attr_type = 'parameters', attr_value = 10, attr_unit = 'm2', attr_doc = '面积')
statetemplate.add_attr(attr_name = 'depth', attr_type = 'parameters', attr_value = 1, attr_unit = 'm', attr_doc = '深度')
statetemplate.add_attr(attr_name = 'capacity', attr_type = 'parameters', attr_value = 1e9, attr_unit = 'm3', attr_doc = '容积')

def validate_waterparcel(self):
    """重新初始化所有waterparcel里面的waterqualityindicators""" 
    self.capacity = self.area * self.depth # [m3]

def mass_balance(self):
    """
    水箱质量平衡计算
    完整处理水量、质量、浓度的同步更新，确保物质守恒
    """
    self.storage.mix(self.inflow)
    # 判断产流
    self.outflow.empty()
    if self.storage.volume > self.capacity:
        self.outflow = self.storage.remove_proportion(self.storage.volume - self.capacity)
    # 计算蒸发
    self.actual_et = self.potential_et.copy()
    if self.storage.volume < self.potential_et.volume:
        self.actual_et.volume = self.storage.volume
    self.storage.remove(self.actual_et)

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_waterparcel]) # 在上面soilwater定义了，不优雅
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [mass_balance])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
OpenSurfaceTank = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(OpenSurfaceTank)

# %%
################################
# 例1.2 Routing tank
################################
statetemplate = StateTemplate(class_name='RoutingTank', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'storage', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '存储')
statetemplate.add_attr(attr_name = 'inflow', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际入流')
statetemplate.add_attr(attr_name = 'outflow', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际出流')
statetemplate.add_attr(attr_name = 'residence_time', attr_type = 'parameters', attr_value = 1, attr_unit = 'day', attr_doc = '滞留时间')
statetemplate.add_attr(attr_name = 'capacity', attr_type = 'parameters', attr_value = 1e9, attr_unit = 'm3', attr_doc = '容积')

def mass_balance(self):
    """
    水箱质量平衡计算
    完整处理水量、质量、浓度的同步更新，确保物质守恒
    """
    self.storage.mix(self.inflow)
    
    outflow_volume = self.storage.volume / self.residence_time
    self.outflow = self.storage.remove_proportion(outflow_volume)

statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [mass_balance])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
RoutingTank = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(RoutingTank)
StateBuilder.clean_dynamic_module('RoutingTank')
from lib.nodes.routingtank import RoutingTank
# %%
def print_instance_attributes(obj):
    """打印实例所有属性和值"""
    for attr in dir(obj):
        # 过滤魔术方法
        if not attr.startswith('__'):  
            value = getattr(obj, attr)
            print(f"{attr}: {value}")
# %%
# 场景A：NH4 + NO3 + Temperature
tank_a = RoutingTank(
    name='TankA',
    residence_time=2,
    type_defaults={                          # ★ 通用机制，所有 WaterParcel 自动合并
        'WaterParcel': {
            'additive_indicators': [
                {'_class': 'NH4Indicator', 'name': 'NH4', 'mass': 0,
                 'acquire_keys': {('temperature', 'value'): 'temperature'}},
            ],
            'nonadditive_indicators': [
                {'_class': 'TemperatureIndicator', 'name': 'temperature', 'value': 20},
            ],
            'behaviour_running_order': ['state:temperature', 'state:NH4', 'update_additive_concentrations'],
        },
    },
    storage={'volume': 1000, 'additive_indicators': [{'_class': 'NH4Indicator', 'mass': 150}]},
    inflow={'volume': 50},
    outflow={},
)
print(tank_a.storage._state_index['NH4'].concentration)