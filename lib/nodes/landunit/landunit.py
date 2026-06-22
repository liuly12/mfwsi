import core.utilities as utilities
import core.constants as constants
from core.state import ContainerState as ContainerState

class LandUnit(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['rainfall', 'reference_et', 'temperature'] if attr not in self._attr_types["inputs"]])
        self._attr_types["outputs"].extend([attr for attr in ['actual_et', 'surface_runoff', 'subsurface_runoff', 'percolation'] if attr not in self._attr_types["outputs"]])
        self._attr_types["parameters"].extend([attr for attr in ['area'] if attr not in self._attr_types["parameters"]])
        # NEW INPUTS ATTRIBUTES
        # 初始化rainfall子状态
        self._create_state_instance("rainfall",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("rainfall", {}))
             })
        )  # - - 降雨
        # 初始化reference_et子状态
        self._create_state_instance("reference_et",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("reference_et", {}))
             })
        )  # - - 参考蒸发
        self.temperature = kwargs.get("temperature", 20)  # oC - 土壤温度

        # NEW OUTPUTS ATTRIBUTES
        # 初始化actual_et子状态
        self._create_state_instance("actual_et",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("actual_et", {}))
             })
        )  # - - 实际蒸发
        # 初始化surface_runoff子状态
        self._create_state_instance("surface_runoff",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("surface_runoff", {}))
             })
        )  # - - 有效降水转化
        # 初始化subsurface_runoff子状态
        self._create_state_instance("subsurface_runoff",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("subsurface_runoff", {}))
             })
        )  # - - 直接地表径流
        # 初始化percolation子状态
        self._create_state_instance("percolation",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("percolation", {}))
             })
        )  # - - 直接地表径流

        # NEW PARAMETERS ATTRIBUTES
        self.area = kwargs.get("area", 1)  # m2 - 面积

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表