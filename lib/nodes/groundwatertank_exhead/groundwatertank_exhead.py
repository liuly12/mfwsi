import core.utilities as utilities
import core.constants as constants
from lib.nodes.groundwatertank.groundwatertank import GroundwaterTank as GroundwaterTank
from lib.nodes.waterparcel import WaterParcel as WaterParcel

class GroundwaterTank_ExHead(GroundwaterTank):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['update_head'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def update_head(self):
        """更新head"""
        self.storage.volume = (self.head - self.z_bottom) * self.s * self.area # [m3] head 保持不变
    