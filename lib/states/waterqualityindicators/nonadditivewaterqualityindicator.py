import core.utilities as utilities
import core.constants as constants
from core.state import State as State

class NonAdditiveWaterQualityIndicator(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["states"].extend([attr for attr in ['value'] if attr not in self._attr_types["states"]])
        # NEW STATES ATTRIBUTES
        self.value = kwargs.get("value", 0.0)  # - - 状态数值

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['empty'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def empty(self):
        """重置为空"""
        self.value = 0.0
    