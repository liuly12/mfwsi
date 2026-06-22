# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_waterparcel(self):
    """重新初始化所有waterparcel里面的waterqualityindicators""" 
    pass

def transform_into_volume(self):
    """无量纲/mm参数转换为体积m3"""
    soil_volume = self.depth * self.area
    self.total_porosity *= soil_volume
    self.field_capacity *= soil_volume
    self.wilting_point *= soil_volume
    
    self.infiltration_capacity *= constants.MM_TO_M * self.area

def water_balance(self):
    """水量平衡"""
    # 计算入渗量
    infiltration_capacity = min(self.infiltration_capacity, self.total_porosity - self.storage.volume) # [m3] 动态更新入渗能力
    self.actual_infiltration = self.attempted_infiltration.copy() # [WaterParcel] 默认均可入渗
    self.infiltration_excess = self.storage.generate_blank_waterparcel() # 空[WaterParcel] # 需要设计一个空的
    if self.attempted_infiltration.volume > infiltration_capacity:
        self.infiltration_excess = self.actual_infiltration.remove_proportion(self.attempted_infiltration.volume - infiltration_capacity)
    
    # 计算潜在土壤含水量
    potential_storage = self.storage.copy()
    potential_storage.mix(self.actual_infiltration)
    potential_storage.remove(self.potential_et)
    
    # 分类讨论[计算变量均为WaterParcel]
    if potential_storage.volume > self.field_capacity: # [m3]
        self.actual_et = self.potential_et
        self.effective_precipitation = potential_storage.remove_proportion(potential_storage.volume - self.field_capacity)
        self.storage = potential_storage
    else:
        self.effective_precipitation = self.storage.generate_blank_waterparcel() # 空[WaterParcel]
        if potential_storage.volume < self.wilting_point: # [m3]
            self.actual_et = self.potential_et.copy()
            self.actual_et.remove_proportion(self.wilting_point - potential_storage.volume) # 移除凋萎系数下不能被蒸发的部分
            self.storage.mix(self.actual_infiltration)
            self.storage.remove(self.actual_et)
        else:
            self.actual_et = self.potential_et
            self.storage = potential_storage

