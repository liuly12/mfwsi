import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState
from lib.nodes.soilwater import SoilWater as SoilWater
from lib.nodes.routingtank import RoutingTank as RoutingTank

class PerviousLand(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['rainfall', 'reference_et', 'temperature', 'irrigation'] if attr not in self._attr_types["inputs"]])
        self._attr_types["outputs"].extend([attr for attr in ['actual_et', 'surface_runoff', 'subsurface_runoff', 'percolation'] if attr not in self._attr_types["outputs"]])
        self._attr_types["states"].extend([attr for attr in ['soil_water', 'surface_runoff_routing_tank', 'subsurface_runoff_routing_tank', 'percolation_routing_tank', 'attempted_infiltration'] if attr not in self._attr_types["states"]])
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
        # 初始化irrigation子状态
        self._create_state_instance("irrigation",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("irrigation", {}))
             })
        )  # - - 灌溉入流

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

        # NEW STATES ATTRIBUTES
        # 初始化soil_water子状态
        self._create_state_instance("soil_water",
             utilities.recursive_override_dicts(
            {'_class': 'SoilWater', 'acquire_keys': {('PerviousLand', 'attempted_infiltration'): 'attempted_infiltration', ('PerviousLand', 'reference_et'): 'potential_et'}},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("soil_water", {}))
             })
        )  # - - 土壤水
        # 初始化surface_runoff_routing_tank子状态
        self._create_state_instance("surface_runoff_routing_tank",
             utilities.recursive_override_dicts(
            {'_class': 'RoutingTank', 'acquire_keys': {('soil_water', 'surface_runoff'): 'inflow'}},
             {"init_config": utilities.recursive_override_dicts(
            {'residence_time': 2},
            kwargs.get("surface_runoff_routing_tank", {}))
             })
        )  # - - 地表径流汇流
        # 初始化subsurface_runoff_routing_tank子状态
        self._create_state_instance("subsurface_runoff_routing_tank",
             utilities.recursive_override_dicts(
            {'_class': 'RoutingTank', 'acquire_keys': {('soil_water', 'subsurface_runoff'): 'inflow'}},
             {"init_config": utilities.recursive_override_dicts(
            {'residence_time': 10},
            kwargs.get("subsurface_runoff_routing_tank", {}))
             })
        )  # - - 壤中径流汇流
        # 初始化percolation_routing_tank子状态
        self._create_state_instance("percolation_routing_tank",
             utilities.recursive_override_dicts(
            {'_class': 'RoutingTank', 'acquire_keys': {('soil_water', 'percolation'): 'inflow'}},
             {"init_config": utilities.recursive_override_dicts(
            {'residence_time': 25},
            kwargs.get("percolation_routing_tank", {}))
             })
        )  # - - 垂向地下补给汇流
        # 初始化attempted_infiltration子状态
        self._create_state_instance("attempted_infiltration",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("attempted_infiltration", {}))
             })
        )  # - - 计划入渗

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_settings'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['calculate_attempted_infiltration', 'update_outputs'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # 执行初始化行为
        self.validate_settings()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_settings(self):
        """"""
        # 检查设置
        
        
        self._register_acquire_keys(state_name = 'PerviousLand', acquire_keys = {('surface_runoff_routing_tank', 'outflow'): 'surface_runoff',
                                                                                 ('subsurface_runoff_routing_tank', 'outflow'): 'subsurface_runoff',
                                                                                 ('percolation_routing_tank', 'outflow'): 'percolation',                
                                                                                 })
    
        self._behaviour_running_order = ['calculate_attempted_infiltration', 
                                         'state:soil_water', 
                                         'state:surface_runoff_routing_tank', 
                                         'state:subsurface_runoff_routing_tank', 
                                         'state:percolation_routing_tank',
                                         'update_outputs' # 不运行behaviours不更新，感觉逻辑有点问题，需要重新设计
                                         ]
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def calculate_attempted_infiltration(self):
        """计算计划入渗"""
        # [WaterParcel]
        self.attempted_infiltration = self.rainfall.copy()
        self.attempted_infiltration.mix(self.irrigation)
    
    def update_outputs(self):
        """水文全过程"""
        pass
    