import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState
from lib.states.landunits.imperviousland import ImperviousLand as ImperviousLand
from lib.nodes.sewersystem.sewersystem import SewerSystem as SewerSystem

class UrbanHydro(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['prepare_climate', 'state:imperviousland', 'state:sewersystem', 'update_outputs']

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['rainfall', 'reference_et', 'temperature'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['actual_et', 'sewage_discharge', 'leakage'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['sewersystem', 'imperviousland'] if attr not in self._attr_types["states"]])

        # NEW INPUTS ATTRIBUTES
        self.rainfall = kwargs.get("rainfall", 0)

        self.reference_et = kwargs.get("reference_et", 0)

        self.temperature = kwargs.get("temperature", 20)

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

        _cfg_sewage_discharge = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_sewage_discharge = kwargs.get("sewage_discharge", {})
        if isinstance(_ovr_sewage_discharge, dict):
            _cfg_sewage_discharge["init_config"] = utilities.recursive_override_dicts(
                _cfg_sewage_discharge["init_config"],
                _ovr_sewage_discharge
            )
        self._pending_state_configs["sewage_discharge"] = _cfg_sewage_discharge
        self._defined_states["static"].append("sewage_discharge")
        setattr(self, "sewage_discharge", None)

        _cfg_leakage = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_leakage = kwargs.get("leakage", {})
        if isinstance(_ovr_leakage, dict):
            _cfg_leakage["init_config"] = utilities.recursive_override_dicts(
                _cfg_leakage["init_config"],
                _ovr_leakage
            )
        self._pending_state_configs["leakage"] = _cfg_leakage
        self._defined_states["static"].append("leakage")
        setattr(self, "leakage", None)

        # NEW STATES ATTRIBUTES
        _cfg_sewersystem = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('imperviousland', 'surface_runoff'): 'stormwater_inflow'}}
        _ovr_sewersystem = kwargs.get("sewersystem", {})
        if isinstance(_ovr_sewersystem, dict):
            _cfg_sewersystem["init_config"] = utilities.recursive_override_dicts(
                _cfg_sewersystem["init_config"],
                _ovr_sewersystem
            )
        self._pending_state_configs["sewersystem"] = _cfg_sewersystem
        self._defined_states["static"].append("sewersystem")
        setattr(self, "sewersystem", None)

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

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_settings'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['prepare_climate', 'update_outputs'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self.validate_settings()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_settings(self):
        """根据配置初始化土地单元实例"""
        pass
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def prepare_climate(self):
        """准备气候数据"""
        # [WaterParcel]
        rainfall = self.actual_et.generate_blank_waterparcel()
        rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
        self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)
        reference_et = self.actual_et.generate_blank_waterparcel()
        reference_et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
        self.publish(('UrbanHydro', 'reference_et_imperviousland'), reference_et, self._bulletinboard)
    
    def update_outputs(self):
        """更新输出"""
        self.actual_et = self.imperviousland.actual_et.copy()
        self.sewage_discharge = self.sewersystem.outflow.copy()
        self.sewage_discharge.mix(self.sewersystem.cso_overflow.copy())
        self.leakage = self.sewersystem.leakage_to_groundwater.copy()
    