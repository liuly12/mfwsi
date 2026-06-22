import core.utilities as utilities
import core.constants as constants
from lib.nodes.soil import Soil as Soil
from lib.nodes.vegetation import Vegetation as Vegetation
from lib.states.landunits.landunit import LandUnit as LandUnit
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from lib.nodes.opensurfacetank import OpenSurfaceTank as OpenSurfaceTank

class PerviousLand(LandUnit):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['state:vegetation', 'state:canopy_storage', 'calculate_potential_et', 'calculate_attempted_infiltration', 'state:soil', 'partition_effective_precipitation']

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['irrigation'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['irrigation_demand'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['soil', 'vegetation', 'canopy_storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['irrigation_efficiency', 'maximum_allowable_depletion_fraction', 'canopy_interception_depth', 'infiltration_capacity', 'surface_runoff_coefficient', 'percolation_coefficient'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        _cfg_irrigation = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_irrigation = kwargs.get("irrigation", {})
        if isinstance(_ovr_irrigation, dict):
            _cfg_irrigation["init_config"] = utilities.recursive_override_dicts(
                _cfg_irrigation["init_config"],
                _ovr_irrigation
            )
        self._pending_state_configs["irrigation"] = _cfg_irrigation
        self._defined_states["static"].append("irrigation")
        setattr(self, "irrigation", None)

        # NEW OUTPUTS ATTRIBUTES
        self.irrigation_demand = kwargs.get("irrigation_demand", 0)

        # NEW STATES ATTRIBUTES
        _cfg_soil = {'_class': 'Soil', 'init_config': {'area': utilities.DeferredExpr('{self.area}', depends=['self.area']), 'depth': utilities.DeferredExpr('{vegetation.rooting_depth}', depends=['vegetation.rooting_depth'])}, 'acquire_keys': {('PerviousLand', 'attempted_infiltration'): 'attempted_infiltration', ('PerviousLand', 'potential_et'): 'potential_et'}}
        _ovr_soil = kwargs.get("soil", {})
        if isinstance(_ovr_soil, dict):
            _cfg_soil["init_config"] = utilities.recursive_override_dicts(
                _cfg_soil["init_config"],
                _ovr_soil
            )
        self._pending_state_configs["soil"] = _cfg_soil
        self._defined_states["static"].append("soil")
        setattr(self, "soil", None)

        _cfg_vegetation = {'_class': 'Vegetation', 'init_config': {}}
        _ovr_vegetation = kwargs.get("vegetation", {})
        if isinstance(_ovr_vegetation, dict):
            _cfg_vegetation["init_config"] = utilities.recursive_override_dicts(
                _cfg_vegetation["init_config"],
                _ovr_vegetation
            )
        self._pending_state_configs["vegetation"] = _cfg_vegetation
        self._defined_states["static"].append("vegetation")
        setattr(self, "vegetation", None)

        _cfg_canopy_storage = {'_class': 'OpenSurfaceTank', 'init_config': {'area': utilities.DeferredExpr('{self.area}', depends=['self.area']), 'depth': utilities.DeferredExpr('{self.canopy_interception_depth}', depends=['self.canopy_interception_depth'])}, 'acquire_keys': {('PerviousLand', 'rainfall'): 'inflow', ('PerviousLand', 'reference_et'): 'potential_et'}}
        _ovr_canopy_storage = kwargs.get("canopy_storage", {})
        if isinstance(_ovr_canopy_storage, dict):
            _cfg_canopy_storage["init_config"] = utilities.recursive_override_dicts(
                _cfg_canopy_storage["init_config"],
                _ovr_canopy_storage
            )
        self._pending_state_configs["canopy_storage"] = _cfg_canopy_storage
        self._defined_states["static"].append("canopy_storage")
        setattr(self, "canopy_storage", None)

        # NEW PARAMETERS ATTRIBUTES
        self.irrigation_efficiency = kwargs.get("irrigation_efficiency", 1)

        self.maximum_allowable_depletion_fraction = kwargs.get("maximum_allowable_depletion_fraction", 0)

        self.canopy_interception_depth = kwargs.get("canopy_interception_depth", 0.001)

        self.infiltration_capacity = kwargs.get("infiltration_capacity", 40)

        self.surface_runoff_coefficient = kwargs.get("surface_runoff_coefficient", 0.25)

        self.percolation_coefficient = kwargs.get("percolation_coefficient", 0.1)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['calculate_potential_et', 'calculate_attempted_infiltration', 'partition_effective_precipitation'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def calculate_potential_et(self):
        """计算潜在蒸发量及灌溉需求，考虑植被生长状态"""
        # total_available_water & readily_available_water & crop_water_stress_coefficient
        total_available_water = self.soil.field_capacity - self.soil.wilting_point # [m3] 植物总共可以获取的水总量
        readily_available_water = total_available_water * self.vegetation.et_depletion_factor # [m3] 植物马上可以获取的水总量
        root_zone_depletion = max(0, self.soil.field_capacity - self.soil.storage.volume) # [m3] 如果土壤水高于田间持水量则无depletion
        if root_zone_depletion < readily_available_water:
            crop_water_stress_coefficient = 1 # [0-1] 无胁迫，完全蒸发，potential_et不变
        else:
            crop_water_stress_coefficient = max(0, (total_available_water - root_zone_depletion) / ((1 - self.vegetation.et_depletion_factor) * total_available_water)) # # [0-1] 有胁迫，不完全蒸发，potential_et减少
        
        potential_et = self.reference_et.copy()
        potential_et.volume *= self.vegetation.crop_factor * crop_water_stress_coefficient # [m3]
        self.publish(('PerviousLand', 'potential_et'), potential_et, self._bulletinboard)
        
        # potential_evapotransipiration & irrigation demand
        net_irrigation_demand = 0.0
        if self.maximum_allowable_depletion_fraction is not None:
            if self.vegetation.current_stage == 'fallow':
                pass  # 休耕期不灌溉，保持 0
            else:
                maximum_allowable_depletion = total_available_water * self.maximum_allowable_depletion_fraction
                if root_zone_depletion > maximum_allowable_depletion:
                    net_irrigation_demand = root_zone_depletion - maximum_allowable_depletion
        self.irrigation_demand = net_irrigation_demand / self.irrigation_efficiency
    
    def calculate_attempted_infiltration(self):
        """计算计划入渗"""
        attempted_infiltration = self.canopy_storage.outflow
        attempted_infiltration.mix(self.irrigation)
        self.publish(('PerviousLand', 'attempted_infiltration'), attempted_infiltration, self._bulletinboard)
    
    def partition_effective_precipitation(self):
        
        # 综合植物蒸发与冠层截留蒸发
        self.actual_et = self.soil.actual_et
        self.actual_et.mix(self.canopy_storage.actual_et)
        # 分配有效降水至径流产流[计算变量均为WaterParcel]
        effective_precipitation = self.soil.effective_precipitation
        self.surface_runoff = effective_precipitation.remove_proportion(effective_precipitation.volume * self.surface_runoff_coefficient)
        self.surface_runoff.mix(self.soil.infiltration_excess) # 超渗产流 + 蓄满产流
        self.percolation = effective_precipitation.remove_proportion(effective_precipitation.volume * self.percolation_coefficient)
        self.subsurface_runoff = effective_precipitation
    