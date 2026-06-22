import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class Soil(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['water_balance', 'state:storage']

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['attempted_infiltration', 'potential_et'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['actual_et', 'effective_precipitation', 'infiltration_excess'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage', 'actual_infiltration'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['depth', 'area', 'total_porosity', 'field_capacity', 'wilting_point', 'infiltration_capacity'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        _cfg_attempted_infiltration = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_attempted_infiltration = kwargs.get("attempted_infiltration", {})
        if isinstance(_ovr_attempted_infiltration, dict):
            _cfg_attempted_infiltration["init_config"] = utilities.recursive_override_dicts(
                _cfg_attempted_infiltration["init_config"],
                _ovr_attempted_infiltration
            )
        self._pending_state_configs["attempted_infiltration"] = _cfg_attempted_infiltration
        self._defined_states["static"].append("attempted_infiltration")
        setattr(self, "attempted_infiltration", None)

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

        _cfg_effective_precipitation = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_effective_precipitation = kwargs.get("effective_precipitation", {})
        if isinstance(_ovr_effective_precipitation, dict):
            _cfg_effective_precipitation["init_config"] = utilities.recursive_override_dicts(
                _cfg_effective_precipitation["init_config"],
                _ovr_effective_precipitation
            )
        self._pending_state_configs["effective_precipitation"] = _cfg_effective_precipitation
        self._defined_states["static"].append("effective_precipitation")
        setattr(self, "effective_precipitation", None)

        _cfg_infiltration_excess = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_infiltration_excess = kwargs.get("infiltration_excess", {})
        if isinstance(_ovr_infiltration_excess, dict):
            _cfg_infiltration_excess["init_config"] = utilities.recursive_override_dicts(
                _cfg_infiltration_excess["init_config"],
                _ovr_infiltration_excess
            )
        self._pending_state_configs["infiltration_excess"] = _cfg_infiltration_excess
        self._defined_states["static"].append("infiltration_excess")
        setattr(self, "infiltration_excess", None)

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

        _cfg_actual_infiltration = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_actual_infiltration = kwargs.get("actual_infiltration", {})
        if isinstance(_ovr_actual_infiltration, dict):
            _cfg_actual_infiltration["init_config"] = utilities.recursive_override_dicts(
                _cfg_actual_infiltration["init_config"],
                _ovr_actual_infiltration
            )
        self._pending_state_configs["actual_infiltration"] = _cfg_actual_infiltration
        self._defined_states["static"].append("actual_infiltration")
        setattr(self, "actual_infiltration", None)

        # NEW PARAMETERS ATTRIBUTES
        self.depth = kwargs.get("depth", 1)

        self.area = kwargs.get("area", 10)

        self.total_porosity = kwargs.get("total_porosity", 0.45)

        self.field_capacity = kwargs.get("field_capacity", 0.3)

        self.wilting_point = kwargs.get("wilting_point", 0.15)

        self.infiltration_capacity = kwargs.get("infiltration_capacity", 40)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_waterparcel', 'transform_into_volume'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['water_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self.validate_waterparcel()
        self.transform_into_volume()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_waterparcel(self):
        """重新初始化所有waterparcel里面的waterqualityindicators""" 
        pass
    
    def transform_into_volume(self):
        """无量纲/mm参数转换为体积m3"""
        soil_volume = self.depth * self.area
        self.total_porosity *= soil_volume
        self.field_capacity *= soil_volume
        self.wilting_point *= soil_volume
        
        self.infiltration_capacity *= constants.MM_TO_M * self.area
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def water_balance(self):
        """水量平衡"""
        # 计算入渗量
        infiltration_capacity = min(self.infiltration_capacity, self.total_porosity - self.storage.volume) # [m3] 动态更新入渗能力
        self.actual_infiltration = self.attempted_infiltration.copy() # [WaterParcel] 默认均可入渗
        self.infiltration_excess = self.storage.generate_blank_waterparcel() # 空[WaterParcel] # 需要设计一个空的
        if self.attempted_infiltration.volume > infiltration_capacity:
            self.infiltration_excess = self.actual_infiltration.remove_proportion(self.attempted_infiltration.volume - infiltration_capacity)
        
        # 计算潜在土壤含水量
        potential_storage = self.storage.copy()
        potential_storage.mix(self.actual_infiltration)
        potential_storage.remove(self.potential_et)
        
        # 分类讨论[计算变量均为WaterParcel]
        if potential_storage.volume > self.field_capacity: # [m3]
            self.actual_et = self.potential_et
            self.effective_precipitation = potential_storage.remove_proportion(potential_storage.volume - self.field_capacity)
            self.storage = potential_storage
        else:
            self.effective_precipitation = self.storage.generate_blank_waterparcel() # 空[WaterParcel]
            if potential_storage.volume < self.wilting_point: # [m3]
                self.actual_et = self.potential_et.copy()
                self.actual_et.remove_proportion(self.wilting_point - potential_storage.volume) # 移除凋萎系数下不能被蒸发的部分
                self.storage.mix(self.actual_infiltration)
                self.storage.remove(self.actual_et)
            else:
                self.actual_et = self.potential_et
                self.storage = potential_storage
    