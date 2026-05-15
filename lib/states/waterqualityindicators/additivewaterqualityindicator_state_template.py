# Auto-generated behaviors file
# User-defined functions extracted from template

def update_concentration_from_mass(self, volume: float):
    """根据浓度更新质量"""
    self.concentration = self.mass / max(1e-9, volume) * 1000  # kg/m3 -> mg/L

def empty(self):
    """重置为空"""
    self.mass = 0.0
    self.concentration = 0.0

