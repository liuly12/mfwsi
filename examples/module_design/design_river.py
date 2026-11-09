# -*- coding: utf-8 -*-
"""River Muskingum Routing Module Design."""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder

# =========================================================================
# RiverMuskingum Module
# =========================================================================
template = ModuleTemplate(
    class_name='RiverMuskingum', 
    base_class='Module', 
    category='river'
)

# ========== Water State ==========
template.add_attr('storage', 'state_vars', 0.0, 'm3', 'River reach storage volume')

# ========== Water Inputs ==========
template.add_attr('inflow', 'inputs', 0.0, 'm3', 'Upstream inflow volume')
template.add_attr('attempted_seepage', 'inputs', 0.0, 'm3', 'Attempted seepage to groundwater')

# ========== Channel Geometry Parameters ==========
template.add_attr('length', 'parameters', 1000.0, 'm', 'Reach length')
template.add_attr('bottom_width', 'parameters', 5.0, 'm', 'Bottom width')
template.add_attr('side_slope', 'parameters', 1.0, '-', 'Side slope (horizontal/vertical, 0 for rectangular)')
template.add_attr('channel_depth', 'parameters', 3.0, 'm', 'Channel depth (for floodplain, currently inactive)')
template.add_attr('mannning_n', 'parameters', 0.03, '-', 'Manning roughness coefficient')
template.add_attr('slope', 'parameters', 0.001, '-', 'Bed slope')

# ========== Channel State Parameters ==========
template.add_attr('datum', 'parameters', 0.0, 'm', 'Average bed elevation')
template.add_attr('depth', 'parameters', 0.0, 'm', 'Water depth')
template.add_attr('top_width', 'parameters', 0.0, 'm', 'Top width')
template.add_attr('area', 'parameters', 0.0, 'm2', 'Cross-sectional area')
template.add_attr('wetted_perimeter', 'parameters', 0.0, 'm', 'Wetted perimeter')
template.add_attr('hydraulic_radius', 'parameters', 0.0, 'm', 'Hydraulic radius')
template.add_attr('channel_velocity', 'parameters', 0.0, 'm/s', 'Cross-sectional average velocity')

# ========== Muskingum Parameters ==========
template.add_attr('K', 'parameters', None, 's', 'Storage constant (estimated by Manning if None)')
template.add_attr('x', 'parameters', 0.2, '-', 'Weighting factor (0 to 0.5)')
template.add_attr('prev_inflow_vol', 'parameters', 0.0, 'm3', 'Previous timestep inflow volume')
template.add_attr('prev_outflow_vol', 'parameters', 0.0, 'm3', 'Previous timestep outflow volume')

# ========== Loss Parameters ==========
template.add_attr('bed_conductivity', 'parameters', 0.0, 'm/s', 'Bed hydraulic conductivity (0 for no seepage)')
template.add_attr('pet', 'inputs', 0.0, 'm/s', 'Potential evapotranspiration rate')

# ========== Water Outputs ==========
template.add_attr('outflow', 'outputs', 0.0, 'm3', 'Downstream outflow volume')
template.add_attr('evap_loss', 'outputs', 0.0, 'm3', 'Evaporation loss volume')
template.add_attr('seepage_loss', 'outputs', 0.0, 'm3', 'Seepage loss volume')


# ==================== Auxiliary Behaviours ====================

def calc_geometry(self):
    """Calculate channel hydraulic geometry based on current storage (trapezoidal cross-section)."""
    b = self.bottom_width
    z = self.side_slope
    L = self.length

    if self.storage <= 0:
        self.depth = 0.0
        self.area = 0.0
        self.top_width = b
        self.wetted_perimeter = b
        self.hydraulic_radius = 0.0
        return

    if z == 0:
        # Rectangular cross-section: V = b * y * L => y = V / (b * L)
        self.depth = self.storage / (b * L)
        self.area = b * self.depth
        self.top_width = b
        self.wetted_perimeter = b + 2 * self.depth
    else:
        # Trapezoidal cross-section: V = (b + z*y) * y * L
        # Solve quadratic equation: z*L*y^2 + b*L*y - V = 0
        a_coef = z * L
        b_coef = b * L
        c_coef = -self.storage
        discriminant = b_coef**2 - 4 * a_coef * c_coef
        self.depth = (-b_coef + discriminant**0.5) / (2 * a_coef)
        self.area = (b + z * self.depth) * self.depth
        self.top_width = b + 2 * z * self.depth
        self.wetted_perimeter = b + 2 * self.depth * (1 + z**2)**0.5

    self.hydraulic_radius = self.area / self.wetted_perimeter if self.wetted_perimeter > 0 else 0.0


def estimate_K(self):
    """Estimate storage constant K (flood wave travel time) using Manning's equation."""
    self.calc_geometry()
    if self.hydraulic_radius <= 0:
        self.K = self.delta_t  # Fallback to timestep when dry
    else:
        velocity = (1 / self.mannning_n) * (self.hydraulic_radius ** (2/3)) * (self.slope ** 0.5)
        if velocity <= 0:
            self.K = self.delta_t
        else:
            self.K = self.length / velocity


def muskingum_coefficients(self, K, x, dt):
    """Calculate Muskingum coefficients C0, C1, C2."""
    denominator = K - K * x + 0.5 * dt
    C0 = (-K * x + 0.5 * dt) / denominator
    C1 = (K * x + 0.5 * dt) / denominator
    C2 = (K - K * x - 0.5 * dt) / denominator
    return C0, C1, C2


# ==================== Core Behaviour ====================

def river_muskingum_routing(self):
    """River flood routing using the Muskingum method with evaporation and seepage losses."""
    # 1. Mix inflow into storage
    self.storage += self.inflow

    # 2. Calculate seepage loss
    self.seepage_loss = min(self.attempted_seepage, self.storage)
    if self.attempted_seepage > self.storage:
        print(f"Warning: River {self._name} attempted seepage {self.attempted_seepage:.2f} m3 exceeds storage {self.storage:.2f} m3. Limited to available storage.")
    self.storage -= self.seepage_loss

    # 3. Calculate evaporation loss
    self.calc_geometry()
    surface_area = self.top_width * self.length
    evap_volume = self.pet * surface_area * self.delta_t
    evap_volume = min(evap_volume, self.storage * 0.5)  # Cap evaporation at 50% of storage
    
    self.evap_loss = evap_volume
    self.storage -= self.evap_loss

    # 4. Determine Muskingum parameters
    self.estimate_K()
    x_val = max(0.0, min(0.5, self.x))  # Clamp x to [0, 0.5]

    # 5. Sub-timestep routing (to ensure numerical stability)
    if self.K <= 0 or self.K < self.delta_t * 0.1:
        # K is too small, degrade to simple outflow (all storage becomes outflow)
        total_outflow = self.storage
        self.outflow = total_outflow
        self.storage = 0.0
        self.prev_inflow_vol = self.inflow
        self.prev_outflow_vol = total_outflow
    else:
        # Calculate number of sub-timesteps
        n_sub = max(1, int(self.delta_t / self.K) + 1)
        sub_dt = self.delta_t / n_sub
        sub_inflow_vol = self.inflow / n_sub

        C0, C1, C2 = self.muskingum_coefficients(self.K, x_val, sub_dt)

        I1 = self.prev_inflow_vol
        Q1 = self.prev_outflow_vol
        total_outflow = 0.0

        for _ in range(n_sub):
            I2 = sub_inflow_vol
            Q2 = C0 * I2 + C1 * I1 + C2 * Q1
            Q2 = max(0.0, Q2)
            total_outflow += Q2
            I1 = I2
            Q1 = Q2

        # Limit outflow to available storage
        total_outflow = min(total_outflow, self.storage)

        # 6. Remove outflow from storage
        self.outflow = total_outflow
        self.storage -= total_outflow

        # 7. Update Muskingum state variables
        self.prev_inflow_vol = self.inflow
        self.prev_outflow_vol = total_outflow

    # 8. Update diagnostic outputs
    self.calc_geometry()
    if self.depth > 0 and self.K is not None and self.K > 0:
        self.channel_velocity = self.length / self.K if isinstance(self.K, (int, float)) else 0.0
    else:
        self.channel_velocity = 0.0


# ==================== Register Behaviours ====================

template.add_behaviours('auxiliary_behaviours', [calc_geometry, estimate_K, muskingum_coefficients])
template.add_behaviours('running_behaviours', [river_muskingum_routing])
template.set_behaviour_running_order(['river_muskingum_routing'])

# =========================================================================
# Build Module
# =========================================================================
print("Building RiverMuskingum module...")
RiverMuskingum = ModuleBuilder.build(template)


# =========================================================================
# Demonstration & Verification
# =========================================================================
if __name__ == "__main__":
    print("\n--- Testing RiverMuskingum ---")
    
    # Initialize the module
    river = RiverMuskingum(
        name="River_Reach_1",
        t=datetime(2024, 1, 1),
        delta_t=3600.0,         # 1 hour timestep
        inflow=1000.0,          # 1000 m3 inflow
        storage=500.0,          # Initial 500 m3 in storage
        attempted_seepage=50.0, # 50 m3 seepage
        pet=0.0,                # No evaporation for this test
        length=1000.0,
        bottom_width=5.0,
        side_slope=1.0,
        x=0.2,
        prev_inflow_vol=900.0,
        prev_outflow_vol=800.0
    )

    # Run one timestep
    river.run_behaviours()

    # Physical derivation for expected outputs (assuming no evaporation):
    # Storage before routing = 500 (init) + 1000 (inflow) - 50 (seepage) = 1450 m3
    # The Muskingum routing will calculate the outflow based on K, x, dt, and previous flows.
    
    # Expected Physical Derivation (Theoretical Values):
    #
    # 1. Mix Inflow & Seepage:
    #    Storage before routing = 500 (init) + 1000 (inflow) = 1500 m3
    #    Seepage = 50 m3 -> Storage = 1450 m3
    #
    # 2. Geometry:
    #    depth ≈ 0.27489 m, area ≈ 1.45 m2, R ≈ 0.25097 m
    #
    # 3. Manning's K:
    #    velocity ≈ 0.41945 m/s -> K ≈ 2384.1 seconds
    #
    # 4. Muskingum Sub-stepping:
    #    Since K < delta_t (3600), n_sub = 2, sub_dt = 1800 s
    #    C0 ≈ 0.15074, C1 ≈ 0.49044, C2 ≈ 0.35882
    #
    # 5. Routing Calculation:
    #    Sub-step 1: Q1 ≈ 803.82 m3
    #    Sub-step 2: Q2 ≈ 609.02 m3
    #    Total Outflow ≈ 1412.84 m3
    #
    # 6. Final Storage:
    #    Remaining = 1450 - 1412.84 = 37.16 m3
    #    (Note: A difference of <0.05 m3 is expected due to float precision in Python)

    print("\n--- Outputs ---")
    print(f"Seepage Loss:     {river.seepage_loss:.2f} m3 (Expected: 50.00)")
    print(f"Evaporation Loss: {river.evap_loss:.2f} m3 (Expected: 0.00)")
    print(f"Outflow:          {river.outflow:.2f} m3 (Expected: ~1412.84)")
    print(f"Remaining Storage:{river.storage:.2f} m3 (Expected: ~37.16)")
    
    # Mass Balance Check
    total_input = 500.0 + river.inflow
    total_output = river.outflow + river.seepage_loss + river.evap_loss + river.storage
    balance_error = abs(total_input - total_output)
    
    print(f"\nMass Balance Error: {balance_error:.10f} m3 (Should be strictly 0.0)")
    
    if balance_error < 1e-6:
        print("Mass balance is strictly conserved!")