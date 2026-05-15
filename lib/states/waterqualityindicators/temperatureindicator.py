import core.utilities as utilities
import core.constants as constants
from lib.states.waterqualityindicators.nonadditivewaterqualityindicator import NonAdditiveWaterQualityIndicator as NonAdditiveWaterQualityIndicator

class TemperatureIndicator(NonAdditiveWaterQualityIndicator):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['ambient_temp'] if attr not in self._attr_types["inputs"]])
        self._attr_types["parameters"].extend([attr for attr in ['heat_transfer_coeff'] if attr not in self._attr_types["parameters"]])
        # NEW INPUTS ATTRIBUTES
        self.ambient_temp = kwargs.get("ambient_temp", 25.0)  # °C - 环境温度

        # NEW PARAMETERS ATTRIBUTES
        self.heat_transfer_coeff = kwargs.get("heat_transfer_coeff", 0.05)  # W/m²·K - 热交换系数

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['apply_heat_transfer'] if behaviour_name not in self._behaviours["run_behaviours"]])
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def apply_heat_transfer(self):
        """应用热交换（牛顿冷却定律）"""
        temp_diff = self.ambient_temp - self.value
        temp_change = self.heat_transfer_coeff * temp_diff * self.delta_t
        self.value += temp_change
    