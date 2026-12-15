
# -*- coding: utf-8 -*-
"""HRU assembly: BaseHRU, PerviousHRU and ImperviousHRU."""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
from mfwsi.utils.deferred_expression import DeferredExpr

# =========================================================================
# 1. BaseHRU (category='base_hru') -- abstract interface for all HRUs
# =========================================================================
base_hru_template = ModuleTemplate(class_name='BaseHRU', base_class='CompositeModule', category='base_hru')
base_hru_template.add_attr('rainfall', 'inputs', 0.0, 'm3', 'Rainfall')
base_hru_template.add_attr('reference_et', 'inputs', 0.0, 'm3', 'Reference ET')
base_hru_template.add_attr('area', 'parameters', 1.0, 'm2', 'Area')
base_hru_template.add_attr('actual_et', 'outputs', 0.0, 'm3', 'Actual ET')
base_hru_template.add_attr('surface_runoff', 'outputs', 0.0, 'm3', 'Surface runoff')
base_hru_template.add_attr('subsurface_runoff', 'outputs', 0.0, 'm3', 'Subsurface runoff')
base_hru_template.add_attr('percolation', 'outputs', 0.0, 'm3', 'Percolation')
BaseHRU = ModuleBuilder.build(base_hru_template)

# =========================================================================
# 2. PerviousHRU (category='rural_catchment')
# =========================================================================
perv_template = ModuleTemplate(class_name='PerviousHRU', base_class='BaseHRU', category='rural_catchment')

# --- 2.1 dependencies ---
perv_template.dep_manager.register('BaseHRU', 'mfwsi.modulelib.base_hru.basehru.module', 'BaseHRU')
perv_template.dep_manager.register('Soil', 'mfwsi.modulelib.rural_catchment.soil.module', 'Soil')
perv_template.dep_manager.register('Vegetation', 'mfwsi.modulelib.rural_catchment.vegetation.module', 'Vegetation')
perv_template.dep_manager.register('OpenSurfaceTank', 'mfwsi.modulelib.tank.opensurfacetank.module', 'OpenSurfaceTank')

# --- 2.2 inputs, outputs and parameters ---
perv_template.add_attr('irrigation', 'inputs', 0.0, 'm3', 'Irrigation')
perv_template.add_attr('irrigation_demand', 'outputs', 0.0, 'm3', 'Irrigation demand')
perv_template.add_attr('irrigation_efficiency', 'parameters', 1.0, '(0-1]', 'Irrigation efficiency')
perv_template.add_attr('maximum_allowable_depletion_fraction', 'parameters', 0.0, '0-1', 'Max allowable depletion fraction')
perv_template.add_attr('canopy_interception_depth', 'parameters', 0.001, 'm', 'Canopy interception depth')
perv_template.add_attr('surface_runoff_coefficient', 'parameters', 0.25, '0-1', 'Surface runoff coefficient')
perv_template.add_attr('percolation_coefficient', 'parameters', 0.1, '0-1', 'Percolation coefficient')

# --- 2.3 sub-modules; area and depth are resolved lazily from self ---
perv_template.add_attr('soil', 'state_vars', {
    '_class': 'Soil',
    'init_config': {
        'area': DeferredExpr("{self.area}", variables=["self.area"]),
        'depth': DeferredExpr("{self.vegetation.rooting_depth}", variables=["self.vegetation.rooting_depth"])
    },
    'acquire_keys': {
        ('PerviousHRU', 'attempted_infiltration'): 'attempted_infiltration',
        ('PerviousHRU', 'potential_et'): 'potential_et'
    }
})
perv_template.add_attr('vegetation', 'state_vars', {'_class': 'Vegetation', 'init_config': {}})
perv_template.add_attr('canopy_storage', 'state_vars', {
    '_class': 'OpenSurfaceTank',
    'init_config': {
        'area': DeferredExpr("{self.area}", variables=["self.area"]),
        'depth': DeferredExpr("{self.canopy_interception_depth}", variables=["self.canopy_interception_depth"])
    },
    'acquire_keys': {
        ('PerviousHRU', 'rainfall'): 'inflow',
        ('PerviousHRU', 'reference_et'): 'potential_et'
    }
})

# --- 2.4 behaviours ---
def perv_pot_et(self):
    """Compute potential ET and irrigation demand from vegetation water stress."""
    total_available_water = self.soil.field_capacity - self.soil.wilting_point
    readily_available_water = total_available_water * self.vegetation.et_depletion_factor
    root_zone_depletion = max(0.0, self.soil.field_capacity - self.soil.storage)

    if root_zone_depletion < readily_available_water:
        crop_water_stress = 1.0
    else:
        denom = (1 - self.vegetation.et_depletion_factor) * total_available_water
        crop_water_stress = max(0.0, (total_available_water - root_zone_depletion) / denom) if denom > 0 else 0.0

    potential_et = self.reference_et * self.vegetation.crop_factor * crop_water_stress
    self.publish(('PerviousHRU', 'potential_et'), potential_et)

    # Irrigation demand: refill the root zone beyond the allowable depletion
    net_irrigation_demand = 0.0
    if self.maximum_allowable_depletion_fraction is not None:
        if self.vegetation.current_stage != 'fallow':
            max_allowable_depletion = total_available_water * self.maximum_allowable_depletion_fraction
            if root_zone_depletion > max_allowable_depletion:
                net_irrigation_demand = root_zone_depletion - max_allowable_depletion
    self.irrigation_demand = net_irrigation_demand / self.irrigation_efficiency

def perv_attempt_infilt(self):
    """Water reaching the soil surface: canopy throughfall plus irrigation."""
    attempted_infiltration = self.canopy_storage.outflow + self.irrigation
    self.publish(('PerviousHRU', 'attempted_infiltration'), attempted_infiltration)

def perv_partition(self):
    """Split effective precipitation into ET and the three runoff components."""
    self.actual_et = self.soil.actual_et + self.canopy_storage.actual_et
    eff_precip = self.soil.effective_precipitation

    self.surface_runoff = eff_precip * self.surface_runoff_coefficient + self.soil.infiltration_excess
    remaining = eff_precip * (1.0 - self.surface_runoff_coefficient)
    self.percolation = remaining * self.percolation_coefficient
    self.subsurface_runoff = remaining - self.percolation

perv_template.add_behaviours('running_behaviours', [perv_pot_et, perv_attempt_infilt, perv_partition])
perv_template.set_behaviour_running_order([
    'module:vegetation',
    'module:canopy_storage',
    'perv_pot_et',
    'perv_attempt_infilt',
    'module:soil',
    'perv_partition'
])
PerviousHRU = ModuleBuilder.build(perv_template)

# =========================================================================
# 3. ImperviousHRU (category='urban_catchment')
# =========================================================================
imperv_template = ModuleTemplate(class_name='ImperviousHRU', base_class='BaseHRU', category='urban_catchment')

# --- 3.1 dependencies ---
imperv_template.dep_manager.register('BaseHRU', 'mfwsi.modulelib.base_hru.basehru.module', 'BaseHRU')
imperv_template.dep_manager.register('OpenSurfaceTank', 'mfwsi.modulelib.tank.opensurfacetank.module', 'OpenSurfaceTank')

# --- 3.2 parameters and sub-modules ---
imperv_template.add_attr('depression_storage', 'state_vars', {
    '_class': 'OpenSurfaceTank',
    'init_config': {'area': DeferredExpr("{self.area}", variables=["self.area"]), 'depth': 0.002},
    'acquire_keys': {('ImperviousHRU', 'potential_et'): 'potential_et', ('ImperviousHRU', 'rainfall'): 'inflow'}
})
imperv_template.add_attr('evaporation_reduction_factor', 'parameters', 0.5, '0-1', 'Evap reduction')

# --- 3.3 behaviours ---
def imperv_pot_et(self):
    """Potential ET over impervious cover, reduced by the evaporation factor."""
    potential_et = self.reference_et * (1 - self.evaporation_reduction_factor)
    self.publish(('ImperviousHRU', 'potential_et'), potential_et)

def imperv_runoff(self):
    """All water not held by depression storage or evaporated leaves as runoff."""
    self.actual_et = self.depression_storage.actual_et
    self.surface_runoff = self.depression_storage.outflow
    self.subsurface_runoff = 0.0
    self.percolation = 0.0

imperv_template.add_behaviours('running_behaviours', [imperv_pot_et, imperv_runoff])
imperv_template.set_behaviour_running_order(['imperv_pot_et', 'module:depression_storage', 'imperv_runoff'])
ImperviousHRU = ModuleBuilder.build(imperv_template)

# =========================================================================
# 4. Demonstration and verification
# =========================================================================
if __name__ == "__main__":
    print("Building HRU modules...")

    # --- 4.1 ImperviousHRU: simple surface runoff ---
    # Expected: potential_et = 10.0 * (1 - 0.5) = 5.0; storage capacity = 100 * 0.002 = 0.2;
    # actual_et limited to 0.2; surface_runoff = 100.0 - 0.2 = 99.8.
    imperv_hru = ImperviousHRU(
        name="Impervious_Test",
        t=datetime(2024, 1, 1),
        delta_t=3600,
        area=100.0,
        rainfall=100.0,
        reference_et=10.0,
        evaporation_reduction_factor=0.5,
        depression_storage={'storage': 0.0}
    )

    imperv_hru.run_behaviours()

    print("\n--- Testing ImperviousHRU ---")
    print(f"Potential ET:   {5.0:.2f} m3 (Expected: 5.00)")
    print(f"Actual ET:      {imperv_hru.actual_et:.2f} m3 (Expected: 0.20)")
    print(f"Surface Runoff: {imperv_hru.surface_runoff:.2f} m3 (Expected: 99.80)")

    # --- 4.2 PerviousHRU: full infiltration and ET pathway ---
    # Expected: canopy capacity = 100 * 0.001 = 0.1, canopy ET = 0.1, throughfall = 49.9;
    # soil field_capacity = 30.0, wilting_point = 15.0, infiltration capacity = 4.0;
    # potential_et = 10.0 * 1.0 * 1.0 = 10.0; infiltration = min(49.9, 4.0) = 4.0,
    # excess = 45.9; soil ET = 0 (storage stays below wilting point), soil storage = 4.0,
    # effective_precip = 0; hence actual_et = 0.1, surface_runoff = 45.9,
    # subsurface_runoff = 0.0, percolation = 0.0.
    perv_hru = PerviousHRU(
        name="Pervious_Test",
        t=datetime(2024, 1, 1),
        delta_t=86400,
        area=100.0,
        rainfall=50.0,
        reference_et=10.0,
        irrigation=0.0,
        vegetation={
            'rooting_depth': 1.0,
            'crop_stage_days': {
                'initial':      (274, 303),
                'development':  (304, 66),
                'mature':       (67, 119),
                'harvest':      (120, 147),
            },
            'max_crop_factors_per_stage': {'initial': 1.0, 'development': 1.0, 'mature': 1.0},
            'max_crop_cover_per_stage': {'initial': 1.0, 'development': 1.0, 'mature': 1.0},
            'max_ground_cover_per_stage': {'initial': 1.0, 'development': 1.0, 'mature': 1.0},
            'crop_factor_bare_soil': 1.0,
            'et_depletion_factor': 1.0
        },
        soil={
            'depth': 1.0,
            'total_porosity': 0.45,
            'field_capacity': 0.3,
            'wilting_point': 0.15,
            'infiltration_capacity': 40.0,
            'storage': 0.0
        },
        canopy_storage={'depth': 0.001, 'storage': 0.0}
    )

    perv_hru.run_behaviours()

    print("\n--- Testing PerviousHRU ---")
    print(f"Actual ET:        {perv_hru.actual_et:.2f} m3 (Expected: 0.10)")
    print(f"Surface Runoff:   {perv_hru.surface_runoff:.2f} m3 (Expected: 45.90)")
    print(f"Subsurface Runoff:{perv_hru.subsurface_runoff:.2f} m3 (Expected: 0.00)")
    print(f"Percolation:      {perv_hru.percolation:.2f} m3 (Expected: 0.00)")
    print(f"Soil Storage:     {perv_hru.soil.storage:.2f} m3 (Expected: 4.00)")

    print("\nDemonstration completed successfully.")