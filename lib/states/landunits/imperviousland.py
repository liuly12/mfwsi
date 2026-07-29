import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from lib.states.landunits.landunit import LandUnit as LandUnit
from lib.nodes.opensurfacetank import OpenSurfaceTank as OpenSurfaceTank

class ImperviousLand(LandUnit):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['calculate_potential_et', 'state:depression_storage', 'assign_runoffs']

        # 初始化属性分类容器
        self._attr_types.setdefault("states", []).extend([attr for attr in ['depression_storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['depression_storage_depth', 'evaporation_reduction_factor'] if attr not in self._attr_types["parameters"]])

        # NEW STATES ATTRIBUTES
        _cfg_depression_storage = {'_class': 'OpenSurfaceTank', 'init_config': {'area': utilities.DeferredExpr('{self.area}', depends=['self.area']), 'depth': utilities.DeferredExpr('{self.depression_storage_depth}', depends=['self.depression_storage_depth'])}, 'acquire_keys': {('ImperviousLand', 'potential_et'): 'potential_et', ('ImperviousLand', 'rainfall'): 'inflow'}}
        _ovr_depression_storage = kwargs.get("depression_storage", {})
        if isinstance(_ovr_depression_storage, dict):
            _cfg_depression_storage["init_config"] = utilities.recursive_override_dicts(
                _cfg_depression_storage["init_config"],
                _ovr_depression_storage
            )
        self._pending_state_configs["depression_storage"] = _cfg_depression_storage
        self._defined_states["static"].append("depression_storage")
        setattr(self, "depression_storage", None)

        # - - 地表洼蓄/积水量
        # NEW PARAMETERS ATTRIBUTES
        self.depression_storage_depth = kwargs.get("depression_storage_depth", 0.002)

        # m - 洼蓄深度容量，典型值 1.5~3 mm，不透水地表取低值
        self.evaporation_reduction_factor = kwargs.get("evaporation_reduction_factor", 0.5)

        # (0~1) - 地表蒸发折减系数，不透水地表蒸发能力弱于水面蒸发
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['calculate_potential_et', 'assign_runoffs'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def calculate_potential_et(self):
        """
        不透水地表产流计算
        逻辑：降雨 → 填充洼蓄 → 产流 → 蒸发
        """
        potential_et = self.reference_et.copy()
        potential_et.remove_proportion(potential_et.volume * (1 - self.evaporation_reduction_factor)) # [m3]
        self.publish(('ImperviousLand', 'potential_et'), potential_et, self._bulletinboard)
    
    def assign_runoffs(self):
        """赋值出流"""
        self.actual_et = self.depression_storage.actual_et
        self.surface_runoff = self.depression_storage.outflow
        self.subsurface_runoff.empty()
        self.percolation.empty()
    