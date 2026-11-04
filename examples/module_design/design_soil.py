# -*- coding: utf-8 -*-
"""
Soil Module Design Script with demonstration.
"""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
import mfwsi.utils.constants as constants

# =========================================================================
# 1. Define the Module Template
# =========================================================================
template = ModuleTemplate(class_name='Soil', base_class='Module', category='rural_catchment')

template.add_attr('storage', 'state_vars', 0.0, 'm3', 'Soil water')
template.add_attr('actual_infiltration', 'state_vars', 0.0, 'm3', 'Actual infiltration')
template.add_attr('attempted_infiltration', 'inputs', 0.0, 'm3', 'Attempted infiltration')
template.add_attr('potential_et', 'inputs', 0.0, 'm3', 'Potential ET')
template.add_attr('actual_et', 'outputs', 0.0, 'm3', 'Actual ET')
template.add_attr('effective_precipitation', 'outputs', 0.0, 'm3', 'Effective precipitation')
template.add_attr('infiltration_excess', 'outputs', 0.0, 'm3', 'Infiltration excess')
template.add_attr('depth', 'parameters', 1.0, 'm', 'Depth')
template.add_attr('area', 'parameters', 10.0, 'm2', 'Area')
template.add_attr('total_porosity', 'parameters', 0.45, '0-1', 'Total porosity')
template.add_attr('field_capacity', 'parameters', 0.3, '0-1', 'Field capacity')
template.add_attr('wilting_point', 'parameters', 0.15, '0-1', 'Wilting point')
template.add_attr('infiltration_capacity', 'parameters', 40.0, 'mm', 'Infiltration capacity')

def soil_transform(self):
    """Convert dimensionless/mm parameters into volume (m3)."""
    soil_volume = self.depth * self.area
    self.total_porosity *= soil_volume
    self.field_capacity *= soil_volume
    self.wilting_point *= soil_volume
    self.infiltration_capacity *= constants.MM_TO_M * self.area

def soil_water_balance(self):
    """Pure water mass balance for soil."""
    infil_capacity = min(self.infiltration_capacity, self.total_porosity - self.storage)
    self.actual_infiltration = min(self.attempted_infiltration, infil_capacity)
    self.infiltration_excess = self.attempted_infiltration - self.actual_infiltration

    potential_storage = self.storage + self.actual_infiltration - self.potential_et
    if potential_storage > self.field_capacity:
        self.actual_et = self.potential_et
        self.effective_precipitation = potential_storage - self.field_capacity
        self.storage = self.field_capacity
    else:
        self.effective_precipitation = 0.0
        if potential_storage < self.wilting_point:
            self.actual_et = max(0.0, self.storage + self.actual_infiltration - self.wilting_point)
            self.storage = self.storage + self.actual_infiltration - self.actual_et
        else:
            self.actual_et = self.potential_et
            self.storage = potential_storage

template.add_behaviours('initialisation_behaviours', [soil_transform])
template.add_behaviours('running_behaviours', [soil_water_balance])
template.dep_manager.register('constants', 'mfwsi.utils.constants')

Soil = ModuleBuilder.build(template, is_temp=False)

# =========================================================================
# 2. Demonstration
# =========================================================================
if __name__ == "__main__":
    print("Building Soil module...")

    # Case 1: Normal Infiltration (infiltration capped by capacity)
    soil_a = Soil(
        name='SoilA', t=datetime(2024, 1, 1), delta_t=86400,
        depth=1.0, area=10.0,
        total_porosity=0.45, field_capacity=0.30, wilting_point=0.15,
        infiltration_capacity=40.0,  # mm -> 0.4 m3 after transform
        attempted_infiltration=2.0,  # m3
        potential_et=0.5             # m3
    )
    soil_a.soil_water_balance()

    # Expected: 
    #   infiltration_capacity = 40mm * 0.001 * 10 = 0.4 m3
    #   actual_infiltration = min(2.0, 0.4) = 0.4, excess = 1.6
    #   potential_storage = 0 + 0.4 - 0.5 = -0.1 < wilting_point(1.5)
    #   actual_et = max(0, 0 + 0.4 - 1.5) = 0, storage = 0.4
    print("\n--- Testing Soil: Normal Infiltration (Limited) ---")
    print(f"Actual Infiltration: {soil_a.actual_infiltration:.2f} m3 (Expected: 0.40)")
    print(f"Infiltration Excess: {soil_a.infiltration_excess:.2f} m3 (Expected: 1.60)")
    print(f"Storage: {soil_a.storage:.2f} m3 (Expected: 0.40)")
    print(f"Actual ET: {soil_a.actual_et:.2f} m3 (Expected: 0.00)")

    # Case 2: High storage (saturation excess)
    soil_b = Soil(
        name='SoilB', t=datetime(2024, 1, 1), delta_t=86400,
        depth=1.0, area=10.0,
        total_porosity=0.45, field_capacity=0.30, wilting_point=0.15,
        infiltration_capacity=40.0,
        storage=3.5,                # <--- 修改点：初始 3.5 m3 超过了田间持水量 3.0 m3
        attempted_infiltration=1.0,
        potential_et=0.5
    )
    soil_b.soil_water_balance()

    # Expected：
    #   actual_infiltration = 0.4
    #   potential_storage = 3.5 + 0.4 - 0.5 = 3.4 > field_capacity(3.0)
    #   actual_et = 0.5
    #   effective_precipitation = 3.4 - 3.0 = 0.4
    #   storage = field_capacity = 3.0
    print("\n--- Testing Soil: Saturation Excess ---")
    print(f"Actual ET: {soil_b.actual_et:.2f} m3 (Expected: 0.50)")
    print(f"Effective Precipitation: {soil_b.effective_precipitation:.2f} m3 (Expected: 0.40)")
    print(f"Storage: {soil_b.storage:.2f} m3 (Expected: 3.00)")