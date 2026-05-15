import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class RiverMuskingum(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["inputs"].extend([attr for attr in ['inflow', 'pet'] if attr not in self._attr_types["inputs"]])
        self._attr_types["outputs"].extend([attr for attr in ['outflow', 'evap_loss', 'seepage_loss'] if attr not in self._attr_types["outputs"]])
        self._attr_types["states"].extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types["parameters"].extend([attr for attr in ['length', 'bottom_width', 'side_slope', 'channel_depth', 'mannning_n', 'slope', 'depth', 'top_width', 'area', 'wetted_perimeter', 'hydraulic_radius', 'channel_velocity', 'K', 'x', 'prev_inflow_vol', 'prev_outflow_vol', 'bed_conductivity'] if attr not in self._attr_types["parameters"]])
        # NEW INPUTS ATTRIBUTES
        # 初始化inflow子状态
        self._create_state_instance("inflow",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("inflow", {}))
             })
        )  # - - 上游入流
        self.pet = kwargs.get("pet", 0.0)  # m/s - 潜在蒸散发速率（由外部气象模块提供）

        # NEW OUTPUTS ATTRIBUTES
        # 初始化outflow子状态
        self._create_state_instance("outflow",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("outflow", {}))
             })
        )  # - - 下游出流
        # 初始化evap_loss子状态
        self._create_state_instance("evap_loss",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("evap_loss", {}))
             })
        )  # - - 本时段蒸发损失
        # 初始化seepage_loss子状态
        self._create_state_instance("seepage_loss",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("seepage_loss", {}))
             })
        )  # - - 本时段渗漏损失

        # NEW STATES ATTRIBUTES
        # 初始化storage子状态
        self._create_state_instance("storage",
             utilities.recursive_override_dicts(
            {'_class': 'WaterParcel'},
             {"init_config": utilities.recursive_override_dicts(
            {},
            kwargs.get("storage", {}))
             })
        )  # - - 河段蓄水量

        # NEW PARAMETERS ATTRIBUTES
        self.length = kwargs.get("length", 1000.0)  # m - 河段长度
        self.bottom_width = kwargs.get("bottom_width", 5.0)  # m - 河底宽度
        self.side_slope = kwargs.get("side_slope", 1.0)  # - - 边坡系数（水平/垂直，0为矩形）
        self.channel_depth = kwargs.get("channel_depth", 3.0)  # m - 河道深度（用于限制水深）
        self.mannning_n = kwargs.get("mannning_n", 0.03)  # - - 曼宁糙率系数
        self.slope = kwargs.get("slope", 0.001)  # - - 河底比降
        self.depth = kwargs.get("depth", 0)  # m - 深度
        self.top_width = kwargs.get("top_width", 0)  # m - 河顶宽度
        self.area = kwargs.get("area", 0)  # - - 断面面积
        self.wetted_perimeter = kwargs.get("wetted_perimeter", 0)  # m - 湿周长度
        self.hydraulic_radius = kwargs.get("hydraulic_radius", 0)  # - - 水力半径
        self.channel_velocity = kwargs.get("channel_velocity", 0.0)  # m/s - 河道断面平均流速
        self.K = kwargs.get("K", None)  # s - 蓄水常数（None时由曼宁公式自动估算）
        self.x = kwargs.get("x", 0.2)  # - - 流量比重因子（0~0.5）
        self.prev_inflow_vol = kwargs.get("prev_inflow_vol", 0.0)  # m³ - 上一时段入流体积
        self.prev_outflow_vol = kwargs.get("prev_outflow_vol", 0.0)  # m³ - 上一时段出流体积
        self.bed_conductivity = kwargs.get("bed_conductivity", 0.0)  # m/s - 河床水力传导度（0表示无渗漏）

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_waterparcel'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['river_muskingum_routing'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['_muskingum_coefficients', '_estimate_K', '_calc_geometry'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # 执行初始化行为
        self.validate_waterparcel()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def validate_waterparcel(self):
        """校验 storage/inflow/outflow 的水质指标一致性"""
        if not (self.storage.water_quality_indicators_info ==
                self.inflow.water_quality_indicators_info ==
                self.outflow.water_quality_indicators_info):
            raise ValueError("storage/inflow/outflow 的 water_quality_indicators_info 设置不一致，请检查 config")
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def river_muskingum_routing(self):
        """
        基于马斯京根法的河道洪水演算，包含蒸发和渗漏损失，严格保证质量守恒。
        """
        # ---- 1. 混合入流 ----
        self.storage.mix(self.inflow)
    
        # ---- 2. 物质衰减/反应 ----
        self.storage.run_behaviours()
    
        # ---- 3. 计算河道蒸发损失 ----
        self._calc_geometry()
        surface_area = self.top_width * self.length
        evap_volume = self.pet * surface_area * self.delta_t
        evap_volume = min(evap_volume, self.storage.volume * 0.5)  # 限制蒸发不超过蓄水的一半
        
        self.evap_loss = self.storage.copy()
        self.evap_loss.empty() # 空[WaterParcel]
        if evap_volume > 0:
            self.evap_loss.volume = evap_volume
        self.storage.remove(self.evap_loss)  # 蒸发只带走纯水
    
        # ---- 4. 计算河道渗漏损失 ----
        self.seepage_loss = self.storage.copy()
        self.seepage_loss.empty() # 空[WaterParcel]
        if self.bed_conductivity > 0:
            self._calc_geometry()
            bed_area = self.wetted_perimeter * self.length
            seepage_volume = self.bed_conductivity * bed_area * self.delta_t # 需要增加对于gw head的判断
            seepage_volume = min(seepage_volume, self.storage.volume * 0.5) # 限制渗水不超过蓄水的一半
            if seepage_volume > 0:
                self.seepage_loss = self.storage.remove_proportion(seepage_volume)
    
        # ---- 5. 确定马斯京根参数 ----
        self._estimate_K()
        x_val = max(0.0, min(0.5, self.x))  # 钳制在 [0, 0.5]
    
        # ---- 6. 子时段演算（保证数值稳定） ----
        if self.K <= 0 or self.K < self.delta_t * 0.1:
            # K 太小，退化为简单出流（全部蓄水作为出流）
            outflow_volume = self.storage.volume
            self.outflow = self.storage.remove_proportion(outflow_volume)
            self.prev_inflow_vol = self.inflow.volume
            self.prev_outflow_vol = outflow_volume
        else:
            # 计算子时段数
            n_sub = max(1, int(self.delta_t / self.K) + 1)
            sub_dt = self.delta_t / n_sub
            sub_inflow_vol = self.inflow.volume / n_sub
    
            C0, C1, C2 = self._muskingum_coefficients(self.K, x_val, sub_dt)
    
            I1 = self.prev_inflow_vol
            Q1 = self.prev_outflow_vol
            total_outflow = 0.0
    
            for _ in range(n_sub):
                I2 = sub_inflow_vol
                Q2 = C0 * I2 + C1 * I1 + C2 * Q1
                Q2 = max(0.0, Q2)
                total_outflow += Q2
                I1 = I2
                Q1 = Q2
    
            # 限制出流不超过当前蓄水量
            total_outflow = min(total_outflow, self.storage.volume)
    
            # ---- 7. 从 storage 中移除出流 ----
            self.outflow = self.storage.remove_proportion(total_outflow)
    
            # ---- 8. 更新马斯京根状态变量 ----
            self.prev_inflow_vol = self.inflow.volume
            self.prev_outflow_vol = total_outflow
    
        # ---- 9. 更新诊断输出 ----
        self._calc_geometry()
        if self.depth > 0 and self.K is not None and self.K > 0:
            self.channel_velocity = self.length / self.K if isinstance(self.K, (int, float)) else 0.0
        else:
            self.channel_velocity = 0.0
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def _muskingum_coefficients(self, K, x, dt):
        """
        计算马斯京根系数 C0, C1, C2。
        确保 C0 + C1 + C2 = 1。
        """
        denominator = K - K * x + 0.5 * dt
        C0 = (-K * x + 0.5 * dt) / denominator
        C1 = (K * x + 0.5 * dt) / denominator
        C2 = (K - K * x - 0.5 * dt) / denominator
        return C0, C1, C2
    
    def _estimate_K(self):
        """
        使用曼宁公式估算蓄水常数 K（洪水波传播时间）。
        K = L / V，其中 V 由曼宁公式计算。
        """
        self._calc_geometry()
        if self.hydraulic_radius <= 0:
            self.K = self.delta_t  # 无水时返回步长作为兜底
        else:
            velocity = (1 / self.mannning_n) * (self.hydraulic_radius ** (2/3)) * (self.slope ** 0.5)
            if velocity <= 0:
                self.K = self.delta_t
            else:
                self.K = self.length / velocity
    
    def _calc_geometry(self):
        """
        根据当前蓄水量计算河道水力要素（梯形断面）。
        返回: (depth, area, top_width, wetted_perimeter, hydraulic_radius)
        """
        volume = self.storage.volume
        b = self.bottom_width
        z = self.side_slope
        L = self.length
    
        if volume <= 0:
            return 0.0, 0.0, b, b, 0.0
    
        if z == 0:
            # 矩形断面：V = b * y * L  =>  y = V / (b * L)
            depth = volume / (b * L)
            area = b * depth
            top_width = b
            wetted_perimeter = b + 2 * depth
        else:
            # 梯形断面：V = (b + z*y) * y * L
            # 解二次方程：z*L*y² + b*L*y - V = 0
            a_coef = z * L
            b_coef = b * L
            c_coef = -volume
            discriminant = b_coef**2 - 4 * a_coef * c_coef
            depth = (-b_coef + discriminant**0.5) / (2 * a_coef)
            area = (b + z * depth) * depth
            top_width = b + 2 * z * depth
            wetted_perimeter = b + 2 * depth * (1 + z**2)**0.5
    
        hydraulic_radius = area / wetted_perimeter if wetted_perimeter > 0 else 0.0
        
        self.depth = depth
        self.area = area
        self.top_width = top_width
        self.wetted_perimeter = wetted_perimeter
        self.hydraulic_radius = hydraulic_radius
    