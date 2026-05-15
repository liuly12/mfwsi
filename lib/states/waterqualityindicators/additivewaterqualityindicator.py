import core.utilities as utilities
import core.constants as constants
from core.state import State as State

class AdditiveWaterQualityIndicator(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["states"].extend([attr for attr in ['mass', 'concentration'] if attr not in self._attr_types["states"]])
        # NEW STATES ATTRIBUTES
        self.mass = kwargs.get("mass", 0.0)  # kg - 物质质量
        self.concentration = kwargs.get("concentration", 0.0)  # mg/l - 物质浓度

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['update_concentration_from_mass', 'empty'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def update_concentration_from_mass(self, volume: float):
        """根据浓度更新质量"""
        self.concentration = self.mass / max(1e-9, volume) * 1000  # kg/m3 -> mg/L
    
    def empty(self):
        """重置为空"""
        self.mass = 0.0
        self.concentration = 0.0
    