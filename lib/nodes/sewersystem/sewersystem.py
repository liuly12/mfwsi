import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class SewerSystem(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['stormwater_inflow', 'sanitary_inflow'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['outflow', 'cso_overflow', 'leakage_to_groundwater'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['total_storage_capacity', 'max_outflow_rate', 'leakage_fraction'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        _cfg_stormwater_inflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_stormwater_inflow = kwargs.get("stormwater_inflow", {})
        if isinstance(_ovr_stormwater_inflow, dict):
            _cfg_stormwater_inflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_stormwater_inflow["init_config"],
                _ovr_stormwater_inflow
            )
        self._pending_state_configs["stormwater_inflow"] = _cfg_stormwater_inflow
        self._defined_states["static"].append("stormwater_inflow")
        setattr(self, "stormwater_inflow", None)

        _cfg_sanitary_inflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_sanitary_inflow = kwargs.get("sanitary_inflow", {})
        if isinstance(_ovr_sanitary_inflow, dict):
            _cfg_sanitary_inflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_sanitary_inflow["init_config"],
                _ovr_sanitary_inflow
            )
        self._pending_state_configs["sanitary_inflow"] = _cfg_sanitary_inflow
        self._defined_states["static"].append("sanitary_inflow")
        setattr(self, "sanitary_inflow", None)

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

        _cfg_cso_overflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_cso_overflow = kwargs.get("cso_overflow", {})
        if isinstance(_ovr_cso_overflow, dict):
            _cfg_cso_overflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_cso_overflow["init_config"],
                _ovr_cso_overflow
            )
        self._pending_state_configs["cso_overflow"] = _cfg_cso_overflow
        self._defined_states["static"].append("cso_overflow")
        setattr(self, "cso_overflow", None)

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
        self.total_storage_capacity = kwargs.get("total_storage_capacity", 1000.0)

        self.max_outflow_rate = kwargs.get("max_outflow_rate", 43200)

        self.leakage_fraction = kwargs.get("leakage_fraction", 0.0)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['sewer_water_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def sewer_water_balance(self):
        """
        概念性排水系统水量平衡
        逻辑：接收入流 → 管网蒸发 → 蓄满/出流/溢流 → 管网渗漏
    
        物理过程链：
        1. 汇入 → 地表径流和污水混合进入管网
        2. 蒸发 → 明渠/检查井暴露水面的少量蒸发
        3. 出流 → 受下游处理/排放能力限制的有序排出
        4. 溢流 → 超出总调蓄容积的水溢流至河道
        5. 渗漏 → 管壁破损导致的水量损失到地下水
        """
        # ===== 1. 总入流 = 地表径流 + 生活污水 =====
        self.storage.mix(self.stormwater_inflow)
        self.storage.mix(self.sanitary_inflow)
    
        # ===== 2. 受控出流（受下游处理能力限制） =====
        potential_outflow = min(
            self.max_outflow_rate,   # 下游处理能力上限
            self.storage.volume                  # 实际可出流的水量
        )
        self.outflow = self.storage.remove_proportion(potential_outflow)
    
        # ===== 3. 溢流判断（蒸发和出流后仍超出调蓄容积） =====
        self.cso_overflow.empty()
        if self.storage.volume > self.total_storage_capacity:
            excess = self.storage.volume - self.total_storage_capacity
            self.cso_overflow = self.storage.remove_proportion(excess)
    
        # ===== 4. 管网渗漏（与当前蓄水量成正比）=====
        leakage_vol = self.storage.volume * self.leakage_fraction
        self.leakage_to_groundwater = self.storage.remove_proportion(leakage_vol)
    