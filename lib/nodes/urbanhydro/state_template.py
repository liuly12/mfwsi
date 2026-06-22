# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_settings(self):
    """根据配置初始化土地单元实例"""
    pass

def prepare_climate(self):
    """准备气候数据"""
    # [WaterParcel]
    rainfall = self.actual_et.generate_blank_waterparcel()
    rainfall.volume = self.imperviousland.area * self.rainfall * constants.MM_TO_M
    self.publish(('UrbanHydro', 'rainfall_imperviousland'), rainfall, self._bulletinboard)
    reference_et = self.actual_et.generate_blank_waterparcel()
    reference_et.volume = self.imperviousland.area * self.reference_et * constants.MM_TO_M
    self.publish(('UrbanHydro', 'reference_et_imperviousland'), reference_et, self._bulletinboard)

def update_outputs(self):
    """更新输出"""
    self.actual_et = self.imperviousland.actual_et.copy()
    self.sewage_discharge = self.sewersystem.outflow.copy()
    self.sewage_discharge.mix(self.sewersystem.cso_overflow.copy())
    self.leakage = self.sewersystem.leakage_to_groundwater.copy()

