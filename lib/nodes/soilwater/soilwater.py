import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class SoilWater(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['attempted_infiltration', 'potential_et'] if attr not in self._attr_types["inputs"]])
        self._attr_types["outputs"].extend([attr for attr in ['actual_et', 'surface_runoff', 'subsurface_runoff', 'percolation'] if attr not in self._attr_types["outputs"]])
        self._attr_types["states"].extend([attr for attr in ['storage', 'actual_infiltration'] if attr not in self._attr_types["states"]])
        self._attr_types["parameters"].extend([attr for attr in ['depth', 'area', 'total_porosity', 'field_capacity', 'wilting_point', 'infiltration_capacity', 'surface_runoff_coefficient', 'percolation_coefficient', 'water_quality_indicators_info'] if attr not in self._attr_types["parameters"]])
        # NEW INPUTS ATTRIBUTES
        # 初始化attempted_infiltration子状态
        self._create_state_instance("attempted_infiltration",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("attempted_infiltration", {}))
             })
        )  # - - 降雨入流
        # 初始化potential_et子状态
        self._create_state_instance("potential_et",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("potential_et", {}))
             })
        )  # - - 参考蒸发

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
        )  # - - 地表产流
        # 初始化subsurface_runoff子状态
        self._create_state_instance("subsurface_runoff",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("subsurface_runoff", {}))
             })
        )  # - - 壤中产流
        # 初始化percolation子状态
        self._create_state_instance("percolation",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("percolation", {}))
             })
        )  # - - 地下产流

        # NEW STATES ATTRIBUTES
        # 初始化storage子状态
        self._create_state_instance("storage",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("storage", {}))
             })
        )  # - - 土壤水
        # 初始化actual_infiltration子状态
        self._create_state_instance("actual_infiltration",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("actual_infiltration", {}))
             })
        )  # - - 实际入渗

        # NEW PARAMETERS ATTRIBUTES
        self.depth = kwargs.get("depth", 1)  # m - 根系长度
        self.area = kwargs.get("area", 10)  # m2 - 面积
        self.total_porosity = kwargs.get("total_porosity", 0.45)  # 0-1 - 总孔隙率，后续会自动转换为m3
        self.field_capacity = kwargs.get("field_capacity", 0.3)  # 0-1 - 田间持水能力，后续会自动转换为m3
        self.wilting_point = kwargs.get("wilting_point", 0.15)  # 0-1 - 凋萎系数，后续会自动转换为m3
        self.infiltration_capacity = kwargs.get("infiltration_capacity", 40)  # mm - 入渗能力，后续会自动转换为m3s
        self.surface_runoff_coefficient = kwargs.get("surface_runoff_coefficient", 0.25)  # 0-1 - 地表产流系数 = surface / effective_precipitation
        self.percolation_coefficient = kwargs.get("percolation_coefficient", 0.1)  # 0-1 - 地下产流系数 = percolation / (subsurface + percolation)
        self.water_quality_indicators_info = kwargs.get("water_quality_indicators_info", {})  # - - 水质综合信息

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_waterparcel', 'transform_into_volume'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['water_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # 执行初始化行为
        self.validate_waterparcel()
        self.transform_into_volume()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_waterparcel(self):
        """重新初始化所有waterparcel里面的waterqualityindicators""" #!!! 仍然不是很优雅，感觉需要重新设计
        if not self.water_quality_indicators_info:
            return
    
        reference_keys = None
        reference_info = None
        for attr in self._defined_states:
            state_attr = getattr(self, attr)
            if isinstance(state_attr, WaterParcel):
                # 1. 合并全局配置与局部覆盖
                initial_cfg = self._initial_config.get(attr, {})
                merged_info = utilities.recursive_override_config(
                    self.water_quality_indicators_info,
                    initial_cfg.get('water_quality_indicators_info', {})
                )
                state_attr.water_quality_indicators_info = merged_info
                state_attr._initialise_water_quality_indicators()
                # 2. 检查所有 WaterParcel 的指标名称集合是否一致
                current_keys = set(merged_info.keys())
                if reference_keys is None:
                    reference_keys = current_keys
                    reference_info = merged_info
                elif reference_keys != current_keys:
                    raise ValueError(
                        f"WaterParcel 属性 '{attr}' 的水质指标集合 {current_keys} "
                        f"与预期 {reference_keys} 不一致，请检查配置。"
                    )
        # 3. 所有 WaterParcel 指标种类一致，把统一后的配置回写到 self，方便外部读取
        if reference_info is not None:
            self.water_quality_indicators_info = reference_info
        
        # 更新水质过程运行顺序
        self._behaviour_running_order.append('state:storage')
    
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
        direct_surface_runoff = self.storage.generate_blank_waterparcel() # 空[WaterParcel] # 需要设计一个空的
        if self.attempted_infiltration.volume > infiltration_capacity:
            direct_surface_runoff = self.actual_infiltration.remove_proportion(self.attempted_infiltration.volume - infiltration_capacity)
        
        # 计算潜在土壤含水量
        potential_storage = self.storage.copy()
        potential_storage.mix(self.actual_infiltration)
        potential_storage.remove(self.potential_et)
        
        # 分类讨论[计算变量均为WaterParcel]
        if potential_storage.volume > self.field_capacity: # [m3]
            self.actual_et = self.potential_et
            effective_precipitation = potential_storage.remove_proportion(potential_storage.volume - self.field_capacity)
            self.storage = potential_storage
        else:
            effective_precipitation = self.storage.generate_blank_waterparcel() # 空[WaterParcel]
            if potential_storage.volume < self.wilting_point: # [m3]
                self.actual_et = self.potential_et.copy()
                self.actual_et.remove_proportion(self.wilting_point - potential_storage.volume) # 移除凋萎系数下不能被蒸发的部分
                self.storage.mix(self.actual_infiltration)
                self.storage.remove(self.actual_et)
            else:
                self.actual_et = self.potential_et
                self.storage = potential_storage
        
        # 分配有效降水至径流产流[计算变量均为WaterParcel]
        self.surface_runoff = effective_precipitation.remove_proportion(effective_precipitation.volume * self.surface_runoff_coefficient)
        self.surface_runoff.mix(direct_surface_runoff) # 超渗产流 + 蓄满产流
        self.percolation = effective_precipitation.remove_proportion(effective_precipitation.volume * self.percolation_coefficient)
        self.subsurface_runoff = effective_precipitation
    