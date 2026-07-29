# Auto-generated behaviors file
# User-defined functions extracted from template

def initialise(self):
    """初始化尺寸参数"""
    self.storage.volume = (self.head - self.z_bottom) * self.area * self.s # [m3]
    self.capacity = (self.z_surface - self.z_bottom) * self.area * self.s # [m3]
    
    # 初始化external_inflows
    self.external_inflows = {external_name: self.storage.generate_blank_waterparcel() for external_name in self.external_conductance.keys()}

def mass_balance(self):
    """计算质量守恒""" #在 delta_t 不太大的情况下，显式 Euler 的误差通常可接受，因为水头变化不会在一瞬间完成
    
    self.update_head() # 由于storage变动更新水头
    
    # external_fluxes
    # 计算与gw的交互
    for gw_name, gw_head in self.external_heads['gw'].items():
        delta_h = gw_head - self.head # [m]
        if delta_h < 0:
            external_flux = self.external_conductance[gw_name] * delta_h # [m3]
            self.external_outflows[gw_name] = self.storage.remove_proportion(abs(external_flux)) # [- -> +][WaterParcel] 注入对方
            self.external_inflow_demands[gw_name] = 0
        else: # 等待对方注入
            self.external_outflows[gw_name] = self.storage.generate_blank_waterparcel() # [- -> +][WaterParcel] 注入对方
            self.external_inflow_demands[gw_name] = 0
    # 计算下一步长的inflow_demand与outflows
    # river/lake/wetland = surface_water_bodies
    for external_name, (external_head, external_datum) in self.external_heads['surface_wb'].items():
        if external_head > self.head: # 渗漏
            delta_h = external_head - external_datum # [m]
            external_flux = self.external_conductance[external_name] * delta_h # [m3]
            self.external_inflow_demands[external_name] = external_flux # [m3] 只是一个需求，需要等待对方注入
            self.external_outflows[external_name] = self.storage.generate_blank_waterparcel()
        else: # 基流
            delta_h = self.head - external_head # [m]
            external_flux = self.external_conductance[external_name] * delta_h # [m3]
            self.external_inflow_demands[external_name] = 0
            self.external_outflows[external_name] = self.storage.remove_proportion(external_flux) # [- -> +][WaterParcel] 注入对方
    # pipe
    for external_name, external_head in self.external_heads['pipe'].items():
        delta_h = external_head - self.head # [m]
        external_flux = self.external_conductance[external_name] * delta_h # [m3]
        if delta_h > 0:
            self.external_inflow_demands[external_name] = external_flux # [m3] 只是一个需求，需要等待对方注入
            self.external_outflows[external_name] = self.storage.generate_blank_waterparcel()
        else:
            self.external_inflow_demands[external_name] = 0
            self.external_outflows[external_name] = self.storage.remove_proportion(abs(external_flux)) # [- -> +][WaterParcel] 注入对方

    # external_fluxes
    # 更新上一步长的influxes
    for external_name, external_inflow in self.external_inflows.items():
        self.storage.mix(external_inflow)
    
    # recharge
    for land_name, land_recharge in self.recharge.items():
        self.storage.mix(land_recharge) # [WaterParcel]可以直接mix
    # well
    for well_name, well_flux in self.well_fluxes.items():
        if well_flux > 0: # 注水
            well_flux_wp = self.storage.generate_blank_waterparcel()
            well_flux_wp.volume = well_flux
            self.storage.mix(well_flux_wp)
        else: # 抽水
            well_flux_up = self.storage.remove_proportion(abs(well_flux)) #!!! 暂未考虑抽干情况

def update_head(self):
    """更新head"""
    self.head = self.storage.volume / self.area / self.s + self.z_bottom # [m]

