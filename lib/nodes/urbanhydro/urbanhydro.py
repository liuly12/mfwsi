import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState
from lib.states.landunits.imperviousland import ImperviousLand as ImperviousLand
from lib.nodes.households.households import Households as Households
from lib.nodes.sewersystem.sewersystem import SewerSystem as SewerSystem

class UrbanHydro(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['prepare_climate', 'state:imperviousland', 'state:households', 'distribute_inflows', 'state:combined_sewer', 'state:storm_sewer', 'state:sanitary_sewer', 'update_outputs']

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['rainfall', 'reference_et', 'temperature'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['actual_et', 'sewage_to_wwtp', 'cso_overflow', 'storm_discharge', 'leakage_to_gw'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['imperviousland', 'households', 'combined_sewer', 'storm_sewer', 'sanitary_sewer'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['combined_fraction'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        self.rainfall = kwargs.get("rainfall", 0)

        # mm - 降雨
        self.reference_et = kwargs.get("reference_et", 0)

        # mm - 参考蒸发
        self.temperature = kwargs.get("temperature", 20)

        # °C - 气温
        # NEW OUTPUTS ATTRIBUTES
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

        #  - 
        _cfg_sewage_to_wwtp = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_sewage_to_wwtp = kwargs.get("sewage_to_wwtp", {})
        if isinstance(_ovr_sewage_to_wwtp, dict):
            _cfg_sewage_to_wwtp["init_config"] = utilities.recursive_override_dicts(
                _cfg_sewage_to_wwtp["init_config"],
                _ovr_sewage_to_wwtp
            )
        self._pending_state_configs["sewage_to_wwtp"] = _cfg_sewage_to_wwtp
        self._defined_states["static"].append("sewage_to_wwtp")
        setattr(self, "sewage_to_wwtp", None)

        # 排向 WWTP 的污水（需 arc 连接到 WWTP 节点） - 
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

        #  - 
        _cfg_storm_discharge = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_storm_discharge = kwargs.get("storm_discharge", {})
        if isinstance(_ovr_storm_discharge, dict):
            _cfg_storm_discharge["init_config"] = utilities.recursive_override_dicts(
                _cfg_storm_discharge["init_config"],
                _ovr_storm_discharge
            )
        self._pending_state_configs["storm_discharge"] = _cfg_storm_discharge
        self._defined_states["static"].append("storm_discharge")
        setattr(self, "storm_discharge", None)

        #  - 
        _cfg_leakage_to_gw = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_leakage_to_gw = kwargs.get("leakage_to_gw", {})
        if isinstance(_ovr_leakage_to_gw, dict):
            _cfg_leakage_to_gw["init_config"] = utilities.recursive_override_dicts(
                _cfg_leakage_to_gw["init_config"],
                _ovr_leakage_to_gw
            )
        self._pending_state_configs["leakage_to_gw"] = _cfg_leakage_to_gw
        self._defined_states["static"].append("leakage_to_gw")
        setattr(self, "leakage_to_gw", None)

        #  - 
        # NEW STATES ATTRIBUTES
        _cfg_imperviousland = {'_class': 'ImperviousLand', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'rainfall_imperviousland'): 'rainfall', ('UrbanHydro', 'reference_et_imperviousland'): 'reference_et'}}
        _ovr_imperviousland = kwargs.get("imperviousland", {})
        if isinstance(_ovr_imperviousland, dict):
            _cfg_imperviousland["init_config"] = utilities.recursive_override_dicts(
                _cfg_imperviousland["init_config"],
                _ovr_imperviousland
            )
        self._pending_state_configs["imperviousland"] = _cfg_imperviousland
        self._defined_states["static"].append("imperviousland")
        setattr(self, "imperviousland", None)

        #  - 
        _cfg_households = {'_class': 'Households', 'init_config': {}}
        _ovr_households = kwargs.get("households", {})
        if isinstance(_ovr_households, dict):
            _cfg_households["init_config"] = utilities.recursive_override_dicts(
                _cfg_households["init_config"],
                _ovr_households
            )
        self._pending_state_configs["households"] = _cfg_households
        self._defined_states["static"].append("households")
        setattr(self, "households", None)

        #  - 
        _cfg_combined_sewer = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'inflow_combined'): 'inflow'}}
        _ovr_combined_sewer = kwargs.get("combined_sewer", {})
        if isinstance(_ovr_combined_sewer, dict):
            _cfg_combined_sewer["init_config"] = utilities.recursive_override_dicts(
                _cfg_combined_sewer["init_config"],
                _ovr_combined_sewer
            )
        self._pending_state_configs["combined_sewer"] = _cfg_combined_sewer
        self._defined_states["static"].append("combined_sewer")
        setattr(self, "combined_sewer", None)

        #  - 
        _cfg_storm_sewer = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'inflow_storm'): 'inflow'}}
        _ovr_storm_sewer = kwargs.get("storm_sewer", {})
        if isinstance(_ovr_storm_sewer, dict):
            _cfg_storm_sewer["init_config"] = utilities.recursive_override_dicts(
                _cfg_storm_sewer["init_config"],
                _ovr_storm_sewer
            )
        self._pending_state_configs["storm_sewer"] = _cfg_storm_sewer
        self._defined_states["static"].append("storm_sewer")
        setattr(self, "storm_sewer", None)

        #  - 
        _cfg_sanitary_sewer = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'inflow_sanitary'): 'inflow'}}
        _ovr_sanitary_sewer = kwargs.get("sanitary_sewer", {})
        if isinstance(_ovr_sanitary_sewer, dict):
            _cfg_sanitary_sewer["init_config"] = utilities.recursive_override_dicts(
                _cfg_sanitary_sewer["init_config"],
                _ovr_sanitary_sewer
            )
        self._pending_state_configs["sanitary_sewer"] = _cfg_sanitary_sewer
        self._defined_states["static"].append("sanitary_sewer")
        setattr(self, "sanitary_sewer", None)

        #  - 
        # NEW PARAMETERS ATTRIBUTES
        self.combined_fraction = kwargs.get("combined_fraction", 0.6)

        # (0~1) - 合流制面积占比（0=全分流，1=全合流）
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_settings'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['prepare_climate', 'distribute_inflows', 'update_outputs'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self.validate_settings()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_settings(self):
        pass
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def prepare_climate(self):
        """气候数据 → imperviousland"""
        rainfall = self.actual_et.generate_blank_waterparcel()
        rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
        self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)
    
        et = self.actual_et.generate_blank_waterparcel()
        et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
        self.publish(('UrbanHydro', 'reference_et_imperviousland'), et, self._bulletinboard)
    
    def distribute_inflows(self):
        """按合流/分流比例分配雨水和污水到三个管网"""
        stormwater = self.imperviousland.surface_runoff.copy()
        wastewater = self.households.wastewater.copy()
        
        # 合流部分
        sw_to_be_combined = stormwater.remove_proportion(stormwater.volume * self.combined_fraction)
        ww_to_be_combined = wastewater.remove_proportion(wastewater.volume * self.combined_fraction)
        sw_to_be_combined.mix(ww_to_be_combined)
        self.publish(('UrbanHydro', 'inflow_combined'), sw_to_be_combined, self._bulletinboard)
        
        # 分流-雨水管
        self.publish(('UrbanHydro', 'inflow_storm'), stormwater, self._bulletinboard)
        
        # 分流-污水管
        self.publish(('UrbanHydro', 'inflow_sanitary'), wastewater, self._bulletinboard)
    
    def update_outputs(self):
        """汇总所有输出"""
        self.actual_et = self.imperviousland.actual_et.copy()
        
        # 排向 WWTP 的污水（合并合流管+污水管出流）
        self.sewage_to_wwtp = self.combined_sewer.outflow.copy()
        self.sewage_to_wwtp.mix(self.sanitary_sewer.outflow.copy())
        
        # CSO 溢流
        self.cso_overflow = self.combined_sewer.overflow.copy()
        
        # 雨水排放（storm_outflow + storm_overflow）
        self.storm_discharge = self.storm_sewer.outflow.copy()
        self.storm_discharge.mix(self.storm_sewer.overflow.copy())
        
        # 总渗漏
        self.leakage_to_gw = self.combined_sewer.leakage_to_groundwater.copy()
        self.leakage_to_gw.mix(self.storm_sewer.leakage_to_groundwater.copy())
        self.leakage_to_gw.mix(self.sanitary_sewer.leakage_to_groundwater.copy())
    