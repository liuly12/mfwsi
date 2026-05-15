import core.utilities as utilities
import core.constants as constants
import math as math
from lib.states.waterqualityindicators.additivewaterqualityindicator import AdditiveWaterQualityIndicator as AdditiveWaterQualityIndicator

class NH4Indicator(AdditiveWaterQualityIndicator):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['temperature', 'base_temperature'] if attr not in self._attr_types["inputs"]])
        self._attr_types["outputs"].extend([attr for attr in ['nitrification_loss'] if attr not in self._attr_types["outputs"]])
        self._attr_types["states"].extend([attr for attr in ['nitrification_rate', 'volatilization_rate'] if attr not in self._attr_types["states"]])
        self._attr_types["parameters"].extend([attr for attr in ['nitrification_q10', 'volatilization_q10', 'base_nitrification_rate', 'base_volatilization_rate'] if attr not in self._attr_types["parameters"]])
        # NEW INPUTS ATTRIBUTES
        self.temperature = kwargs.get("temperature", 20.0)  # °C - 
        self.base_temperature = kwargs.get("base_temperature", 20.0)  # °C - 参考基础温度

        # NEW OUTPUTS ATTRIBUTES
        self.nitrification_loss = kwargs.get("nitrification_loss", 0)  # kg - 硝化损失

        # NEW STATES ATTRIBUTES
        self.nitrification_rate = kwargs.get("nitrification_rate", 0.1)  # - - 硝化速率
        self.volatilization_rate = kwargs.get("volatilization_rate", 0.05)  # - - 挥发速率

        # NEW PARAMETERS ATTRIBUTES
        self.nitrification_q10 = kwargs.get("nitrification_q10", 1.8)  # - - 参考硝化速率常数
        self.volatilization_q10 = kwargs.get("volatilization_q10", 2.5)  # - - 参考挥发速率常数
        self.base_nitrification_rate = kwargs.get("base_nitrification_rate", 0.1)  # 1/day - 参考硝化速率常数
        self.base_volatilization_rate = kwargs.get("base_volatilization_rate", 0.05)  # 1/day - 参考挥发速率常数

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['apply_nitrification', 'apply_volatilization'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['temperature_adjustment'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
    # ----------------- NEW RUN_BEHAVIOURS 方法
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
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def temperature_adjustment(self, base_rate, temperature, q10, base_temperature):
        """应用Q10温度修正"""
        return base_rate * (q10 ** ((temperature - base_temperature) / 10.0))
    