# Auto-generated behaviors file
# User-defined functions extracted from template

def calculate_potential_et(self):
    """
    不透水地表产流计算
    逻辑：降雨 → 填充洼蓄 → 产流 → 蒸发
    """
    potential_et = self.reference_et.copy()
    potential_et.remove_proportion(potential_et.volume * (1 - self.evaporation_reduction_factor)) # [m3]
    self.publish(('ImperviousLand', 'potential_et'), potential_et, self._bulletinboard)

def assign_runoffs(self):
    """赋值出流"""
    self.actual_et = self.depression_storage.actual_et
    self.surface_runoff = self.depression_storage.outflow
    self.subsurface_runoff.empty()
    self.percolation.empty()

