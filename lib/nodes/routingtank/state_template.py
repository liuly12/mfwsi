# Auto-generated behaviors file
# User-defined functions extracted from template

def mass_balance(self):
    """
    水箱质量平衡计算
    完整处理水量、质量、浓度的同步更新，确保物质守恒
    """
    self.storage.mix(self.inflow)
    
    outflow_volume = self.storage.volume / self.residence_time
    self.outflow = self.storage.remove_proportion(outflow_volume)

