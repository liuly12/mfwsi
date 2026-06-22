# Auto-generated behaviors file
# User-defined functions extracted from template

def apply_heat_transfer(self):
    """应用热交换（牛顿冷却定律）"""
    temp_diff = self.ambient_temp - self.value
    temp_change = self.heat_transfer_coeff * temp_diff * self.delta_t
    self.value += temp_change

