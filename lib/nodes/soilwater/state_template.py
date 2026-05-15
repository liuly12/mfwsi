# Auto-generated behaviors file
# User-defined functions extracted from template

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

