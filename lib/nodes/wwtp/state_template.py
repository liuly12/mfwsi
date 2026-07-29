# Auto-generated behaviors file
# User-defined functions extracted from template

def wwtp_process(self):
    """
    WWTP 处理过程（含调节池暂存机制）：
    1. 入流 → 处理池
    2. 优先从调节池退回暂存水再处理（避免虚假 bypass）
    3. 受处理能力限制，有序处理出水
    4. 超量水先存入调节池
    5. 调节池满后才 bypass 直排河道
    """
    # ===== 1. 入流 =====
    self.storage.mix(self.inflow)
    
    # ===== 2. 优先处理调节池上一步暂存的水 =====
    if self.storm_tank.volume > constants.FLOAT_ACCURACY:
        reclaim = min(
            self.treatment_capacity - self.storage.volume,  # 剩余处理能力
            self.storm_tank.volume
        )
        if reclaim > 0:
            reclaimed = self.storm_tank.remove_proportion(reclaim)
            self.storage.mix(reclaimed)
    
    # ===== 3. 处理出水 =====
    treatable = min(self.treatment_capacity, self.storage.volume)
    self.treated_effluent = self.storage.remove_proportion(treatable)
    
    # ===== 4. 超量水暂存到调节池 =====
    if self.storage.volume > constants.FLOAT_ACCURACY:
        # 剩余水全部尝试存入调节池
        remaining = self.storage.volume
        storm_space = self.storm_tank_capacity - self.storm_tank.volume
        
        if remaining <= storm_space:
            # 调节池有空间，全部暂存
            to_store = self.storage.remove_proportion(remaining)
            self.storm_tank.mix(to_store)
        else:
            # 调节池不够，先存满
            if storm_space > 0:
                to_store = self.storage.remove_proportion(storm_space)
                self.storm_tank.mix(to_store)
            # 剩余 bypass
            still_remaining = self.storage.volume
            if still_remaining > constants.FLOAT_ACCURACY:
                self.bypass = self.storage.remove_proportion(still_remaining)

