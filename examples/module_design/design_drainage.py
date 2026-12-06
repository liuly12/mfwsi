# -*- coding: utf-8 -*-
"""
SewerSystem/WWTP Module Design Script with demonstration.
"""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
import mfwsi.utils.constants as constants

# =========================================================================
# 1. SewerSystem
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
# 2. WWTP
# =========================================================================
# --- WWTP Module ---
wwtp_template = ModuleTemplate(
    class_name='WWTP', 
    base_class='Module', 
    category='urban_catchment'
)

# ===== 状态变量 =====
wwtp_template.add_attr('storage', 'state_vars', 0.0, 'm3', 'Current treatment pool storage')
wwtp_template.add_attr('storm_tank', 'state_vars', 0.0, 'm3', 'Storm tank storage')

# ===== 输入 =====
wwtp_template.add_attr('inflow', 'inputs', 0.0, 'm3', 'Inflow from sewer network')

# ===== 参数 =====
wwtp_template.add_attr('treatment_capacity', 'parameters', 86400.0, 'm3/day', 'Max treatment capacity')
wwtp_template.add_attr('storm_tank_capacity', 'parameters', 10000.0, 'm3', 'Max storm tank capacity')
wwtp_template.add_attr('bypass_fraction', 'parameters', 0.0, '0-1', 'Bypass fraction (currently unused)')

# ===== 输出 =====
wwtp_template.add_attr('treated_effluent', 'outputs', 0.0, 'm3', 'Treated effluent to river')
wwtp_template.add_attr('bypass', 'outputs', 0.0, 'm3', 'Bypassed untreated effluent to river')

def wwtp_process(self):
    """WWTP treatment process with storm tank storage."""
    eps = 1e-6  # Replaces constants.FLOAT_ACCURACY
    
    # ===== 1. Mix inflow =====
    self.storage += self.inflow
    
    # ===== 2. Prioritize reclaiming water from storm tank =====
    if self.storm_tank > eps:
        remaining_capacity = self.treatment_capacity - self.storage
        if remaining_capacity > 0:
            reclaim = min(remaining_capacity, self.storm_tank)
            self.storm_tank -= reclaim
            self.storage += reclaim
            
    # ===== 3. Treat water =====
    treatable = min(self.treatment_capacity, self.storage)
    self.treated_effluent = treatable
    self.storage -= treatable
    
    # ===== 4. Store excess in storm tank =====
    if self.storage > eps:
        remaining = self.storage
        storm_space = self.storm_tank_capacity - self.storm_tank
        
        if remaining <= storm_space:
            # Enough space, store all
            self.storm_tank += remaining
            self.storage = 0.0
        else:
            # Tank full, fill it up and bypass the rest
            if storm_space > 0:
                self.storm_tank += storm_space
                self.storage -= storm_space
            
            still_remaining = self.storage
            if still_remaining > eps:
                self.bypass = still_remaining
                self.storage = 0.0

wwtp_template.add_behaviours('running_behaviours', [wwtp_process])
WWTP = ModuleBuilder.build(wwtp_template, is_temp=False)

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
    
    # ---------------------------------------------------------
    # Demo 2: WWTP (Treatment & Storm Tank & Bypass)
    # ---------------------------------------------------------
    print("\n--- Testing WWTP ---")
    
    # Case 1: Normal flow, within capacity
    wwtp_a = WWTP(
        name='WWTP_A', t=datetime(2024, 1, 1), delta_t=86400, # 1 day
        inflow=50000.0, # 50,000 m3 inflow
        treatment_capacity=86400.0, # Can treat 86,400
        storm_tank_capacity=10000.0,
        storm_tank=0.0
    )
    wwtp_a.run_behaviours()
    
    # Expected: All 50,000 treated, no storm tank used, no bypass
    print(f"  [Normal] Treated: {wwtp_a.treated_effluent:.2f} (Exp: 50000.00)")
    print(f"  [Normal] Bypass:  {wwtp_a.bypass:.2f} (Exp: 0.00)")
    print(f"  [Normal] StormTank: {wwtp_a.storm_tank:.2f} (Exp: 0.00)")

    # Case 2: High flow, storm tank fills up and triggers bypass
    wwtp_b = WWTP(
        name='WWTP_B', t=datetime(2024, 1, 1), delta_t=86400,
        inflow=120000.0, # 120,000 m3 inflow
        treatment_capacity=86400.0, # Only 86,400 can be treated
        storm_tank_capacity=10000.0, # Max 10,000 can be stored
        storm_tank=5000.0 # Already has 5,000 stored from yesterday
    )
    wwtp_b.run_behaviours()
    
    # Expected:
    # - Priority reclaim: tank has 5000, storage has 0. Reclaims 5000.
    # - Total to treat = 120,000 + 5000 = 125,000
    # - Treats 86,400, remaining = 38,600
    # - Storm tank space = 10,000 - 0 = 10,000
    # - Stores 10,000, remaining = 28,600 -> goes to bypass
    print(f"  [Bypass] Treated: {wwtp_b.treated_effluent:.2f} (Exp: 86400.00)")
    print(f"  [Bypass] Bypass:  {wwtp_b.bypass:.2f} (Exp: 28600.00)")
    print(f"  [Bypass] StormTank: {wwtp_b.storm_tank:.2f} (Exp: 10000.00)")

    print("\nDemonstration completed successfully.")