# -*- coding: utf-8 -*-
"""Macro catchment aggregation: UrbanHydro."""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
import mfwsi.utils.constants as constants

# =========================================================================
# UrbanHydro (category='urban_catchment')
# =========================================================================
urban_template = ModuleTemplate(
    class_name='UrbanHydro',
    base_class='CompositeModule',
    category='urban_catchment',
)

urban_template.add_attr('rainfall', 'inputs', 0.0, 'mm', 'Rainfall')
urban_template.add_attr('reference_et', 'inputs', 0.0, 'mm', 'Reference ET')
urban_template.add_attr('combined_fraction', 'parameters', 0.6, '0-1', 'Combined fraction')
urban_template.add_attr('actual_et', 'outputs', 0.0, 'm3', 'Actual ET')
urban_template.add_attr('sewage_to_wwtp', 'outputs', 0.0, 'm3', 'Sewage to WWTP')
urban_template.add_attr('cso_overflow', 'outputs', 0.0, 'm3', 'CSO overflow')
urban_template.add_attr('storm_discharge', 'outputs', 0.0, 'm3', 'Storm discharge')
urban_template.add_attr('leakage_to_gw', 'outputs', 0.0, 'm3', 'Leakage to groundwater')

# --- impervious land (composite; retains its own board) ---
urban_template.add_attr('impervious', 'state_vars', {
    '_class': 'ImperviousHRU',
    'init_config': {},
    'acquire_keys': {
        ('UrbanHydro', 'rain_imp'): 'rainfall',
        ('UrbanHydro', 'et_imp'): 'reference_et',
    },
})

# --- households and sewers (leaf; share UrbanHydro's board) ---
urban_template.add_attr('households', 'state_vars', {
    '_class': 'Households',
    'init_config': {},
})
urban_template.add_attr('combined_sewer', 'state_vars', {
    '_class': 'SewerSystem',
    'init_config': {},
    'acquire_keys': {('UrbanHydro', 'in_comb'): 'inflow'},
})
urban_template.add_attr('storm_sewer', 'state_vars', {
    '_class': 'SewerSystem',
    'init_config': {},
    'acquire_keys': {('UrbanHydro', 'in_storm'): 'inflow'},
})
urban_template.add_attr('sanitary_sewer', 'state_vars', {
    '_class': 'SewerSystem',
    'init_config': {},
    'acquire_keys': {('UrbanHydro', 'in_san'): 'inflow'},
})


def urban_prepare_climate(self):
    """Convert mm-scale climate drivers to m3 for the impervious area."""
    self.publish(
        ('UrbanHydro', 'rain_imp'),
        self.impervious.area * self.rainfall * constants.MM_TO_M,
    )
    self.publish(
        ('UrbanHydro', 'et_imp'),
        self.impervious.area * self.reference_et * constants.MM_TO_M,
    )


def urban_distribute(self):
    """Split storm runoff and household wastewater into the three sewers."""
    storm = self._bulletinboard[('impervious', 'surface_runoff')]
    waste = self._bulletinboard[('households', 'wastewater')]
    combined_storm = storm * self.combined_fraction
    combined_waste = waste * self.combined_fraction

    self.publish(('UrbanHydro', 'in_comb'), combined_storm + combined_waste)
    self.publish(('UrbanHydro', 'in_storm'), storm - combined_storm)
    self.publish(('UrbanHydro', 'in_san'), waste - combined_waste)


def urban_update_outputs(self):
    """Aggregate sewer discharges and impervious ET into the module outputs."""
    self.actual_et = self._bulletinboard[('impervious', 'actual_et')]
    
    self.sewage_to_wwtp = (
        self._bulletinboard[('combined_sewer', 'outflow')] + 
        self._bulletinboard[('sanitary_sewer', 'outflow')]
    )
    self.cso_overflow = self._bulletinboard[('combined_sewer', 'overflow')]
    self.storm_discharge = (
        self._bulletinboard[('storm_sewer', 'outflow')] + 
        self._bulletinboard[('storm_sewer', 'overflow')]
    )
    self.leakage_to_gw = (
        self._bulletinboard[('combined_sewer', 'leakage')] +
        self._bulletinboard[('storm_sewer', 'leakage')] +
        self._bulletinboard[('sanitary_sewer', 'leakage')]
    )


urban_template.add_behaviours(
    'running_behaviours',
    [urban_prepare_climate, urban_distribute, urban_update_outputs],
)
urban_template.set_behaviour_running_order([
    'urban_prepare_climate',
    'module:impervious',
    'module:households',
    'urban_distribute',
    'module:combined_sewer',
    'module:storm_sewer',
    'module:sanitary_sewer',
    'urban_update_outputs',
])
urban_template.dep_manager.register(
    'ImperviousHRU', 'mfwsi.modulelib.urban_catchment.impervioushru.module', 'ImperviousHRU'
)
urban_template.dep_manager.register(
    'Households', 'mfwsi.modulelib.urban_catchment.households.module', 'Households'
)
urban_template.dep_manager.register(
    'SewerSystem', 'mfwsi.modulelib.urban_catchment.sewersystem.module', 'SewerSystem'
)
urban_template.dep_manager.register('constants', 'mfwsi.utils.constants')
UrbanHydro = ModuleBuilder.build(urban_template)


# =========================================================================
# 3. Demonstration
# =========================================================================
if __name__ == "__main__":
    print("Building macro catchment modules...")

    # ---------------------------------------------------------------------
    # Demo: UrbanHydro with one impervious land + sewer network
    # ---------------------------------------------------------------------
    # Note: This demo assumes Households generates 0 wastewater, 
    # and all SewerSystems are pure passthrough (outflow == inflow, no overflow).
    urban = UrbanHydro(
        name='UrbanCatchment_01',
        t=datetime(2024, 1, 1),
        delta_t=3600,
        rainfall=20.0,       # mm/hour
        reference_et=2.0,    # mm/hour
        combined_fraction=0.6,
        impervious={
            'area': 5000.0,
            'evaporation_reduction_factor': 0.5,
            'depression_storage': {'storage': 0.0},
        },
    )

    urban.run_behaviours()

    # Expected physical derivation:
    #
    # 1. urban_prepare_climate:
    #    rain_imp = 5000 * 20 * 0.001 = 100.0 m3
    #    et_imp   = 5000 * 2 * 0.001 = 10.0 m3
    #
    # 2. impervious (ImperviousHRU):
    #    potential_et = 10.0 * (1 - 0.5) = 5.0 m3
    #    depression_storage capacity = 5000 * 0.002 = 10.0 m3
    #    inflow = 100.0 m3
    #    overflow = 100.0 - 10.0 = 90.0 m3 (surface_runoff)
    #    actual_et = min(5.0, 10.0) = 5.0 m3
    #
    # 3. households:
    #    wastewater = 1000 * 150 * 0.9 / 1000 * (3600 / 86400) = 5.625 m3
    #
    # 4. urban_distribute:
    #    storm = 90.0 m3
    #    waste = 5.625 m3
    #    comb_storm = 90.0 * 0.6 = 54.0 m3
    #    comb_waste = 5.625 * 0.6 = 3.375 m3
    #    in_comb    = 54.0 + 3.375 = 57.375 m3
    #    in_storm   = 90.0 - 54.0 = 36.0 m3
    #    in_san     = 5.625 - 3.375 = 2.25 m3
    #
    # 5. sewers (passthrough):
    #    combined_sewer.outflow = 57.375 m3
    #    storm_sewer.outflow    = 36.0 m3
    #    sanitary_sewer.outflow = 2.25 m3
    #
    # 6. urban_update_outputs:
    #    actual_et        = 5.00 m3
    #    sewage_to_wwtp   = 57.375 + 2.25 = 59.625 m3
    #    cso_overflow     = 0.00 m3
    #    storm_discharge  = 36.00 m3
    #    leakage_to_gw    = 0.00 m3

    print("\n--- Testing UrbanHydro ---")
    print(f"Rainfall to impervious:  "
          f"{urban._bulletinboard[('UrbanHydro', 'rain_imp')]:.2f} m3 (Expected: 100.00)")
    print(f"Actual ET:               {urban.actual_et:.2f} m3 (Expected: 5.00)")
    print(f"Sewage to WWTP:          {urban.sewage_to_wwtp:.2f} m3 (Expected: 59.62)")
    print(f"CSO overflow:            {urban.cso_overflow:.2f} m3 (Expected: 0.00)")
    print(f"Storm discharge:         {urban.storm_discharge:.2f} m3 (Expected: 36.00)")
    print(f"Leakage to groundwater:  {urban.leakage_to_gw:.2f} m3 (Expected: 0.00)")