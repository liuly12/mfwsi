# Auto-generated behaviors file
# User-defined functions extracted from template

def sewer_water_balance(self):
    """
    概念性排水系统水量平衡（Generic：不区分入流来源）
    
    物理过程链：
    1. 汇入 → 接收上层分配的总入流
    2. 出流 → 受下游处理/排放能力限制的有序排出
    3. 溢流 → 超出总调蓄容积的水溢流至河道
    4. 渗漏 → 管壁破损导致的水量损失到地下水
    """
    # ===== 1. 总入流 =====
    self.storage.mix(self.inflow)
    
    # ===== 2. 管网渗漏 =====
    leakage_vol = self.storage.volume * self.leakage_fraction
    self.leakage_to_groundwater = self.storage.remove_proportion(leakage_vol)

    # ===== 3. 受控出流 =====
    potential_outflow = min(self.max_outflow_rate, self.storage.volume)
    self.outflow = self.storage.remove_proportion(potential_outflow)

    # ===== 4. 溢流 =====
    self.overflow.empty()
    if self.storage.volume > self.total_storage_capacity:
        excess = self.storage.volume - self.total_storage_capacity
        self.overflow = self.storage.remove_proportion(excess)

