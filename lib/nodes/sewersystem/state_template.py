# Auto-generated behaviors file
# User-defined functions extracted from template

def sewer_water_balance(self):
    """
    概念性排水系统水量平衡
    逻辑：接收入流 → 管网蒸发 → 蓄满/出流/溢流 → 管网渗漏

    物理过程链：
    1. 汇入 → 地表径流和污水混合进入管网
    2. 蒸发 → 明渠/检查井暴露水面的少量蒸发
    3. 出流 → 受下游处理/排放能力限制的有序排出
    4. 溢流 → 超出总调蓄容积的水溢流至河道
    5. 渗漏 → 管壁破损导致的水量损失到地下水
    """
    # ===== 1. 总入流 = 地表径流 + 生活污水 =====
    self.storage.mix(self.stormwater_inflow)
    self.storage.mix(self.sanitary_inflow)

    # ===== 2. 受控出流（受下游处理能力限制） =====
    potential_outflow = min(
        self.max_outflow_rate,   # 下游处理能力上限
        self.storage.volume                  # 实际可出流的水量
    )
    self.outflow = self.storage.remove_proportion(potential_outflow)

    # ===== 3. 溢流判断（蒸发和出流后仍超出调蓄容积） =====
    self.cso_overflow.empty()
    if self.storage.volume > self.total_storage_capacity:
        excess = self.storage.volume - self.total_storage_capacity
        self.cso_overflow = self.storage.remove_proportion(excess)

    # ===== 4. 管网渗漏（与当前蓄水量成正比）=====
    leakage_vol = self.storage.volume * self.leakage_fraction
    self.leakage_to_groundwater = self.storage.remove_proportion(leakage_vol)

