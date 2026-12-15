# -*- coding: utf-8 -*-
"""Macro catchment aggregation: RuralHydro."""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
import mfwsi.utils.constants as constants

# =========================================================================
# RuralHydro (category='rural_catchment')
# =========================================================================
rural_template = ModuleTemplate(
    class_name='RuralHydro',
    base_class='CompositeModule',
    category='rural_catchment',
)

rural_template.add_attr('rainfall', 'inputs', 0.0, 'mm', 'Rainfall')
rural_template.add_attr('reference_et', 'inputs', 0.0, 'mm', 'Reference ET')
rural_template.add_attr('actual_et', 'outputs', 0.0, 'm3', 'Actual ET')
rural_template.add_attr('surface_runoff', 'outputs', 0.0, 'm3', 'Surface runoff')
rural_template.add_attr('subsurface_runoff', 'outputs', 0.0, 'm3', 'Subsurface runoff')
rural_template.add_attr('percolation', 'outputs', 0.0, 'm3', 'Percolation')

# --- routing tanks (leaf, share RuralHydro's board) ---
rural_template.add_attr('surface_runoff_routing_tank', 'state_vars', {
    '_class': 'RoutingTank',
    'init_config': {},
    'acquire_keys': {('RuralHydro', 'total_surface_runoff'): 'inflow'},
})
rural_template.add_attr('subsurface_runoff_routing_tank', 'state_vars', {
    '_class': 'RoutingTank',
    'init_config': {},
    'acquire_keys': {('RuralHydro', 'total_subsurface_runoff'): 'inflow'},
})
rural_template.add_attr('percolation_routing_tank', 'state_vars', {
    '_class': 'RoutingTank',
    'init_config': {},
    'acquire_keys': {('RuralHydro', 'total_percolation'): 'inflow'},
})

# --- dynamic landunits (each is a composite with its own board) ---
rural_template.add_attr('landunits', 'state_vars', {
    'family': 'rural_catchment.pervioushru',
    'default_items': [],
    'init_config_per_item': {},
    'items': [],
})


def rural_validate(self):
    """Register per-landunit acquire keys and build the running order.

    Must run *after* dynamic landunits have been resolved by
    ``_resolve_dynamic_modules``, which is guaranteed since this is an
    ``initialisation_behaviour``.
    """
    for lu in self.landunits:
        self._comm_registry.register_acquire(lu._name, {
            ('RuralHydro', 'rain_' + lu._name): 'rainfall',
            ('RuralHydro', 'et_' + lu._name): 'reference_et',
        })

    self._behaviour_running_order = (
        ['rural_prepare_climate']
        + ['module:' + lu._name for lu in self.landunits]
        + [
            'rural_aggregate',
            'module:surface_runoff_routing_tank',
            'module:subsurface_runoff_routing_tank',
            'module:percolation_routing_tank',
            'rural_update_outputs',
        ]
    )


def rural_prepare_climate(self):
    """Convert mm-scale climate drivers to m3 per landunit and publish."""
    for lu in self.landunits:
        self.publish(
            ('RuralHydro', 'rain_' + lu._name),
            lu.area * self.rainfall * constants.MM_TO_M,
        )
        self.publish(
            ('RuralHydro', 'et_' + lu._name),
            lu.area * self.reference_et * constants.MM_TO_M,
        )


def rural_aggregate(self):
    """Sum landunit outputs from the board and publish totals for the tanks."""
    total_surface = 0.0
    total_subsurface = 0.0
    total_percolation = 0.0
    for lu in self.landunits:
        total_surface += self._bulletinboard[(lu._name, 'surface_runoff')]
        total_subsurface += self._bulletinboard[(lu._name, 'subsurface_runoff')]
        total_percolation += self._bulletinboard[(lu._name, 'percolation')]

    self.publish(('RuralHydro', 'total_surface_runoff'), total_surface)
    self.publish(('RuralHydro', 'total_subsurface_runoff'), total_subsurface)
    self.publish(('RuralHydro', 'total_percolation'), total_percolation)


def rural_update_outputs(self):
    """Write aggregated ET and routed discharges to the module's own outputs."""
    self.actual_et = sum(
        self._bulletinboard[(lu._name, 'actual_et')] for lu in self.landunits
    )
    self.surface_runoff = self._bulletinboard[('surface_runoff_routing_tank', 'outflow')]
    self.subsurface_runoff = self._bulletinboard[('subsurface_runoff_routing_tank', 'outflow')]
    self.percolation = self._bulletinboard[('percolation_routing_tank', 'outflow')]


rural_template.add_behaviours('initialisation_behaviours', [rural_validate])
rural_template.add_behaviours(
    'running_behaviours',
    [rural_prepare_climate, rural_aggregate, rural_update_outputs],
)
rural_template.dep_manager.register(
    'RoutingTank', 'mfwsi.modulelib.tank.routingtank.module', 'RoutingTank'
)
rural_template.dep_manager.register('constants', 'mfwsi.utils.constants')
RuralHydro = ModuleBuilder.build(rural_template)

# =========================================================================
# Demonstration
# =========================================================================
if __name__ == "__main__":
    print("Building macro catchment modules...")

    # ---------------------------------------------------------------------
    # Demo 1: RuralHydro with two pervious landunits
    # ---------------------------------------------------------------------
    rural = RuralHydro(
        name='RuralCatchment_01',
        t=datetime(2024, 1, 1),
        delta_t=86400,
        rainfall=50.0,      # mm/day
        reference_et=10.0,  # mm/day
        landunits=[
            {
                '_class': 'PerviousHRU',
                'name': 'hill',
                'area': 15000.0,
                'soil': {
                    'field_capacity': 0.30,
                    'wilting_point': 0.15,
                    'storage': 0.0,
                    'infiltration_capacity': 40.0,
                    'total_porosity': 0.45,
                },
                'vegetation': {
                    'rooting_depth': 1.0,
                    'et_depletion_factor': 1.0,
                    'crop_stage_days': {
                        'initial': (274, 303), 'development': (304, 66),
                        'mature': (67, 119), 'harvest': (120, 147),
                    },
                },
            },
            {
                '_class': 'PerviousHRU',
                'name': 'valley',
                'area': 10000.0,
                'soil': {
                    'field_capacity': 0.28,
                    'wilting_point': 0.08,
                    'storage': 0.0,
                    'infiltration_capacity': 40.0,
                    'total_porosity': 0.45,
                },
                'vegetation': {
                    'rooting_depth': 1.0,
                    'et_depletion_factor': 1.0,
                    'crop_stage_days': {
                        'initial': (121, 140), 'development': (141, 228),
                        'mature': (229, 258), 'harvest': (259, 259),
                    },
                },
            },
        ],
    )

    rural.run_behaviours()

    # Expected physical derivation:
    #
    # hill (area=15000 m2):
    #   rainfall   = 15000 * 50 * 0.001 = 750 m3
    #   canopy cap = 15000 * 0.001 = 15 m3 → outflow = 750 - 15 = 735 m3
    #   canopy ET  = min(150, 15) = 15 m3
    #   soil: TAW = 4500-2250 = 2250; DR = 4500; DR >= TAW → stress = 0 → PET = 0
    #   attempted_infiltration = 735 m3
    #   infiltration_cap = 40 * 0.001 * 15000 = 600 m3 → actual = 600, excess = 135
    #   storage_before = 0 → below wilting_point → actual_et = 0, storage = 600
    #   surface_runoff = 0*0.25 + 135 = 135 m3
    #
    # valley (area=10000 m2):
    #   rainfall   = 10000 * 50 * 0.001 = 500 m3
    #   canopy cap = 10 m3 → outflow = 490 m3, canopy ET = 10 m3
    #   soil: TAW = 2000, DR = 2800 >= TAW → stress = 0 → PET = 0
    #   infiltration_cap = 40 * 0.001 * 10000 = 400 m3 → actual = 400, excess = 90
    #   storage_before = 0 < wilting_point(800) → actual_et = 0, storage = 400
    #   surface_runoff = 0 + 90 = 90 m3
    #
    # aggregate:
    #   total_surface_runoff    = 135 + 90 = 225 m3
    #   total_subsurface_runoff = 0 m3
    #   total_percolation       = 0 m3
    #
    # outputs (assuming RoutingTank is passthrough, i.e. outflow == inflow):
    #   actual_et        = 15 + 10 = 25 m3
    #   surface_runoff   = 225 m3
    #   subsurface_runoff= 0 m3
    #   percolation      = 0 m3

    print("\n--- Testing RuralHydro ---")
    print(f"Total surface runoff:    "
          f"{rural._bulletinboard[('RuralHydro', 'total_surface_runoff')]:.2f} m3 "
          f"(Expected: 225.00)")
    print(f"Total subsurface runoff: "
          f"{rural._bulletinboard[('RuralHydro', 'total_subsurface_runoff')]:.2f} m3 "
          f"(Expected: 0.00)")
    print(f"Total percolation:       "
          f"{rural._bulletinboard[('RuralHydro', 'total_percolation')]:.2f} m3 "
          f"(Expected: 0.00)")
    print(f"Actual ET:               {rural.actual_et:.2f} m3 (Expected: 25.00)")
    print(f"Surface runoff (routed): {rural.surface_runoff:.2f} m3 "
          f"(Expected: 225.00 if RoutingTank is passthrough)")
