# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: RuralHydro

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.composite_module import CompositeModule as CompositeModule
from mfwsi.modulelib.tank.routingtank.module import RoutingTank as RoutingTank

class RuralHydro(CompositeModule):
    """Auto-generated module: RuralHydro"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- INPUTS ---
        self.rainfall = kwargs.get('rainfall', 0.0)
        self.reference_et = kwargs.get('reference_et', 0.0)
        self._attr_types['inputs'].extend(['rainfall', 'reference_et'])

        # --- OUTPUTS ---
        self.actual_et = kwargs.get('actual_et', 0.0)
        self.surface_runoff = kwargs.get('surface_runoff', 0.0)
        self.subsurface_runoff = kwargs.get('subsurface_runoff', 0.0)
        self.percolation = kwargs.get('percolation', 0.0)
        self._attr_types['outputs'].extend(['actual_et', 'surface_runoff', 'subsurface_runoff', 'percolation'])

        # --- STATE_VARS ---
        _sub_cfg_surface_runoff_routing_tank = {'_class': 'RoutingTank', 'init_config': {}, 'acquire_keys': {('RuralHydro', 'total_surface_runoff'): 'inflow'}}
        _override_surface_runoff_routing_tank = kwargs.get('surface_runoff_routing_tank', {})
        if isinstance(_override_surface_runoff_routing_tank, dict):
            _sub_cfg_surface_runoff_routing_tank['init_config'] = deep_merge_configs(
                _sub_cfg_surface_runoff_routing_tank.get('init_config', {}), _override_surface_runoff_routing_tank
            )
        self._pending_module_configs['surface_runoff_routing_tank'] = _sub_cfg_surface_runoff_routing_tank
        setattr(self, 'surface_runoff_routing_tank', None)
        _sub_cfg_subsurface_runoff_routing_tank = {'_class': 'RoutingTank', 'init_config': {}, 'acquire_keys': {('RuralHydro', 'total_subsurface_runoff'): 'inflow'}}
        _override_subsurface_runoff_routing_tank = kwargs.get('subsurface_runoff_routing_tank', {})
        if isinstance(_override_subsurface_runoff_routing_tank, dict):
            _sub_cfg_subsurface_runoff_routing_tank['init_config'] = deep_merge_configs(
                _sub_cfg_subsurface_runoff_routing_tank.get('init_config', {}), _override_subsurface_runoff_routing_tank
            )
        self._pending_module_configs['subsurface_runoff_routing_tank'] = _sub_cfg_subsurface_runoff_routing_tank
        setattr(self, 'subsurface_runoff_routing_tank', None)
        _sub_cfg_percolation_routing_tank = {'_class': 'RoutingTank', 'init_config': {}, 'acquire_keys': {('RuralHydro', 'total_percolation'): 'inflow'}}
        _override_percolation_routing_tank = kwargs.get('percolation_routing_tank', {})
        if isinstance(_override_percolation_routing_tank, dict):
            _sub_cfg_percolation_routing_tank['init_config'] = deep_merge_configs(
                _sub_cfg_percolation_routing_tank.get('init_config', {}), _override_percolation_routing_tank
            )
        self._pending_module_configs['percolation_routing_tank'] = _sub_cfg_percolation_routing_tank
        setattr(self, 'percolation_routing_tank', None)
        _dyn_cfg_landunits = {'family': 'rural_catchment.pervioushru', 'default_items': [], 'init_config_per_item': {}, 'items': []}
        _dyn_cfg_landunits['items'] = kwargs.get('landunits', [])
        self._dynamic_configs['landunits'] = _dyn_cfg_landunits
        setattr(self, 'landunits', [])
        self._attr_types['state_vars'].extend(['surface_runoff_routing_tank', 'subsurface_runoff_routing_tank', 'percolation_routing_tank', 'landunits'])

        # --- Register Behaviours ---
        for name in ['rural_validate']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['rural_prepare_climate', 'rural_aggregate', 'rural_update_outputs']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

        # --- Execute Initialisation Behaviours ---
        self.rural_validate()

    # --- INITIALISATION_BEHAVIOURS ---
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

    # --- RUNNING_BEHAVIOURS ---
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
