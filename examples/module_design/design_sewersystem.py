# -*- coding: utf-8 -*-
"""
SewerSystem Module Design Script with demonstration.
"""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
import mfwsi.utils.constants as constants

# =========================================================================
# 1. Define the Module Template
# =========================================================================
template = ModuleTemplate(class_name='SewerSystem', base_class='Module', category='urban_catchment')

template.add_attr('storage', 'state_vars', 0.0, 'm3', 'Storage volume')
template.add_attr('inflow', 'inputs', 0.0, 'm3', 'Inflow volume')
template.add_attr('total_storage_capacity', 'parameters', 1000.0, 'm3', 'Storage capacity')
template.add_attr('max_outflow_rate', 'parameters', 43200.0, 'm3/day', 'Max outflow rate')
template.add_attr('leakage_fraction', 'parameters', 0.0, '0-1', 'Leakage fraction')
template.add_attr('outflow', 'outputs', 0.0, 'm3', 'Controlled outflow')
template.add_attr('overflow', 'outputs', 0.0, 'm3', 'Overflow')
template.add_attr('leakage', 'outputs', 0.0, 'm3', 'Leakage')

def sewer_balance(self):
    """Generic sewer mass balance."""
    self.storage += self.inflow
    self.leakage = self.storage * self.leakage_fraction
    self.storage -= self.leakage

    max_vol_out = self.max_outflow_rate * (self.delta_t / constants.DAY_TO_SECOND)
    self.outflow = min(max_vol_out, self.storage)
    self.storage -= self.outflow

    self.overflow = max(0.0, self.storage - self.total_storage_capacity)
    self.storage -= self.overflow

template.add_behaviours('running_behaviours', [sewer_balance])
template.dep_manager.register('constants', 'mfwsi.utils.constants')

SewerSystem = ModuleBuilder.build(template, is_temp=False)

# =========================================================================
# 2. Demonstration
# =========================================================================
if __name__ == "__main__":
    print("Building SewerSystem module...")

    # Case 1: Normal Flow (No overflow, leakage active)
    sewer_a = SewerSystem(
        name='SewerA', t=datetime(2024, 1, 1), delta_t=3600,
        storage=0.0, inflow=100.0,
        total_storage_capacity=1000.0,
        max_outflow_rate=43200.0,  # 1800 m3/h
        leakage_fraction=0.1,
    )
    sewer_a.sewer_balance()

    # Expected:
    #   after inflow: 100
    #   leakage = 100 * 0.1 = 10, storage = 90
    #   max_vol_out = 43200 * (3600/86400) = 1800
    #   outflow = min(1800, 90) = 90, storage = 0
    #   overflow = 0
    print("\n--- Testing Sewer: Normal Flow ---")
    print(f"Leakage: {sewer_a.leakage:.2f} m3 (Expected: 10.00)")
    print(f"Outflow: {sewer_a.outflow:.2f} m3 (Expected: 90.00)")
    print(f"Overflow: {sewer_a.overflow:.2f} m3 (Expected: 0.00)")
    print(f"Storage: {sewer_a.storage:.2f} m3 (Expected: 0.00)")

    # Case 2: Overflow triggered (Huge inflow exceeding capacity)
    sewer_b = SewerSystem(
        name='SewerB', t=datetime(2024, 1, 1), delta_t=3600,
        storage=900.0, inflow=500.0,
        total_storage_capacity=1000.0,
        max_outflow_rate=4320.0,  # 180 m3/h (Limited outflow)
        leakage_fraction=0.0,
    )
    sewer_b.sewer_balance()

    # Expected:
    #   after inflow: 900 + 500 = 1400
    #   leakage = 0
    #   max_vol_out = 4320 * (3600/86400) = 180
    #   outflow = 180, storage = 1220
    #   overflow = max(0, 1220 - 1000) = 220, storage = 1000
    print("\n--- Testing Sewer: Overflow Triggered ---")
    print(f"Outflow: {sewer_b.outflow:.2f} m3 (Expected: 180.00)")
    print(f"Overflow: {sewer_b.overflow:.2f} m3 (Expected: 220.00)")
    print(f"Storage: {sewer_b.storage:.2f} m3 (Expected: 1000.00)")