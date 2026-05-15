# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_waterparcel(self):
    """校验 storage/inflow/outflow 的水质指标一致性"""
    if not (self.storage.water_quality_indicators_info ==
            self.inflow.water_quality_indicators_info ==
            self.outflow.water_quality_indicators_info):
        raise ValueError("storage/inflow/outflow 的 water_quality_indicators_info 设置不一致，请检查 config")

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

