import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class RoutingTank(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['inflow'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['outflow'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['residence_time', 'capacity'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        _cfg_inflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_inflow = kwargs.get("inflow", {})
        if isinstance(_ovr_inflow, dict):
            _cfg_inflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_inflow["init_config"],
                _ovr_inflow
            )
        self._pending_state_configs["inflow"] = _cfg_inflow
        self._defined_states["static"].append("inflow")
        setattr(self, "inflow", None)

        # NEW OUTPUTS ATTRIBUTES
        _cfg_outflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_outflow = kwargs.get("outflow", {})
        if isinstance(_ovr_outflow, dict):
            _cfg_outflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_outflow["init_config"],
                _ovr_outflow
            )
        self._pending_state_configs["outflow"] = _cfg_outflow
        self._defined_states["static"].append("outflow")
        setattr(self, "outflow", None)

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

        # NEW PARAMETERS ATTRIBUTES
        self.residence_time = kwargs.get("residence_time", 1)

        self.capacity = kwargs.get("capacity", 1000000000.0)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['mass_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def mass_balance(self):
        """
        水箱质量平衡计算
        完整处理水量、质量、浓度的同步更新，确保物质守恒
        """
        self.storage.mix(self.inflow)
        
        outflow_volume = self.storage.volume / self.residence_time
        self.outflow = self.storage.remove_proportion(outflow_volume)
    