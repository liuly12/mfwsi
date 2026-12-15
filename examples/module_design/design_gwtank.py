# -*- coding: utf-8 -*-
"""Groundwater Tank module design with variable and fixed head boundaries."""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder

# =========================================================================
# 1. GroundwaterTank (Variable Head)
# =========================================================================
template = ModuleTemplate(
    class_name='GroundwaterTank', 
    base_class='Module', 
    category='groundwater'
)

# ========== State Variables ==========
template.add_attr('storage', 'state_vars', 0.0, 'm3', 'Groundwater storage volume')
template.add_attr('head', 'state_vars', 0.0, 'm', 'Groundwater head above sea level')

# ========== Inputs ==========
template.add_attr('recharge', 'inputs', {}, 'm3', 'Recharge from land units (dict: land_name -> volume)')
template.add_attr('well_fluxes', 'inputs', {}, 'm3', 'Well abstraction/injection fluxes (dict: well_name -> volume)')
template.add_attr('external_heads', 'inputs', {'gw': {}, 'surface_wb': {}, 'pipe': {}}, 'm', 'External boundary heads (dict)')
template.add_attr('external_inflows', 'inputs', {}, 'm3', 'Inflows from external boundaries (dict)')

# ========== Outputs ==========
template.add_attr('external_inflow_demands', 'outputs', {}, 'm3', 'Inflow demands from external boundaries (dict)')
template.add_attr('external_outflows', 'outputs', {}, 'm3', 'Outflows to external boundaries (dict)')

# ========== Parameters ==========
template.add_attr('capacity', 'parameters', 1e9, 'm3', 'Maximum storage capacity')
template.add_attr('z_surface', 'parameters', 100.0, 'm', 'Average surface elevation')
template.add_attr('z_bottom', 'parameters', 0.0, 'm', 'Average aquifer bottom elevation')
template.add_attr('area', 'parameters', 100.0, 'm2', 'Area')
template.add_attr('s', 'parameters', 0.01, '-', 'Storage coefficient (specific yield or storativity)')
template.add_attr('external_conductance', 'parameters', {}, 'm2/day', 'Conductance for external boundaries (dict)')


# ==================== Behaviours ====================

def initialise(self):
    """Initialize capacity and external flux dictionaries."""
    self.storage = (self.head - self.z_bottom) * self.area * self.s
    self.capacity = (self.z_surface - self.z_bottom) * self.area * self.s

    # Initialize external flux dictionaries based on provided conductance keys
    for name in self.external_conductance.keys():
        if name not in self.external_inflows:
            self.external_inflows[name] = 0.0
        if name not in self.external_inflow_demands:
            self.external_inflow_demands[name] = 0.0
        if name not in self.external_outflows:
            self.external_outflows[name] = 0.0


def update_head(self):
    """Update groundwater head based on current storage."""
    self.head = self.storage / (self.area * self.s) + self.z_bottom


def mass_balance(self):
    """Perform mass balance, including exchanges with adjacent boundaries."""
    # Update head first based on current storage
    self.update_head()

    # 1. Interaction with adjacent GW tanks
    for gw_name, gw_head in self.external_heads.get('gw', {}).items():
        delta_h = gw_head - self.head
        cond = self.external_conductance.get(gw_name, 0.0)
        
        if delta_h < 0:
            # Flow out to neighbor GW
            flux = min(self.storage, abs(cond * delta_h))
            self.storage -= flux
            self.external_outflows[gw_name] = flux
            self.external_inflow_demands[gw_name] = 0.0
        else:
            # Neighbor GW has higher head, wait for them to push
            self.external_outflows[gw_name] = 0.0
            self.external_inflow_demands[gw_name] = 0.0

    # 2. Interaction with surface water bodies (river/lake/wetland)
    for ext_name, (ext_head, ext_datum) in self.external_heads.get('surface_wb', {}).items():
        cond = self.external_conductance.get(ext_name, 0.0)
        
        if ext_head > self.head:
            # Surface water infiltrates to GW
            delta_h = ext_head - ext_datum
            flux = cond * delta_h
            self.external_inflow_demands[ext_name] = flux
            self.external_outflows[ext_name] = 0.0
        else:
            # Baseflow from GW to surface water
            delta_h = self.head - ext_head
            flux = cond * delta_h
            taken = min(self.storage, flux)
            self.storage -= taken
            self.external_inflow_demands[ext_name] = 0.0
            self.external_outflows[ext_name] = taken

    # 3. Interaction with pipes
    for ext_name, ext_head in self.external_heads.get('pipe', {}).items():
        cond = self.external_conductance.get(ext_name, 0.0)
        delta_h = ext_head - self.head
        
        if delta_h > 0:
            # Pipe leaking into GW
            flux = cond * delta_h
            self.external_inflow_demands[ext_name] = flux
            self.external_outflows[ext_name] = 0.0
        else:
            # GW draining into pipe
            flux = cond * abs(delta_h)
            taken = min(self.storage, flux)
            self.storage -= taken
            self.external_inflow_demands[ext_name] = 0.0
            self.external_outflows[ext_name] = taken

    # 4. Receive external inflows pushed from other modules
    for ext_name, ext_inflow in self.external_inflows.items():
        self.storage += ext_inflow

    # 5. Add recharge from land units
    for land_name, recharge_vol in self.recharge.items():
        self.storage += recharge_vol

    # 6. Process well fluxes (positive = injection, negative = abstraction)
    for well_name, well_flux in self.well_fluxes.items():
        if well_flux > 0:
            self.storage += well_flux
        else:
            taken = min(self.storage, abs(well_flux))
            self.storage -= taken


template.add_behaviours('initialisation_behaviours', [initialise])
template.add_behaviours('running_behaviours', [mass_balance])
template.add_behaviours('auxiliary_behaviours', [update_head])
template.set_behaviour_running_order(['mass_balance'])

GroundwaterTank = ModuleBuilder.build(template)


# =========================================================================
# 2. GroundwaterTankExHead (Fixed Head Boundary)
# =========================================================================
exhead_template = ModuleTemplate(
    class_name='GroundwaterTankExHead', 
    base_class='GroundwaterTank', 
    category='groundwater'
)
exhead_template.dep_manager.register(
    'GroundwaterTank', 'mfwsi.modulelib.groundwater.groundwatertank.module', 'GroundwaterTank'
)

def update_head(self):
    """Override to maintain fixed head boundary condition."""
    self.storage = (self.head - self.z_bottom) * self.s * self.area

exhead_template.add_behaviours('auxiliary_behaviours', [update_head])

GroundwaterTankExHead = ModuleBuilder.build(exhead_template)


# =========================================================================
# 3. Demonstration & Verification
# =========================================================================
if __name__ == "__main__":
    print("Building GroundwaterTank modules...")

    # ---------------------------------------------------------
    # Demo 1: Variable Head GroundwaterTank
    # ---------------------------------------------------------
    print("\n--- Testing GroundwaterTank (Variable Head) ---")
    gw = GroundwaterTank(
        name="GW_Unit_1",
        t=datetime(2024, 1, 1),
        delta_t=86400,
        head=50.0,
        z_bottom=0.0,
        z_surface=100.0,
        area=10000.0,
        s=0.1,
        # External conductance setup for testing
        external_conductance={'gw_neighbor': 100.0, 'river': 50.0},
        external_heads={
            'gw': {'gw_neighbor': 45.0},     # Neighbor head is lower -> we outflow
            'surface_wb': {'river': (40.0, 0.0)}, # River head is lower -> we baseflow
            'pipe': {}
        },
        recharge={'field_A': 2000.0},
        well_fluxes={'well_1': -500.0}
    )

    # Run one timestep
    gw.run_behaviours()

    # Expected Derivation:
    # Initial Storage: (50 - 0) * 10000 * 0.1 = 50000 m3
    # 
    # 1. GW Interaction: delta_h = 45 - 50 = -5
    #    flux = min(50000, |100 * -5|) = 500 m3
    #    Storage -= 500 => 49500
    #
    # 2. Surface WB Interaction: head(50) > ext_head(40)
    #    delta_h = 50 - 40 = 10
    #    flux = 50 * 10 = 500 m3
    #    Storage -= 500 => 49000
    #
    # 3. Recharge = 2000 m3 -> Storage += 2000 => 51000
    #
    # 4. Well abstraction = -500 m3 -> Storage -= 500 => 50500
    #
    # New Head: 50500 / (10000 * 0.1) + 0 = 50.5 m
    
    print(f"Storage: {gw.storage:.2f} m3 (Expected: 50500.00)")
    print(f"Head: {gw.head:.2f} m (Expected: 50.50)")
    print(f"Outflow to GW: {gw.external_outflows['gw_neighbor']:.2f} m3 (Expected: 500.00)")
    print(f"Outflow to River: {gw.external_outflows['river']:.2f} m3 (Expected: 500.00)")


    # ---------------------------------------------------------
    # Demo 2: Fixed Head GroundwaterTank (ExHead)
    # ---------------------------------------------------------
    print("\n--- Testing GroundwaterTankExHead (Fixed Head) ---")
    gw_ex = GroundwaterTankExHead(
        name="GW_Boundary",
        t=datetime(2024, 1, 1),
        delta_t=86400,
        head=50.0,  # This head will remain fixed
        z_bottom=0.0,
        z_surface=100.0,
        area=10000.0,
        s=0.1,
        external_conductance={'gw_neighbor': 100.0},
        external_heads={
            'gw': {'gw_neighbor': 45.0},
            'surface_wb': {},
            'pipe': {}
        },
        recharge={'field_A': 2000.0},
        well_fluxes={'well_1': -500.0}
    )

    # Run one timestep
    gw_ex.run_behaviours()

    # Expected Derivation:
    # Initial Storage: (50 - 0) * 10000 * 0.1 = 50000 m3
    # 
    # 1. GW Interaction: flux = min(50000, 500) = 500 -> Storage = 49500
    # 2. Recharge = 2000 -> Storage = 51500
    # 3. Abstraction = -500 -> Storage = 51000
    # 4. Head remains fixed at 50.0
    # 5. Since ExHead forces head = 50, the storage will be reset to 50000 m3 at the next step,
    #    but here we verify the current calculation state.

    print(f"Storage: {gw_ex.storage:.2f} m3 (Expected: 51000.00)")
    print(f"Head: {gw_ex.head:.2f} m (Expected: 50.00)")

    print("\nDemonstration completed successfully.")