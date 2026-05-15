# Auto-generated behaviors file
# User-defined functions extracted from template

def apply_nitrification(self):
    # 温度修正
    self.nitrification_rate = self.temperature_adjustment(
        self.base_nitrification_rate,
        self.temperature,
        self.nitrification_q10,
        self.base_temperature
    )
    decay_factor = math.exp(-self.nitrification_rate * self.delta_t)
    
    self.nitrification_loss = self.mass * (1 - decay_factor)
    self.mass *= decay_factor

def apply_volatilization(self):
    """应用挥发作用"""
    # 温度修正
    self.volatilization_rate = self.temperature_adjustment(
        self.base_volatilization_rate,
        self.temperature,
        self.volatilization_q10,
        self.base_temperature
    )
    decay_factor = math.exp(-self.volatilization_rate * self.delta_t)
    self.mass *= decay_factor

def temperature_adjustment(self, base_rate, temperature, q10, base_temperature):
    """应用Q10温度修正"""
    return base_rate * (q10 ** ((temperature - base_temperature) / 10.0))

