import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class RiverMuskingum(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['river_muskingum_routing', 'state:storage']

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['inflow', 'attempted_seepage', 'pet'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['outflow', 'evap_loss', 'seepage_loss'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['length', 'bottom_width', 'side_slope', 'channel_depth', 'mannning_n', 'slope', 'datum', 'depth', 'top_width', 'area', 'wetted_perimeter', 'hydraulic_radius', 'channel_velocity', 'K', 'x', 'prev_inflow_vol', 'prev_outflow_vol', 'bed_conductivity'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        _cfg_inflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_inflow = kwargs.get("inflow", {})
        if isinstance(_ovr_inflow, dict):
            _cfg_inflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_inflow["init_config"],
                _ovr_inflow
            )
        self._pending_state_configs["inflow"] = _cfg_inflow
        self._defined_states["static"].append("inflow")
        setattr(self, "inflow", None)

        # - - 上游入流
        _cfg_attempted_seepage = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_attempted_seepage = kwargs.get("attempted_seepage", {})
        if isinstance(_ovr_attempted_seepage, dict):
            _cfg_attempted_seepage["init_config"] = utilities.recursive_override_dicts(
                _cfg_attempted_seepage["init_config"],
                _ovr_attempted_seepage
            )
        self._pending_state_configs["attempted_seepage"] = _cfg_attempted_seepage
        self._defined_states["static"].append("attempted_seepage")
        setattr(self, "attempted_seepage", None)

        # - - 由其他模块地下水计算的渗漏
        self.pet = kwargs.get("pet", 0.0)

        # m/s - 潜在蒸散发速率（由外部气象模块提供）
        # NEW OUTPUTS ATTRIBUTES
        _cfg_outflow = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_outflow = kwargs.get("outflow", {})
        if isinstance(_ovr_outflow, dict):
            _cfg_outflow["init_config"] = utilities.recursive_override_dicts(
                _cfg_outflow["init_config"],
                _ovr_outflow
            )
        self._pending_state_configs["outflow"] = _cfg_outflow
        self._defined_states["static"].append("outflow")
        setattr(self, "outflow", None)

        # - - 下游出流
        _cfg_evap_loss = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_evap_loss = kwargs.get("evap_loss", {})
        if isinstance(_ovr_evap_loss, dict):
            _cfg_evap_loss["init_config"] = utilities.recursive_override_dicts(
                _cfg_evap_loss["init_config"],
                _ovr_evap_loss
            )
        self._pending_state_configs["evap_loss"] = _cfg_evap_loss
        self._defined_states["static"].append("evap_loss")
        setattr(self, "evap_loss", None)

        # - - 本时段蒸发损失
        _cfg_seepage_loss = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_seepage_loss = kwargs.get("seepage_loss", {})
        if isinstance(_ovr_seepage_loss, dict):
            _cfg_seepage_loss["init_config"] = utilities.recursive_override_dicts(
                _cfg_seepage_loss["init_config"],
                _ovr_seepage_loss
            )
        self._pending_state_configs["seepage_loss"] = _cfg_seepage_loss
        self._defined_states["static"].append("seepage_loss")
        setattr(self, "seepage_loss", None)

        # - - 本时段渗漏损失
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

        # - - 河段蓄水量
        # NEW PARAMETERS ATTRIBUTES
        self.length = kwargs.get("length", 1000.0)

        # m - 河段长度
        self.bottom_width = kwargs.get("bottom_width", 5.0)

        # m - 河底宽度
        self.side_slope = kwargs.get("side_slope", 1.0)

        # - - 边坡系数（水平/垂直，0为矩形）
        self.channel_depth = kwargs.get("channel_depth", 3.0)

        # m - 河道深度（用于限制水深）
        self.mannning_n = kwargs.get("mannning_n", 0.03)

        # - - 曼宁糙率系数
        self.slope = kwargs.get("slope", 0.001)

        # - - 河底比降
        self.datum = kwargs.get("datum", 0)

        # m - 底部平均高程
        self.depth = kwargs.get("depth", 0)

        # m - 深度
        self.top_width = kwargs.get("top_width", 0)

        # m - 河顶宽度
        self.area = kwargs.get("area", 0)

        # - - 断面面积
        self.wetted_perimeter = kwargs.get("wetted_perimeter", 0)

        # m - 湿周长度
        self.hydraulic_radius = kwargs.get("hydraulic_radius", 0)

        # - - 水力半径
        self.channel_velocity = kwargs.get("channel_velocity", 0.0)

        # m/s - 河道断面平均流速
        self.K = kwargs.get("K")

        # s - 蓄水常数（None时由曼宁公式自动估算）
        self.x = kwargs.get("x", 0.2)

        # - - 流量比重因子（0~0.5）
        self.prev_inflow_vol = kwargs.get("prev_inflow_vol", 0.0)

        # m³ - 上一时段入流体积
        self.prev_outflow_vol = kwargs.get("prev_outflow_vol", 0.0)

        # m³ - 上一时段出流体积
        self.bed_conductivity = kwargs.get("bed_conductivity", 0.0)

        # m/s - 河床水力传导度（0表示无渗漏）
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['river_muskingum_routing'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['_calc_geometry', '_estimate_K', '_muskingum_coefficients'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

    # ----------------- NEW RUN_BEHAVIOURS 方法
    def river_muskingum_routing(self):
        """
        基于马斯京根法的河道洪水演算，包含蒸发和渗漏损失，严格保证质量守恒。
        """
        # previous_storage = self.storage.volume
        # ---- 1. 混合入流 ----
        self.storage.mix(self.inflow)
    
        # ---- 2. 计算河道渗漏损失 ----
        self.seepage_loss = self.attempted_seepage.copy()
        if self.seepage_loss.volume > self.storage.volume:
            print(f'警告：河道{self._name} 计划渗漏 {self.seepage_loss.volume} m3超过实际水量 {self.storage.volume} m3，将只渗漏后者')
            self.seepage_loss.volume = self.storage.volume
        self.storage.remove(self.seepage_loss)
    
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
    
        # ---- 4. 确定马斯京根参数 ----
        self._estimate_K()
        x_val = max(0.0, min(0.5, self.x))  # 钳制在 [0, 0.5]
    
        # ---- 5. 子时段演算（保证数值稳定） ----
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
    
        # ---- 6. 更新诊断输出 ----
        self._calc_geometry()
        if self.depth > 0 and self.K is not None and self.K > 0:
            self.channel_velocity = self.length / self.K if isinstance(self.K, (int, float)) else 0.0
        else:
            self.channel_velocity = 0.0
        
        # # 检查mass_balance
        # delta_storage = self.storage.volume - previous_storage
        # mb_error = self.inflow.volume - self.outflow.volume - self.seepage_loss.volume - delta_storage
        # if abs(mb_error) > constants.FLOAT_ACCURACY:
        #     print(f'水量平衡在河流 {self._name} 时间 {self.t} 中未能达到，{mb_error}, 其中'
        #           f'inflow = {self.inflow.volume},'
        #           f'outflow = {self.outflow.volume},'
        #           f'seepage_loss = {self.seepage_loss.volume},'
        #           f'delta_storage = {delta_storage},'
        #           )
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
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
    