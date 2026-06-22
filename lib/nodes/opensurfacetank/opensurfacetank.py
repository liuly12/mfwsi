import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class OpenSurfaceTank(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['inflow', 'potential_et'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['outflow', 'actual_et'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['area', 'depth', 'capacity'] if attr not in self._attr_types["parameters"]])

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

        _cfg_potential_et = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_potential_et = kwargs.get("potential_et", {})
        if isinstance(_ovr_potential_et, dict):
            _cfg_potential_et["init_config"] = utilities.recursive_override_dicts(
                _cfg_potential_et["init_config"],
                _ovr_potential_et
            )
        self._pending_state_configs["potential_et"] = _cfg_potential_et
        self._defined_states["static"].append("potential_et")
        setattr(self, "potential_et", None)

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

        _cfg_actual_et = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_actual_et = kwargs.get("actual_et", {})
        if isinstance(_ovr_actual_et, dict):
            _cfg_actual_et["init_config"] = utilities.recursive_override_dicts(
                _cfg_actual_et["init_config"],
                _ovr_actual_et
            )
        self._pending_state_configs["actual_et"] = _cfg_actual_et
        self._defined_states["static"].append("actual_et")
        setattr(self, "actual_et", None)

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
        self.area = kwargs.get("area", 10)

        self.depth = kwargs.get("depth", 1)

        self.capacity = kwargs.get("capacity", 1000000000.0)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_waterparcel'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['mass_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self.validate_waterparcel()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_waterparcel(self):
        """重新初始化所有waterparcel里面的waterqualityindicators""" 
        self.capacity = self.area * self.depth # [m3]
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def mass_balance(self):
        """
        水箱质量平衡计算
        完整处理水量、质量、浓度的同步更新，确保物质守恒
        """
        self.storage.mix(self.inflow)
        # 判断产流
        self.outflow.empty()
        if self.storage.volume > self.capacity:
            self.outflow = self.storage.remove_proportion(self.storage.volume - self.capacity)
        # 计算蒸发
        self.actual_et = self.potential_et.copy()
        if self.storage.volume < self.potential_et.volume:
            self.actual_et.volume = self.storage.volume
        self.storage.remove(self.actual_et)
    