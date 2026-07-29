# Auto-generated behaviors file
# User-defined functions extracted from template

def update_head(self):
    """更新head"""
    self.storage.volume = (self.head - self.z_bottom) * self.s * self.area # [m3] head 保持不变

