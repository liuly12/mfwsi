# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_waterparcel(self):
    """重新初始化所有waterparcel里面的waterqualityindicators""" 
    self.capacity = self.area * self.depth # [m3]

def mass_balance(self):
    """
    水箱质量平衡计算
    完整处理水量、质量、浓度的同步更新，确保物质守恒
    """
    self.storage.mix(self.inflow)
    # 判断产流
    self.outflow.empty()
    if self.storage.volume > self.capacity:
        self.outflow = self.storage.remove_proportion(self.storage.volume - self.capacity)
    # 计算蒸发
    self.actual_et = self.potential_et.copy()
    if self.storage.volume < self.potential_et.volume:
        self.actual_et.volume = self.storage.volume
    self.storage.remove(self.actual_et)

