# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_settings(self):
    """根据配置初始化土地单元实例"""
    # 注册acquire_keys
    for landunit in self.landunits:
        acquire_keys = {('RuralHydro', 'rainfall_'+landunit._name): 'rainfall',
                        ('RuralHydro', 'reference_et_'+landunit._name): 'reference_et',
                        }
        self._register_acquire_keys(landunit._name, acquire_keys)
    # 注册behaviour_running_order
    self._behaviour_running_order = ['prepare_climate'] + ['state:'+landunit._name for landunit in self.landunits] + ['aggregate_for_routing', 'state:surface_runoff_routing_tank', 'state:subsurface_runoff_routing_tank', 'state:percolation_routing_tank', 'update_outputs']

def prepare_climate(self):
    """准备气候数据"""
    # [WaterParcel]
    for landunit in self.landunits:
        rainfall = self.percolation.generate_blank_waterparcel()
        rainfall.volume = landunit.area * self.rainfall * constants.MM_TO_M
        self.publish(('RuralHydro', 'rainfall_'+landunit._name), rainfall, self._bulletinboard)
        reference_et = self.percolation.generate_blank_waterparcel()
        reference_et.volume = landunit.area * self.reference_et * constants.MM_TO_M
        self.publish(('RuralHydro', 'reference_et_'+landunit._name), reference_et, self._bulletinboard)

def aggregate_for_routing(self):
    """流域尺度上集合过程"""
    total_perviousland_surface_runoff_generation = self.actual_et.generate_blank_waterparcel()
    total_perviousland_subsurface_runoff_generation = self.actual_et.generate_blank_waterparcel()
    total_perviousland_percolation_generation = self.actual_et.generate_blank_waterparcel()
    for landunit in self.landunits:
        total_perviousland_surface_runoff_generation.mix(self._bulletinboard[(landunit._name, 'surface_runoff')])
        total_perviousland_subsurface_runoff_generation.mix(self._bulletinboard[(landunit._name, 'subsurface_runoff')])
        total_perviousland_percolation_generation.mix(self._bulletinboard[(landunit._name, 'percolation')])
    self.publish(('RuralHydro', 'total_perviousland_surface_runoff_generation'), total_perviousland_surface_runoff_generation, self._bulletinboard)
    self.publish(('RuralHydro', 'total_perviousland_subsurface_runoff_generation'), total_perviousland_subsurface_runoff_generation, self._bulletinboard)
    self.publish(('RuralHydro', 'total_perviousland_percolation_generation'), total_perviousland_percolation_generation, self._bulletinboard)

def update_outputs(self):
    """更新输出"""
    self.actual_et.empty()
    for landunit in self.landunits:
        self.actual_et.mix(self._bulletinboard[(landunit._name, 'actual_et')])
    self.surface_runoff = self.surface_runoff_routing_tank.outflow.copy()
    self.subsurface_runoff = self.subsurface_runoff_routing_tank.outflow.copy()
    self.percolation = self.percolation_routing_tank.outflow.copy()

