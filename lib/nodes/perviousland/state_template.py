# Auto-generated behaviors file
# User-defined functions extracted from template

def validate_settings(self):
    """"""
    # 检查设置
    
    
    self._register_acquire_keys(state_name = 'PerviousLand', acquire_keys = {('surface_runoff_routing_tank', 'outflow'): 'surface_runoff',
                                                                             ('subsurface_runoff_routing_tank', 'outflow'): 'subsurface_runoff',
                                                                             ('percolation_routing_tank', 'outflow'): 'percolation',                
                                                                             })

    self._behaviour_running_order = ['calculate_attempted_infiltration', 
                                     'state:soil_water', 
                                     'state:surface_runoff_routing_tank', 
                                     'state:subsurface_runoff_routing_tank', 
                                     'state:percolation_routing_tank',
                                     'update_outputs' # 不运行behaviours不更新，感觉逻辑有点问题，需要重新设计
                                     ]

def calculate_attempted_infiltration(self):
    """计算计划入渗"""
    # [WaterParcel]
    self.attempted_infiltration = self.rainfall.copy()
    self.attempted_infiltration.mix(self.irrigation)

def update_outputs(self):
    """水文全过程"""
    pass

