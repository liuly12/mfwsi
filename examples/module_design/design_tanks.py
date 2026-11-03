# -*- coding: utf-8 -*-
"""
Pure Water Quantity Tanks (No WaterParcel, No Water Quality).
"""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder

# =========================================================================
# Example 1: Open Surface Tank (Categorized as 'tank')
# =========================================================================
# Represents surface depression storage, wetlands, or reservoirs
template = ModuleTemplate(
    class_name='OpenSurfaceTank', 
    base_class='Module', 
    category='tank'  # Categorized as abstract tank component
)

# Pure water volumes (floats) in m³
template.add_attr(attr_name='storage', attr_type='state_vars', attr_value=0.0, attr_unit='m3', attr_doc='Storage volume')
template.add_attr(attr_name='inflow', attr_type='inputs', attr_value=0.0, attr_unit='m3', attr_doc='Inflow volume')
template.add_attr(attr_name='outflow', attr_type='outputs', attr_value=0.0, attr_unit='m3', attr_doc='Outflow volume')
template.add_attr(attr_name='actual_et', attr_type='outputs', attr_value=0.0, attr_unit='m3', attr_doc='Actual evaporation')
template.add_attr(attr_name='potential_et', attr_type='inputs', attr_value=0.0, attr_unit='m3', attr_doc='Potential evaporation')
template.add_attr(attr_name='area', attr_type='parameters', attr_value=10.0, attr_unit='m2', attr_doc='Surface area')
template.add_attr(attr_name='depth', attr_type='parameters', attr_value=1.0, attr_unit='m', attr_doc='Depth')
template.add_attr(attr_name='capacity', attr_type='parameters', attr_value=1e9, attr_unit='m3', attr_doc='Maximum capacity')

def validate_tank_params(self):
    """Initialize capacity based on area and depth."""
    self.capacity = self.area * self.depth

def mass_balance(self):
    """Pure water mass balance calculation."""
    # 1. Add inflow to storage
    self.storage += self.inflow
    
    # 2. Calculate overflow (outflow)
    self.outflow = 0.0
    if self.storage > self.capacity:
        self.outflow = self.storage - self.capacity
        self.storage = self.capacity
        
    # 3. Calculate actual evaporation
    self.actual_et = self.potential_et
    if self.storage < self.potential_et:
        self.actual_et = self.storage
        
    self.storage -= self.actual_et

template.add_behaviours(behaviour_type='initialisation_behaviours', behaviours=[validate_tank_params])
template.add_behaviours(behaviour_type='running_behaviours', behaviours=[mass_balance])

# Build and load
OpenSurfaceTank = ModuleBuilder.build(template, is_temp=False)


# =========================================================================
# Example 2: Routing Tank (Categorized as 'tank')
# =========================================================================
# Represents river reach routing or linear reservoir routing
template = ModuleTemplate(
    class_name='RoutingTank', 
    base_class='Module', 
    category='tank'  # Categorized as abstract tank component
)

template.add_attr(attr_name='storage', attr_type='state_vars', attr_value=0.0, attr_unit='m3', attr_doc='Storage volume')
template.add_attr(attr_name='inflow', attr_type='inputs', attr_value=0.0, attr_unit='m3', attr_doc='Inflow volume')
template.add_attr(attr_name='outflow', attr_type='outputs', attr_value=0.0, attr_unit='m3', attr_doc='Outflow volume')
template.add_attr(attr_name='residence_time', attr_type='parameters', attr_value=1.0, attr_unit='day', attr_doc='Residence time')

def routing_balance(self):
    """Pure water mass balance for a linear reservoir routing tank."""
    # 1. Add inflow to storage
    self.storage += self.inflow
    
    # 2. Calculate outflow based on linear reservoir assumption
    self.outflow = self.storage / self.residence_time
    self.storage -= self.outflow

template.add_behaviours(behaviour_type='running_behaviours', behaviours=[routing_balance])

# Build and load
RoutingTank = ModuleBuilder.build(template, is_temp=False)


# =========================================================================
# Test the Tanks (Demonstration)
# =========================================================================
if __name__ == "__main__":
    # ---------------------------------------------------------
    # Demo 1: OpenSurfaceTank (Normal Case)
    # ---------------------------------------------------------
    print("--- Testing OpenSurfaceTank ---")
    tank_a = OpenSurfaceTank(
        name='Wetland',
        t=datetime(2024, 1, 1),
        delta_t=86400, 
        area=100.0, 
        depth=2.0, 
        storage=50.0,
        inflow=10.0,
        potential_et=5.0
    )
    tank_a.validate_tank_params()
    tank_a.mass_balance()
    
    print(f"Storage: {tank_a.storage} m³ (Expected: 55.0)")
    print(f"Outflow: {tank_a.outflow} m³ (Expected: 0.0)")
    print(f"Actual ET: {tank_a.actual_et} m³ (Expected: 5.0)")

    # ---------------------------------------------------------
    # Demo 2: RoutingTank (Linear Reservoir)
    # ---------------------------------------------------------
    print("\n--- Testing RoutingTank ---")
    tank_b = RoutingTank(
        name='RiverReach',
        t=datetime(2024, 1, 1),
        delta_t=86400,
        residence_time=2.0,
        storage=1000.0,
        inflow=50.0
    )
    tank_b.routing_balance()
    
    print(f"Storage: {tank_b.storage} m³ (Expected: 525.0)")
    print(f"Outflow: {tank_b.outflow} m³ (Expected: 525.0)")