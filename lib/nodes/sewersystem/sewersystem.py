import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class SewerSystem(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['inflow'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['outflow', 'overflow', 'leakage_to_groundwater'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['total_storage_capacity', 'max_outflow_rate', 'leakage_fraction'] if attr not in self._attr_types["parameters"]])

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

        # m³ - 总入流（stormwater/wastewater 已由上层按比例混合）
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

        # m³ - 受控出流（排向 WWTP 或河道）
        _cfg_overflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_overflow = kwargs.get("overflow", {})
        if isinstance(_ovr_overflow, dict):
            _cfg_overflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_overflow["init_config"],
                _ovr_overflow
            )
        self._pending_state_configs["overflow"] = _cfg_overflow
        self._defined_states["static"].append("overflow")
        setattr(self, "overflow", None)

        # m³ - 超载溢流（CSO/雨水溢流，直接排河）
        _cfg_leakage_to_groundwater = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_leakage_to_groundwater = kwargs.get("leakage_to_groundwater", {})
        if isinstance(_ovr_leakage_to_groundwater, dict):
            _cfg_leakage_to_groundwater["init_config"] = utilities.recursive_override_dicts(
                _cfg_leakage_to_groundwater["init_config"],
                _ovr_leakage_to_groundwater
            )
        self._pending_state_configs["leakage_to_groundwater"] = _cfg_leakage_to_groundwater
        self._defined_states["static"].append("leakage_to_groundwater")
        setattr(self, "leakage_to_groundwater", None)

        # m³ - 管网渗漏损失（汇入地下水模块）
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

        # m³ - 管网系统当前蓄水量（管段+检查井调蓄总和）
        # NEW PARAMETERS ATTRIBUTES
        self.total_storage_capacity = kwargs.get("total_storage_capacity", 1000.0)

        # m³ - 管网系统总调蓄容积（管段容积+检查井容积+调节池）
        self.max_outflow_rate = kwargs.get("max_outflow_rate", 43200)

        # m³/day - 下游最大排放能力（WWTP处理上限 或 排河口过流能力）
        self.leakage_fraction = kwargs.get("leakage_fraction", 0.0)

        # (0~1) - 管网渗漏占当前蓄水量的比例（0=完全密封，0.05~0.15=老旧管网）
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['sewer_water_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def sewer_water_balance(self):
        """
        概念性排水系统水量平衡（Generic：不区分入流来源）
        
        物理过程链：
        1. 汇入 → 接收上层分配的总入流
        2. 出流 → 受下游处理/排放能力限制的有序排出
        3. 溢流 → 超出总调蓄容积的水溢流至河道
        4. 渗漏 → 管壁破损导致的水量损失到地下水
        """
        # ===== 1. 总入流 =====
        self.storage.mix(self.inflow)
        
        # ===== 2. 管网渗漏 =====
        leakage_vol = self.storage.volume * self.leakage_fraction
        self.leakage_to_groundwater = self.storage.remove_proportion(leakage_vol)
    
        # ===== 3. 受控出流 =====
        potential_outflow = min(self.max_outflow_rate, self.storage.volume)
        self.outflow = self.storage.remove_proportion(potential_outflow)
    
        # ===== 4. 溢流 =====
        self.overflow.empty()
        if self.storage.volume > self.total_storage_capacity:
            excess = self.storage.volume - self.total_storage_capacity
            self.overflow = self.storage.remove_proportion(excess)
    