import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class RoutingTank(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['inflow'] if attr not in self._attr_types["inputs"]])
        self._attr_types["outputs"].extend([attr for attr in ['outflow'] if attr not in self._attr_types["outputs"]])
        self._attr_types["states"].extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types["parameters"].extend([attr for attr in ['residence_time', 'capacity', 'water_quality_indicators_info'] if attr not in self._attr_types["parameters"]])
        # NEW INPUTS ATTRIBUTES
        # 初始化inflow子状态
        self._create_state_instance("inflow",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("inflow", {}))
             })
        )  # - - 实际入流

        # NEW OUTPUTS ATTRIBUTES
        # 初始化outflow子状态
        self._create_state_instance("outflow",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("outflow", {}))
             })
        )  # - - 实际出流

        # NEW STATES ATTRIBUTES
        # 初始化storage子状态
        self._create_state_instance("storage",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("storage", {}))
             })
        )  # - - 存储

        # NEW PARAMETERS ATTRIBUTES
        self.residence_time = kwargs.get("residence_time", 1)  # day - 滞留时间
        self.capacity = kwargs.get("capacity", 1000000000.0)  # m3 - 容积
        self.water_quality_indicators_info = kwargs.get("water_quality_indicators_info", {})  # - - 水质综合信息

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_waterparcel'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['mass_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # 执行初始化行为
        self.validate_waterparcel()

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
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def mass_balance(self):
        """
        水箱质量平衡计算
        完整处理水量、质量、浓度的同步更新，确保物质守恒
        """
        self.storage.mix(self.inflow)
        
        outflow_volume = self.storage.volume / self.residence_time
        self.outflow = self.storage.remove_proportion(outflow_volume)
    