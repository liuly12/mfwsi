import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class Households(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['wastewater'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['population', 'per_capita_water_use', 'return_factor'] if attr not in self._attr_types["parameters"]])

        # NEW OUTPUTS ATTRIBUTES
        _cfg_wastewater = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_wastewater = kwargs.get("wastewater", {})
        if isinstance(_ovr_wastewater, dict):
            _cfg_wastewater["init_config"] = utilities.recursive_override_dicts(
                _cfg_wastewater["init_config"],
                _ovr_wastewater
            )
        self._pending_state_configs["wastewater"] = _cfg_wastewater
        self._defined_states["static"].append("wastewater")
        setattr(self, "wastewater", None)

        # m³ - 生成的污水量
        # NEW STATES ATTRIBUTES
        _cfg_storage = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_storage = kwargs.get("storage", {})
        if isinstance(_ovr_storage, dict):
            _cfg_storage["init_config"] = utilities.recursive_override_dicts(
                _cfg_storage["init_config"],
                _ovr_storage
            )
        self._pending_state_configs["storage"] = _cfg_storage
        self._defined_states["static"].append("storage")
        setattr(self, "storage", None)

        # m³ - 暂无实际蓄水（占位，保持一致性）
        # NEW PARAMETERS ATTRIBUTES
        self.population = kwargs.get("population", 1000)

        # capita - 服务人口
        self.per_capita_water_use = kwargs.get("per_capita_water_use", 150)

        # L/capita/day - 人均用水量
        self.return_factor = kwargs.get("return_factor", 0.9)

        # (0~1) - 用水→排水系数（0.8=80%的水变成污水）
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['generate_wastewater'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def generate_wastewater(self):
        """
        生成生活污水
        Q_wastewater = population × per_capita_water_use × return_factor
        """
        ww_flow = (
            self.population *
            self.per_capita_water_use *
            self.return_factor /
            constants.M3_TO_L  # L → m³
        )
    
        self.wastewater.empty()
        self.wastewater.volume = ww_flow
    