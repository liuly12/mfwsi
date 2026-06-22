import core.utilities as utilities
import core.constants as constants
from core.state import ContainerState as ContainerState
import lib.states.waterqualityindicators as WaterQualityIndicators

class WaterParcel(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("states", []).extend([attr for attr in ['volume', 'additive_indicators', 'nonadditive_indicators'] if attr not in self._attr_types["states"]])

        # NEW STATES ATTRIBUTES
        self.volume = kwargs.get("volume", 0)

        # DYNAMIC STATE COLLECTION: additive_indicators
        self._dynamic_configs['additive_indicators'] = {
            "family": 'WaterQualityIndicators.additive',
            "init_config_per_item": {'concentration': 0.0, 'mass': 0.0},
            "items": kwargs.get('additive_indicators', [])
        }
        setattr(self, 'additive_indicators', [])

        # DYNAMIC STATE COLLECTION: nonadditive_indicators
        self._dynamic_configs['nonadditive_indicators'] = {
            "family": 'WaterQualityIndicators.nonadditive',
            "init_config_per_item": {'value': 0.0},
            "items": kwargs.get('nonadditive_indicators', [])
        }
        setattr(self, 'nonadditive_indicators', [])

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['_validate_indicators'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['update_additive_concentrations'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['empty', 'copy', 'generate_blank_waterparcel', 'mix', 'remove', 'remove_proportion'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self._validate_indicators()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def _validate_indicators(self):
        """
        """
        self.update_additive_concentrations()
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def update_additive_concentrations(self):
        """更新所有可加性指标的浓度 = 质量 / 体积"""
        if not self.additive_indicators:
            return
        for additive_indicator in self.additive_indicators:
            additive_indicator.update_concentration_from_mass(self.volume)
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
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
    