# Auto-generated behaviors file
# User-defined functions extracted from template

def calculate_potential_et(self):
    """计算潜在蒸发量及灌溉需求，考虑植被生长状态"""
    # total_available_water & readily_available_water & crop_water_stress_coefficient
    total_available_water = self.soil.field_capacity - self.soil.wilting_point # [m3] 植物总共可以获取的水总量
    readily_available_water = total_available_water * self.vegetation.et_depletion_factor # [m3] 植物马上可以获取的水总量
    root_zone_depletion = max(0, self.soil.field_capacity - self.soil.storage.volume) # [m3] 如果土壤水高于田间持水量则无depletion
    if root_zone_depletion < readily_available_water:
        crop_water_stress_coefficient = 1 # [0-1] 无胁迫，完全蒸发，potential_et不变
    else:
        crop_water_stress_coefficient = max(0, (total_available_water - root_zone_depletion) / ((1 - self.vegetation.et_depletion_factor) * total_available_water)) # # [0-1] 有胁迫，不完全蒸发，potential_et减少
    
    potential_et = self.reference_et.copy()
    potential_et.volume *= self.vegetation.crop_factor * crop_water_stress_coefficient # [m3]
    self.publish(('PerviousLand', 'potential_et'), potential_et, self._bulletinboard)
    
    # potential_evapotransipiration & irrigation demand
    net_irrigation_demand = 0.0
    if self.maximum_allowable_depletion_fraction is not None:
        if self.vegetation.current_stage == 'fallow':
            pass  # 休耕期不灌溉，保持 0
        else:
            maximum_allowable_depletion = total_available_water * self.maximum_allowable_depletion_fraction
            if root_zone_depletion > maximum_allowable_depletion:
                net_irrigation_demand = root_zone_depletion - maximum_allowable_depletion
    self.irrigation_demand = net_irrigation_demand / self.irrigation_efficiency

def calculate_attempted_infiltration(self):
    """计算计划入渗"""
    attempted_infiltration = self.canopy_storage.outflow
    attempted_infiltration.mix(self.irrigation)
    self.publish(('PerviousLand', 'attempted_infiltration'), attempted_infiltration, self._bulletinboard)

def partition_effective_precipitation(self):
    
    # 综合植物蒸发与冠层截留蒸发
    self.actual_et = self.soil.actual_et
    self.actual_et.mix(self.canopy_storage.actual_et)
    # 分配有效降水至径流产流[计算变量均为WaterParcel]
    effective_precipitation = self.soil.effective_precipitation
    self.surface_runoff = effective_precipitation.remove_proportion(effective_precipitation.volume * self.surface_runoff_coefficient)
    self.surface_runoff.mix(self.soil.infiltration_excess) # 超渗产流 + 蓄满产流
    self.percolation = effective_precipitation.remove_proportion(effective_precipitation.volume * self.percolation_coefficient)
    self.subsurface_runoff = effective_precipitation

