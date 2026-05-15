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
StateBuilder.generate_class_code(AdditiveWaterQualityIndicator, folder_path = 'lib/states/waterqualityindicators')
StateBuilder.clean_dynamic_module('AdditiveWaterQualityIndicator')
#from lib.states.additivewaterqualityindicator import AdditiveWaterQualityIndicator
#WQI = AdditiveWaterQualityIndicator('WQI')
# NonAdditiveWaterQualityIndicator 类
template = StateTemplate(class_name='NonAdditiveWaterQualityIndicator', base_class='State')
template.add_attr(attr_name='value', attr_type='states', attr_value=0.0, attr_unit='-', attr_doc='状态数值')
def empty(self):
    """重置为空"""
    self.value = 0.0
template.add_behaviours(behaviour_type='auxiliary_behaviours', behaviours=[empty])
NonAdditiveWaterQualityIndicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(NonAdditiveWaterQualityIndicator, folder_path = 'lib/states/waterqualityindicators')
StateBuilder.clean_dynamic_module('NonAdditiveWaterQualityIndicator')
#from lib.states.nonadditivewaterqualityindicator import NonAdditiveWaterQualityIndicator
#WQI = NonAdditiveWaterQualityIndicator('WQI')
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
template.dep_manager.register('NonAdditiveWaterQualityIndicator', 'lib.states.waterqualityindicators.nonadditivewaterqualityindicator', 'NonAdditiveWaterQualityIndicator')
TemperatureIndicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(TemperatureIndicator, folder_path = 'lib/states/waterqualityindicators')
StateBuilder.clean_dynamic_module('TemperatureIndicator')
#from lib.states.temperatureindicator import TemperatureIndicator
#WQI = TemperatureIndicator('WQI')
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
template.dep_manager.register('AdditiveWaterQualityIndicator', 'lib.states.waterqualityindicators.additivewaterqualityindicator', 'AdditiveWaterQualityIndicator')
NH4Indicator = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(NH4Indicator, folder_path = 'lib/states/waterqualityindicators')
StateBuilder.clean_dynamic_module('NH4Indicator')
#from lib.states.nh4indicator import NH4Indicator
#WQI = NH4Indicator('WQI')
# %%
################################
# 例1.2 water parcel
################################
# WaterParcel 类
template = StateTemplate(class_name = 'WaterParcel', base_class='ContainerState')
template.add_attr(attr_name = 'volume', attr_type = 'states', attr_value = 0, attr_unit = 'm3', attr_doc = '水体积')
template.add_attr(attr_name = 'water_quality_indicators_info', attr_type = 'parameters', attr_value = {}, attr_unit = '-', attr_doc = '水质综合信息')

def _initialise_water_quality_indicators(self):
    """根据配置初始化水质指标实例"""
    # 获取状态定义存储
    water_quality_indicators_info = {'additive': [], 'nonadditive': []}
    if self.water_quality_indicators_info:
        for indicator_name, indicator_setting in self.water_quality_indicators_info.items():
            # 获取水质指标类
            indicator_type = indicator_setting.get('type', None)
            indicator_config = {k:v for k, v in indicator_setting.items() if k != 'type'} # 不直接用pop，不对原来dict做直接修改
            if not indicator_type:
                raise ValueError(f'WaterParcel中的{indicator_name}中的type没有设置，需在water_quality_indicators_info中传入')
            # 获取类名
            indicator_config['_class'] = f"WaterQualityIndicators.{indicator_config.get('_class')}"  
                
            # 创建状态定义
            self._create_state_instance(indicator_name, indicator_config)
            if indicator_type == 'additive':
                getattr(self, indicator_name).update_concentration_from_mass(self.volume) # 初始化浓度
    
            # 分类
            if indicator_type not in water_quality_indicators_info.keys():
                water_quality_indicators_info[indicator_type] = []
            water_quality_indicators_info[indicator_type].append(indicator_name)
    self.water_quality_indicators_info = water_quality_indicators_info

def update_additive_concentrations(self):
    """更新浓度"""
    for additive_indicator in self.water_quality_indicators_info['additive']:
        getattr(self, additive_indicator).update_concentration_from_mass(self.volume)

def empty(self):
    """清空水包的所有内容，包括水量和水质指标"""
    self.volume = 0
    
    # 清空所有指标
    all_indicator_names = self.water_quality_indicators_info['additive'] + self.water_quality_indicators_info['nonadditive']
    for indicator_name in all_indicator_names:
        getattr(self, indicator_name).empty()

def copy(self):
    """生成一个深度拷贝"""
    return utilities.deep_copy(self)
    
def generate_blank_waterparcel(self):
    """生成一个空的水包，设置一样只是相关indicators的数值都为0"""
    blank = self.copy()
    blank.empty()
    return blank

def mix(self, water_parcel: 'WaterParcel'):
    """与另一个水包掺混"""
    if water_parcel is None or water_parcel.volume <= 0:
        return
    
    # 检查两个水包是否具有相同类型和名称的水质指标
    for indicator_type in ['additive', 'nonadditive']:
        self_indicators = set(self._defined_states)
        other_indicators = set(water_parcel._defined_states)
        
        if self_indicators != other_indicators:
            raise ValueError(f"两个水包必须具有相同的{indicator_type}水质指标类型和名称")
    
    # 计算混合后的总体积
    total_volume = self.volume + water_parcel.volume
    
    # 处理可加性指标：质量相加
    for indicator_name in self.water_quality_indicators_info['additive']:
        self_indicator = getattr(self, indicator_name)
        other_indicator = getattr(water_parcel, indicator_name)
        
        # 质量相加
        self_indicator.mass += other_indicator.mass
        self_indicator.update_concentration_from_mass(total_volume)

    # 处理非可加性指标：体积加权平均
    for indicator_name in self.water_quality_indicators_info['nonadditive']:
        self_indicator = getattr(self, indicator_name)
        other_indicator = getattr(water_parcel, indicator_name)
        
        # 获取两个水包的指标值
        self_value = self_indicator.value
        other_value = other_indicator.value
        
        # 默认计算体积加权平均
        weighted_value = (self.volume * self_value + water_parcel.volume * other_value) / total_volume
            
        # 更新当前水包的指标值
        self_indicator.value = weighted_value
    
    # 更新当前水包的体积
    self.volume = total_volume
    
    # 清空被混合水包的状态
    #water_parcel.empty()

def remove(self, water_parcel: 'WaterParcel'):
    """
    从当前水包中移除指定水包的水量和水质（机械减法）
    """
    if water_parcel.volume - self.volume > 1e-9:
        raise ValueError(f"移除水量({water_parcel.volume}m³)超过现有水量({self.volume}m³)")
    
    # 检查指标是否存在
    for indicator_type in ['additive', 'nonadditive']:
        for indicator_name in water_parcel.water_quality_indicators_info[indicator_type]:
            if indicator_name not in self.water_quality_indicators_info[indicator_type]:
                raise ValueError(f"水质指标 '{indicator_name}' 不存在于当前水包的{indicator_type}类别中")
    
    # 机械减法：直接减去对应的值
    # 1. 减去体积
    self.volume = max(0, self.volume - water_parcel.volume)
    
    # 2. 减去可加性指标的质量
    for indicator_name in self.water_quality_indicators_info['additive']:
        self_indicator = getattr(self, indicator_name)
        other_indicator = getattr(water_parcel, indicator_name)
        
        # 检查质量是否足够
        if other_indicator.mass > self_indicator.mass:
            raise ValueError(f"移除质量({other_indicator.mass}kg)超过现有质量({self_indicator.mass}kg) for indicator '{indicator_name}'")
            
        # 机械减法：直接减去质量
        self_indicator.mass = max(0, self_indicator.mass - other_indicator.mass)
        self_indicator.update_concentration_from_mass(self.volume)

    # 3. 非可加性指标的值不做处理（注意：非可加性指标通常不直接相减）  

def remove_proportion(self, volume: float) -> 'WaterParcel':
    """
    按比例移除水量及水质
    """
    if volume < 0:
        raise ValueError("移除水量必须大于0")
    if volume - self.volume > 1e-9:
        raise ValueError(f"移除水量({volume}m³)超过现有水量({self.volume}m³)")
    
    # 计算移除比例
    removal_ratio = volume / self.volume if self.volume > 0 else 0
    
    # 创建被移除的水包
    removed_parcel = self.copy()
    removed_parcel.volume = volume
    self.volume = max(0, self.volume - volume)
    
    # 处理可加性指标
    for indicator_name in self.water_quality_indicators_info['additive']:
        indicator_obj = getattr(self, indicator_name)
        removed_mass = indicator_obj.mass * removal_ratio
        # 更新被移除水包中的指标
        removed_indicator = getattr(removed_parcel, indicator_name)
        removed_indicator.mass = removed_mass
        # 更新当前水包中的指标
        indicator_obj.mass -= removed_mass
        if removal_ratio == 1:
            indicator_obj.update_concentration_from_mass(self.volume)
    
    # 不处理非可加性指标
    
    return removed_parcel

template.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [_initialise_water_quality_indicators])
template.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [update_additive_concentrations])
template.add_behaviours(behaviour_type = 'auxiliary_behaviours', behaviours = [empty, copy, generate_blank_waterparcel, mix, remove, remove_proportion])
template.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
template.dep_manager.register('WaterQualityIndicators', 'lib.states.waterqualityindicators')
WaterParcel = StateBuilder.create_state_class(template)
StateBuilder.generate_class_code(WaterParcel)
StateBuilder.clean_dynamic_module('WaterParcel')
from lib.nodes.waterparcel.waterparcel import WaterParcel
water_quality_indicators_info = {
    "temperature": {
        "type": "nonadditive",
        "_class": "TemperatureIndicator",
        "init_config": {"value": 20},
        "acquire_keys": {('WaterParcel', 'temperature'): 'ambient_temp'}
    },
    "NH4": {
        "type": "additive",
        "_class": "NH4Indicator",
        "init_config": {"mass": 0.035},
        "acquire_keys": {('temperature', 'value'): 'temperature'}
    },
}
WP = WaterParcel(name='WP', water_quality_indicators_info = water_quality_indicators_info, behaviour_running_order = ['state:temperature', 'state:NH4'])
#print_instance_attributes(WP.temperature)
# 测试copy
WP1 = WP.copy()
print_instance_attributes(WP1.temperature)
