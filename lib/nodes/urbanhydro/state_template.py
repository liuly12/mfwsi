# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_settings(self):
    pass

def prepare_climate(self):
    """气候数据 → imperviousland"""
    rainfall = self.actual_et.generate_blank_waterparcel()
    rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
    self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)

    et = self.actual_et.generate_blank_waterparcel()
    et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
    self.publish(('UrbanHydro', 'reference_et_imperviousland'), et, self._bulletinboard)

def distribute_inflows(self):
    """按合流/分流比例分配雨水和污水到三个管网"""
    stormwater = self.imperviousland.surface_runoff.copy()
    wastewater = self.households.wastewater.copy()
    
    # 合流部分
    sw_to_be_combined = stormwater.remove_proportion(stormwater.volume * self.combined_fraction)
    ww_to_be_combined = wastewater.remove_proportion(wastewater.volume * self.combined_fraction)
    sw_to_be_combined.mix(ww_to_be_combined)
    self.publish(('UrbanHydro', 'inflow_combined'), sw_to_be_combined, self._bulletinboard)
    
    # 分流-雨水管
    self.publish(('UrbanHydro', 'inflow_storm'), stormwater, self._bulletinboard)
    
    # 分流-污水管
    self.publish(('UrbanHydro', 'inflow_sanitary'), wastewater, self._bulletinboard)

def update_outputs(self):
    """汇总所有输出"""
    self.actual_et = self.imperviousland.actual_et.copy()
    
    # 排向 WWTP 的污水（合并合流管+污水管出流）
    self.sewage_to_wwtp = self.combined_sewer.outflow.copy()
    self.sewage_to_wwtp.mix(self.sanitary_sewer.outflow.copy())
    
    # CSO 溢流
    self.cso_overflow = self.combined_sewer.overflow.copy()
    
    # 雨水排放（storm_outflow + storm_overflow）
    self.storm_discharge = self.storm_sewer.outflow.copy()
    self.storm_discharge.mix(self.storm_sewer.overflow.copy())
    
    # 总渗漏
    self.leakage_to_gw = self.combined_sewer.leakage_to_groundwater.copy()
    self.leakage_to_gw.mix(self.storm_sewer.leakage_to_groundwater.copy())
    self.leakage_to_gw.mix(self.sanitary_sewer.leakage_to_groundwater.copy())

