import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState
import lib.states.landunits as LandUnits
from lib.nodes.routingtank import RoutingTank as RoutingTank

class RuralHydro(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['rainfall', 'reference_et', 'temperature'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['actual_et', 'surface_runoff', 'subsurface_runoff', 'percolation'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['surface_runoff_routing_tank', 'subsurface_runoff_routing_tank', 'percolation_routing_tank', 'landunits'] if attr not in self._attr_types["states"]])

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

        _cfg_surface_runoff = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_surface_runoff = kwargs.get("surface_runoff", {})
        if isinstance(_ovr_surface_runoff, dict):
            _cfg_surface_runoff["init_config"] = utilities.recursive_override_dicts(
                _cfg_surface_runoff["init_config"],
                _ovr_surface_runoff
            )
        self._pending_state_configs["surface_runoff"] = _cfg_surface_runoff
        self._defined_states["static"].append("surface_runoff")
        setattr(self, "surface_runoff", None)

        _cfg_subsurface_runoff = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_subsurface_runoff = kwargs.get("subsurface_runoff", {})
        if isinstance(_ovr_subsurface_runoff, dict):
            _cfg_subsurface_runoff["init_config"] = utilities.recursive_override_dicts(
                _cfg_subsurface_runoff["init_config"],
                _ovr_subsurface_runoff
            )
        self._pending_state_configs["subsurface_runoff"] = _cfg_subsurface_runoff
        self._defined_states["static"].append("subsurface_runoff")
        setattr(self, "subsurface_runoff", None)

        _cfg_percolation = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_percolation = kwargs.get("percolation", {})
        if isinstance(_ovr_percolation, dict):
            _cfg_percolation["init_config"] = utilities.recursive_override_dicts(
                _cfg_percolation["init_config"],
                _ovr_percolation
            )
        self._pending_state_configs["percolation"] = _cfg_percolation
        self._defined_states["static"].append("percolation")
        setattr(self, "percolation", None)

        # NEW STATES ATTRIBUTES
        _cfg_surface_runoff_routing_tank = {'_class': 'RoutingTank', 'init_config': {}, 'acquire_keys': {('RuralHydro', 'total_perviousland_surface_runoff_generation'): 'inflow'}}
        _ovr_surface_runoff_routing_tank = kwargs.get("surface_runoff_routing_tank", {})
        if isinstance(_ovr_surface_runoff_routing_tank, dict):
            _cfg_surface_runoff_routing_tank["init_config"] = utilities.recursive_override_dicts(
                _cfg_surface_runoff_routing_tank["init_config"],
                _ovr_surface_runoff_routing_tank
            )
        self._pending_state_configs["surface_runoff_routing_tank"] = _cfg_surface_runoff_routing_tank
        self._defined_states["static"].append("surface_runoff_routing_tank")
        setattr(self, "surface_runoff_routing_tank", None)

        _cfg_subsurface_runoff_routing_tank = {'_class': 'RoutingTank', 'init_config': {}, 'acquire_keys': {('RuralHydro', 'total_perviousland_subsurface_runoff_generation'): 'inflow'}}
        _ovr_subsurface_runoff_routing_tank = kwargs.get("subsurface_runoff_routing_tank", {})
        if isinstance(_ovr_subsurface_runoff_routing_tank, dict):
            _cfg_subsurface_runoff_routing_tank["init_config"] = utilities.recursive_override_dicts(
                _cfg_subsurface_runoff_routing_tank["init_config"],
                _ovr_subsurface_runoff_routing_tank
            )
        self._pending_state_configs["subsurface_runoff_routing_tank"] = _cfg_subsurface_runoff_routing_tank
        self._defined_states["static"].append("subsurface_runoff_routing_tank")
        setattr(self, "subsurface_runoff_routing_tank", None)

        _cfg_percolation_routing_tank = {'_class': 'RoutingTank', 'init_config': {}, 'acquire_keys': {('RuralHydro', 'total_perviousland_percolation_generation'): 'inflow'}}
        _ovr_percolation_routing_tank = kwargs.get("percolation_routing_tank", {})
        if isinstance(_ovr_percolation_routing_tank, dict):
            _cfg_percolation_routing_tank["init_config"] = utilities.recursive_override_dicts(
                _cfg_percolation_routing_tank["init_config"],
                _ovr_percolation_routing_tank
            )
        self._pending_state_configs["percolation_routing_tank"] = _cfg_percolation_routing_tank
        self._defined_states["static"].append("percolation_routing_tank")
        setattr(self, "percolation_routing_tank", None)

        # DYNAMIC STATE COLLECTION: landunits
        self._dynamic_configs['landunits'] = {
            "family": 'LandUnits.perviousland',
            "init_config_per_item": {},
            "items": kwargs.get('landunits', [])
        }
        setattr(self, 'landunits', [])

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_settings'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['prepare_climate', 'aggregate_for_routing', 'update_outputs'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self.validate_settings()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_settings(self):
        """根据配置初始化土地单元实例"""
        # 注册acquire_keys
        for landunit in self.landunits:
            acquire_keys = {('RuralHydro', 'rainfall_'+landunit._name): 'rainfall',
                            ('RuralHydro', 'reference_et_'+landunit._name): 'reference_et',
                            }
            self._register_acquire_keys(landunit._name, acquire_keys)
        # 注册behaviour_running_order
        self._behaviour_running_order = ['prepare_climate'] + ['state:'+landunit._name for landunit in self.landunits] + ['aggregate_for_routing', 'state:surface_runoff_routing_tank', 'state:subsurface_runoff_routing_tank', 'state:percolation_routing_tank', 'update_outputs']
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def prepare_climate(self):
        """准备气候数据"""
        # [WaterParcel]
        for landunit in self.landunits:
            rainfall = self.percolation.generate_blank_waterparcel()
            rainfall.volume = landunit.area * self.rainfall * constants.MM_TO_M
            self.publish(('RuralHydro', 'rainfall_'+landunit._name), rainfall, self._bulletinboard)
            reference_et = self.percolation.generate_blank_waterparcel()
            reference_et.volume = landunit.area * self.reference_et * constants.MM_TO_M
            self.publish(('RuralHydro', 'reference_et_'+landunit._name), reference_et, self._bulletinboard)
    
    def aggregate_for_routing(self):
        """流域尺度上集合过程"""
        total_perviousland_surface_runoff_generation = self.actual_et.generate_blank_waterparcel()
        total_perviousland_subsurface_runoff_generation = self.actual_et.generate_blank_waterparcel()
        total_perviousland_percolation_generation = self.actual_et.generate_blank_waterparcel()
        for landunit in self.landunits:
            total_perviousland_surface_runoff_generation.mix(self._bulletinboard[(landunit._name, 'surface_runoff')])
            total_perviousland_subsurface_runoff_generation.mix(self._bulletinboard[(landunit._name, 'subsurface_runoff')])
            total_perviousland_percolation_generation.mix(self._bulletinboard[(landunit._name, 'percolation')])
        self.publish(('RuralHydro', 'total_perviousland_surface_runoff_generation'), total_perviousland_surface_runoff_generation, self._bulletinboard)
        self.publish(('RuralHydro', 'total_perviousland_subsurface_runoff_generation'), total_perviousland_subsurface_runoff_generation, self._bulletinboard)
        self.publish(('RuralHydro', 'total_perviousland_percolation_generation'), total_perviousland_percolation_generation, self._bulletinboard)
    
    def update_outputs(self):
        """更新输出"""
        self.actual_et.empty()
        for landunit in self.landunits:
            self.actual_et.mix(self._bulletinboard[(landunit._name, 'actual_et')])
        self.surface_runoff = self.surface_runoff_routing_tank.outflow.copy()
        self.subsurface_runoff = self.subsurface_runoff_routing_tank.outflow.copy()
        self.percolation = self.percolation_routing_tank.outflow.copy()
    