import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class WWTP(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['inflow'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['treated_effluent', 'bypass'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage', 'storm_tank'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['treatment_capacity', 'storm_tank_capacity', 'bypass_fraction'] if attr not in self._attr_types["parameters"]])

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

        # m³ - 进水（来自管网）
        # NEW OUTPUTS ATTRIBUTES
        _cfg_treated_effluent = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_treated_effluent = kwargs.get("treated_effluent", {})
        if isinstance(_ovr_treated_effluent, dict):
            _cfg_treated_effluent["init_config"] = utilities.recursive_override_dicts(
                _cfg_treated_effluent["init_config"],
                _ovr_treated_effluent
            )
        self._pending_state_configs["treated_effluent"] = _cfg_treated_effluent
        self._defined_states["static"].append("treated_effluent")
        setattr(self, "treated_effluent", None)

        # m³ - 处理达标出水（排入河道）
        _cfg_bypass = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_bypass = kwargs.get("bypass", {})
        if isinstance(_ovr_bypass, dict):
            _cfg_bypass["init_config"] = utilities.recursive_override_dicts(
                _cfg_bypass["init_config"],
                _ovr_bypass
            )
        self._pending_state_configs["bypass"] = _cfg_bypass
        self._defined_states["static"].append("bypass")
        setattr(self, "bypass", None)

        # m³ - 绕过处理直排河道（仅当调节池满时发生）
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

        # m³ - 当前处理池蓄水量
        _cfg_storm_tank = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_storm_tank = kwargs.get("storm_tank", {})
        if isinstance(_ovr_storm_tank, dict):
            _cfg_storm_tank["init_config"] = utilities.recursive_override_dicts(
                _cfg_storm_tank["init_config"],
                _ovr_storm_tank
            )
        self._pending_state_configs["storm_tank"] = _cfg_storm_tank
        self._defined_states["static"].append("storm_tank")
        setattr(self, "storm_tank", None)

        # m³ - 调节池暂存水量（超量时暂存，下一步退回处理）
        # NEW PARAMETERS ATTRIBUTES
        self.treatment_capacity = kwargs.get("treatment_capacity", 86400.0)

        # m³/day - 最大处理能力
        self.storm_tank_capacity = kwargs.get("storm_tank_capacity", 10000.0)

        # m³ - 调节池最大容量
        self.bypass_fraction = kwargs.get("bypass_fraction", 0.0)

        # (0~1) - 调节池满后 bypass 比例（0=全部暂存直到满，1=全部直排）
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['wwtp_process'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def wwtp_process(self):
        """
        WWTP 处理过程（含调节池暂存机制）：
        1. 入流 → 处理池
        2. 优先从调节池退回暂存水再处理（避免虚假 bypass）
        3. 受处理能力限制，有序处理出水
        4. 超量水先存入调节池
        5. 调节池满后才 bypass 直排河道
        """
        # ===== 1. 入流 =====
        self.storage.mix(self.inflow)
        
        # ===== 2. 优先处理调节池上一步暂存的水 =====
        if self.storm_tank.volume > constants.FLOAT_ACCURACY:
            reclaim = min(
                self.treatment_capacity - self.storage.volume,  # 剩余处理能力
                self.storm_tank.volume
            )
            if reclaim > 0:
                reclaimed = self.storm_tank.remove_proportion(reclaim)
                self.storage.mix(reclaimed)
        
        # ===== 3. 处理出水 =====
        treatable = min(self.treatment_capacity, self.storage.volume)
        self.treated_effluent = self.storage.remove_proportion(treatable)
        
        # ===== 4. 超量水暂存到调节池 =====
        if self.storage.volume > constants.FLOAT_ACCURACY:
            # 剩余水全部尝试存入调节池
            remaining = self.storage.volume
            storm_space = self.storm_tank_capacity - self.storm_tank.volume
            
            if remaining <= storm_space:
                # 调节池有空间，全部暂存
                to_store = self.storage.remove_proportion(remaining)
                self.storm_tank.mix(to_store)
            else:
                # 调节池不够，先存满
                if storm_space > 0:
                    to_store = self.storage.remove_proportion(storm_space)
                    self.storm_tank.mix(to_store)
                # 剩余 bypass
                still_remaining = self.storage.volume
                if still_remaining > constants.FLOAT_ACCURACY:
                    self.bypass = self.storage.remove_proportion(still_remaining)
    