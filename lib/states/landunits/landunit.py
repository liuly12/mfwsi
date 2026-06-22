import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class LandUnit(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['rainfall', 'reference_et', 'temperature'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['actual_et', 'surface_runoff', 'subsurface_runoff', 'percolation'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['area'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        _cfg_rainfall = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_rainfall = kwargs.get("rainfall", {})
        if isinstance(_ovr_rainfall, dict):
            _cfg_rainfall["init_config"] = utilities.recursive_override_dicts(
                _cfg_rainfall["init_config"],
                _ovr_rainfall
            )
        self._pending_state_configs["rainfall"] = _cfg_rainfall
        self._defined_states["static"].append("rainfall")
        setattr(self, "rainfall", None)

        _cfg_reference_et = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_reference_et = kwargs.get("reference_et", {})
        if isinstance(_ovr_reference_et, dict):
            _cfg_reference_et["init_config"] = utilities.recursive_override_dicts(
                _cfg_reference_et["init_config"],
                _ovr_reference_et
            )
        self._pending_state_configs["reference_et"] = _cfg_reference_et
        self._defined_states["static"].append("reference_et")
        setattr(self, "reference_et", None)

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

        # NEW PARAMETERS ATTRIBUTES
        self.area = kwargs.get("area", 1)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()
