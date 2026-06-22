# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:32:49 2026

@author: leyan
"""
# %%
def print_instance_attributes(obj):
    """打印实例所有属性和值"""
    for attr in dir(obj):
        # 过滤魔术方法
        if not attr.startswith('__'):  
            value = getattr(obj, attr)
            print(f"{attr}: {value}")
# %%
from core.templates.statetemplate import StateTemplate
from core.factory.statebuilder import StateBuilder
################################
# 例1.1 water quality indicator
################################
# %%
################################
# 例1.1 water quality indicator
################################
from core.templates.statetemplate import StateTemplate
from core.factory.statebuilder import StateBuilder

# AdditiveWaterQualityIndicator 类
template = StateTemplate(class_name='AdditiveWaterQualityIndicator', base_class='State')
template.add_attr(attr_name='mass', attr_type='states', attr_value=0.0, attr_unit='kg', attr_doc='物质质量')
template.add_attr(attr_name='concentration', attr_type='states', attr_value=0.0, attr_unit='mg/l', attr_doc='物质浓度')

def update_concentration_from_mass(self, volume: float):
    """根据浓度更新质量"""
    self.concentration = self.mass / max(1e-9, volume) * 1000  # kg/m3 -> mg/L
def empty(self):
    """重置为空"""
    self.mass = 0.0
    self.concentration = 0.0

template.add_behaviours(behaviour_type='auxiliary_behaviours', behaviours=[update_concentration_from_mass, empty])
AdditiveWaterQualityIndicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(AdditiveWaterQualityIndicator, folder_path = 'lib/states/waterqualityindicators/additive')
StateBuilder.clean_dynamic_module('AdditiveWaterQualityIndicator')
# from lib.states.waterqualityindicators.additve import AdditiveWaterQualityIndicator
# WQI = AdditiveWaterQualityIndicator(name = 'WQI')
# NonAdditiveWaterQualityIndicator 类
template = StateTemplate(class_name='NonAdditiveWaterQualityIndicator', base_class='State')
template.add_attr(attr_name='value', attr_type='states', attr_value=0.0, attr_unit='-', attr_doc='状态数值')
def empty(self):
    """重置为空"""
    self.value = 0.0
template.add_behaviours(behaviour_type='auxiliary_behaviours', behaviours=[empty])
NonAdditiveWaterQualityIndicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(NonAdditiveWaterQualityIndicator, folder_path = 'lib/states/waterqualityindicators/nonadditive')
StateBuilder.clean_dynamic_module('NonAdditiveWaterQualityIndicator')
from lib.states.waterqualityindicators.nonadditive.nonadditivewaterqualityindicator import NonAdditiveWaterQualityIndicator
WQI = NonAdditiveWaterQualityIndicator(name = 'WQI')
# %%
# TemperatureIndicator 类
template = StateTemplate(class_name='TemperatureIndicator', base_class='NonAdditiveWaterQualityIndicator')
template.add_attr(attr_name='heat_transfer_coeff', attr_type='parameters', attr_value=0.05, attr_unit='W/m²·K', attr_doc='热交换系数')
template.add_attr(attr_name='ambient_temp', attr_type='inputs', attr_value=25.0, attr_unit='°C', attr_doc='环境温度')

def apply_heat_transfer(self):
    """应用热交换（牛顿冷却定律）"""
    temp_diff = self.ambient_temp - self.value
    temp_change = self.heat_transfer_coeff * temp_diff * self.delta_t
    self.value += temp_change
template.add_behaviours(behaviour_type='run_behaviours', behaviours=[apply_heat_transfer])
template.dep_manager.register('NonAdditiveWaterQualityIndicator', 'lib.states.waterqualityindicators.nonadditive.nonadditivewaterqualityindicator', 'NonAdditiveWaterQualityIndicator')
TemperatureIndicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(TemperatureIndicator, folder_path = 'lib/states/waterqualityindicators/nonadditive')
StateBuilder.clean_dynamic_module('TemperatureIndicator')
from lib.states.waterqualityindicators.nonadditive.temperatureindicator import TemperatureIndicator
WQI = TemperatureIndicator(name = 'WQI')
# NH4Indicator 类
template = StateTemplate(class_name='NH4Indicator', base_class='AdditiveWaterQualityIndicator')
template.add_attr(attr_name='nitrification_rate', attr_type='states', attr_value=0.1, attr_unit='-', attr_doc='硝化速率')
template.add_attr(attr_name='nitrification_loss', attr_type='outputs', attr_value=0, attr_unit='kg', attr_doc='硝化损失')
template.add_attr(attr_name='volatilization_rate', attr_type='states', attr_value=0.05, attr_unit='-', attr_doc='挥发速率')
template.add_attr(attr_name='temperature', attr_type='inputs', attr_value=20.0, attr_unit='°C')
template.add_attr(attr_name='nitrification_q10', attr_type='parameters', attr_value=1.8, attr_unit='-', attr_doc='参考硝化速率常数')
template.add_attr(attr_name='volatilization_q10', attr_type='parameters', attr_value=2.5, attr_unit='-', attr_doc='参考挥发速率常数')
template.add_attr(attr_name='base_nitrification_rate', attr_type='parameters', attr_value=0.1, attr_unit='1/day', attr_doc='参考硝化速率常数')
template.add_attr(attr_name='base_volatilization_rate', attr_type='parameters', attr_value=0.05, attr_unit='1/day', attr_doc='参考挥发速率常数')
template.add_attr(attr_name='base_temperature', attr_type='inputs', attr_value=20.0, attr_unit='°C', attr_doc='参考基础温度')

# 通用温度修正函数
def temperature_adjustment(self, base_rate, temperature, q10, base_temperature):
    """应用Q10温度修正"""
    return base_rate * (q10 ** ((temperature - base_temperature) / 10.0))

def apply_nitrification(self):
    # 温度修正
    self.nitrification_rate = self.temperature_adjustment(
        self.base_nitrification_rate,
        self.temperature,
        self.nitrification_q10,
        self.base_temperature
    )
    decay_factor = math.exp(-self.nitrification_rate * self.delta_t)
    
    self.nitrification_loss = self.mass * (1 - decay_factor)
    self.mass *= decay_factor

def apply_volatilization(self):
    """应用挥发作用"""
    # 温度修正
    self.volatilization_rate = self.temperature_adjustment(
        self.base_volatilization_rate,
        self.temperature,
        self.volatilization_q10,
        self.base_temperature
    )
    decay_factor = math.exp(-self.volatilization_rate * self.delta_t)
    self.mass *= decay_factor

template.add_behaviours(behaviour_type='run_behaviours', behaviours=[apply_nitrification, apply_volatilization])
template.add_behaviours(behaviour_type='auxiliary_behaviours', behaviours=[temperature_adjustment])
template.dep_manager.register('math', 'math')
template.dep_manager.register('AdditiveWaterQualityIndicator', 'lib.states.waterqualityindicators.additive.additivewaterqualityindicator', 'AdditiveWaterQualityIndicator')
NH4Indicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(NH4Indicator, folder_path = 'lib/states/waterqualityindicators/additive')
StateBuilder.clean_dynamic_module('NH4Indicator')
from lib.states.waterqualityindicators.additive.nh4indicator import NH4Indicator
WQI = NH4Indicator(name = 'WQI')
# %%
################################
# 例1.2 water parcel
################################
# WaterParcel 类
template = StateTemplate(class_name = 'WaterParcel', base_class='ContainerState')
template.add_attr(attr_name = 'volume', attr_type = 'states', attr_value = 0, attr_unit = 'm3', attr_doc = '水体积')
# ---- ★ 水质指标改为 dynamic_states ----
template.add_attr(
    attr_name='additive_indicators',
    attr_type='states',
    attr_value={
        'family': 'WaterQualityIndicators.additive',
        'default_items': [],  # ★ 默认指标
        'init_config_per_item': {
            'concentration': 0.0,
            'mass': 0.0,
        },
        'items': [],  # 用户创建时可覆盖
    },
    attr_doc='可加性水质指标列表'
)
template.add_attr(
    attr_name='nonadditive_indicators',
    attr_type='states',
    attr_value={
        'family': 'WaterQualityIndicators.nonadditive',
        'default_items': [],  # ★ 默认指标
        'init_config_per_item': {
            'value': 0.0,
        },
        'items': [],  # 用户创建时可覆盖
    },
    attr_doc='非可加性水质指标列表'
)

def _validate_indicators(self):
    """
    """
    self.update_additive_concentrations()

def update_additive_concentrations(self):
    """更新所有可加性指标的浓度 = 质量 / 体积"""
    if not self.additive_indicators:
        return
    for additive_indicator in self.additive_indicators:
        additive_indicator.update_concentration_from_mass(self.volume)

def empty(self):
    """清空水包的所有内容，包括水量和水质指标"""
    self.volume = 0
    
    # 清空所有可加性与非可加性指标
    for indicator in self.additive_indicators + self.nonadditive_indicators:
        indicator.empty()

def copy(self):
    """生成一个深度拷贝"""
    return utilities.deep_copy(self)
    
def generate_blank_waterparcel(self):
    """生成一个空的水包，配置相同但指标数值归零"""
    blank = self.copy()
    blank.empty()
    return blank

def mix(self, water_parcel: 'WaterParcel'):
    """与另一个水包掺混"""
    if water_parcel is None or water_parcel.volume <= 0:
        return
    
    # 检查两个水包是否具有完全相同的指标名称集合
    self_names = set(self._state_index.keys())
    other_names = set(water_parcel._state_index.keys())
    
    if self_names != other_names:
        raise ValueError(f"两个水包{self._name}与{water_parcel._name}必须具有相同的水质指标类型和名称")

    # 计算混合后的总体积
    total_volume = self.volume + water_parcel.volume

    # 1. 处理可加性指标：质量相加
    for self_indicator in self.additive_indicators:
        other_indicator = water_parcel._state_index[self_indicator._name]
        
        # 质量相加
        self_indicator.mass += other_indicator.mass
        self_indicator.update_concentration_from_mass(total_volume)

    # 2. 处理非可加性指标：体积加权平均
    for self_indicator in self.nonadditive_indicators:
        other_indicator = water_parcel._state_index[self_indicator._name]
        
        # 获取两个水包的指标值
        self_value = self_indicator.value
        other_value = other_indicator.value
        
        # 体积加权平均
        weighted_value = (self.volume * self_value + water_parcel.volume * other_value) / total_volume
            
        # 更新当前水包的指标值
        self_indicator.value = weighted_value
    
    # 更新当前水包的体积
    self.volume = total_volume
    
    # 清空被混合水包的状态（可选，若需要不可逆操作则取消注释）
    # water_parcel.empty()

def remove(self, water_parcel: 'WaterParcel'):
    """
    从当前水包中移除指定水包的水量和水质（机械减法）
    """
    if water_parcel.volume - self.volume > 1e-9:
        raise ValueError(f"移除水量({water_parcel.volume}m³)超过水包{self._name}的现有水量({self.volume}m³)")
    
    # 检查指标是否存在且完全一致
    self_names = set(self._state_index.keys())
    other_names = set(water_parcel._state_index.keys())
    if self_names != other_names:
        raise ValueError("移除的水包{water_parcel._name}必须具有与当前水包{self._name}完全相同的水质指标")
    
    # 1. 减去体积
    self.volume = max(0, self.volume - water_parcel.volume)
    
    # 2. 机械减去可加性指标的质量
    for self_indicator in self.additive_indicators:
        other_indicator = water_parcel._state_index[self_indicator._name]
        
        # 检查质量是否足够
        if other_indicator.mass > self_indicator.mass + 1e-9:
            raise ValueError(f"移除质量({other_indicator.mass}kg)超过水包{self._name}的现有质量({self_indicator.mass}kg) for indicator '{self_indicator._name}'")
            
        # 直接减去质量
        self_indicator.mass = max(0, self_indicator.mass - other_indicator.mass)
        self_indicator.update_concentration_from_mass(self.volume)

    # 3. 非可加性指标的值不做处理（物理上移除前后浓度/值不变）

def remove_proportion(self, volume: float) -> 'WaterParcel':
    """
    按比例移除水量及水质
    """
    if volume < 0:
        raise ValueError(f"移除水量必须大于0，现为{volume}")
    if volume - self.volume > 1e-9:
        raise ValueError(f"移除水量({volume}m³)超过水包{self._name}的现有水量({self.volume}m³)")
    
    # 计算移除比例
    removal_ratio = volume / self.volume if self.volume > 0 else 0
    
    # 创建被移除的水包（先复制全部，再按比例“切分”）
    removed_parcel = self.copy()
    removed_parcel.volume = volume
    
    # 更新当前水包的体积
    self.volume = max(0, self.volume - volume)
    
    # 按比例分配可加性指标的质量
    for self_indicator, removed_indicator in zip(self.additive_indicators, removed_parcel.additive_indicators):
        mass_to_remove = self_indicator.mass * removal_ratio
        removed_indicator.mass = mass_to_remove
        removed_indicator.update_concentration_from_mass(volume)
        
        self_indicator.mass -= mass_to_remove
        self_indicator.update_concentration_from_mass(self.volume)

    # 3. 非可加性指标的值不做处理（物理上移除前后浓度/值不变）
        
    return removed_parcel

template.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [_validate_indicators])
template.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [update_additive_concentrations])
template.add_behaviours(behaviour_type = 'auxiliary_behaviours', behaviours = [empty, copy, generate_blank_waterparcel, mix, remove, remove_proportion])
template.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
template.dep_manager.register('WaterQualityIndicators', 'lib.states.waterqualityindicators')
WaterParcel = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(WaterParcel)
StateBuilder.clean_dynamic_module('WaterParcel')
from lib.nodes.waterparcel.waterparcel import WaterParcel


# ========== 方式1：只用默认指标 ==========
wp1 = WaterParcel(name='WP1', volume=100)
# ========== 方式2：添加指标 ==========
from datetime import datetime
wp2 = WaterParcel(
    name='WP2',
    volume=100,
    additive_indicators=[
        {'_class': 'NH4Indicator', 'name': 'NH4', 'mass': 0.035, 'acquire_keys': {('temperature', 'value'): 'temperature'}},
    ],
    nonadditive_indicators=[
        {'_class': 'TemperatureIndicator', 'name': 'temperature', 'value': 20},
    ],
    behaviour_running_order = ['state:temperature', 'state:NH4', 'update_additive_concentrations'],
    t = datetime.now(),
    delta_t = 1
)
wp2.run_behaviours()
print(wp2._state_index['NH4'].mass)