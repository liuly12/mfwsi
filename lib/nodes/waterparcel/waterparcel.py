import core.utilities as utilities
import core.constants as constants
from core.state import ContainerState as ContainerState
import lib.states.waterqualityindicators as WaterQualityIndicators

class WaterParcel(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["states"].extend([attr for attr in ['volume'] if attr not in self._attr_types["states"]])
        self._attr_types["parameters"].extend([attr for attr in ['water_quality_indicators_info'] if attr not in self._attr_types["parameters"]])
        # NEW STATES ATTRIBUTES
        self.volume = kwargs.get("volume", 0)  # m3 - 水体积

        # NEW PARAMETERS ATTRIBUTES
        self.water_quality_indicators_info = kwargs.get("water_quality_indicators_info", {})  # - - 水质综合信息

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['_initialise_water_quality_indicators'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['update_additive_concentrations'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['remove', 'copy', 'remove_proportion', 'generate_blank_waterparcel', 'empty', 'mix'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # 执行初始化行为
        self._initialise_water_quality_indicators()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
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
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def update_additive_concentrations(self):
        """更新浓度"""
        for additive_indicator in self.water_quality_indicators_info['additive']:
            getattr(self, additive_indicator).update_concentration_from_mass(self.volume)
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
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
    
    def copy(self):
        """生成一个深度拷贝"""
        return utilities.deep_copy(self)
    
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
    
    def generate_blank_waterparcel(self):
        """生成一个空的水包，设置一样只是相关indicators的数值都为0"""
        blank = self.copy()
        blank.empty()
        return blank
    
    def empty(self):
        """清空水包的所有内容，包括水量和水质指标"""
        self.volume = 0
        
        # 清空所有指标
        all_indicator_names = self.water_quality_indicators_info['additive'] + self.water_quality_indicators_info['nonadditive']
        for indicator_name in all_indicator_names:
            getattr(self, indicator_name).empty()
    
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
    