# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: UrbanHydro

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.composite_module import CompositeModule as CompositeModule
from modulelib.urban_catchment.impervioushru.module import ImperviousHRU as ImperviousHRU
from modulelib.urban_catchment.households.module import Households as Households
from modulelib.urban_catchment.sewersystem.module import SewerSystem as SewerSystem

class UrbanHydro(CompositeModule):
    """Auto-generated module: UrbanHydro"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'behaviour_running_order' not in kwargs:
            self._behaviour_running_order = ['urban_prepare_climate', 'module:impervious', 'module:households', 'urban_distribute', 'module:combined_sewer', 'module:storm_sewer', 'module:sanitary_sewer', 'urban_update_outputs']

        # --- INPUTS ---
        self.rainfall = kwargs.get('rainfall', 0.0)
        self.reference_et = kwargs.get('reference_et', 0.0)
        self._attr_types['inputs'].extend(['rainfall', 'reference_et'])

        # --- OUTPUTS ---
        self.actual_et = kwargs.get('actual_et', 0.0)
        self.sewage_to_wwtp = kwargs.get('sewage_to_wwtp', 0.0)
        self.cso_overflow = kwargs.get('cso_overflow', 0.0)
        self.storm_discharge = kwargs.get('storm_discharge', 0.0)
        self.leakage_to_gw = kwargs.get('leakage_to_gw', 0.0)
        self._attr_types['outputs'].extend(['actual_et', 'sewage_to_wwtp', 'cso_overflow', 'storm_discharge', 'leakage_to_gw'])

        # --- STATE_VARS ---
        _sub_cfg_impervious = {'_class': 'ImperviousHRU', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'rain_imp'): 'rainfall', ('UrbanHydro', 'et_imp'): 'reference_et'}}
        _override_impervious = kwargs.get('impervious', {})
        if isinstance(_override_impervious, dict):
            _sub_cfg_impervious['init_config'] = deep_merge_configs(
                _sub_cfg_impervious.get('init_config', {}), _override_impervious
            )
        self._pending_module_configs['impervious'] = _sub_cfg_impervious
        setattr(self, 'impervious', None)
        _sub_cfg_households = {'_class': 'Households', 'init_config': {}}
        _override_households = kwargs.get('households', {})
        if isinstance(_override_households, dict):
            _sub_cfg_households['init_config'] = deep_merge_configs(
                _sub_cfg_households.get('init_config', {}), _override_households
            )
        self._pending_module_configs['households'] = _sub_cfg_households
        setattr(self, 'households', None)
        _sub_cfg_combined_sewer = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'in_comb'): 'inflow'}}
        _override_combined_sewer = kwargs.get('combined_sewer', {})
        if isinstance(_override_combined_sewer, dict):
            _sub_cfg_combined_sewer['init_config'] = deep_merge_configs(
                _sub_cfg_combined_sewer.get('init_config', {}), _override_combined_sewer
            )
        self._pending_module_configs['combined_sewer'] = _sub_cfg_combined_sewer
        setattr(self, 'combined_sewer', None)
        _sub_cfg_storm_sewer = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'in_storm'): 'inflow'}}
        _override_storm_sewer = kwargs.get('storm_sewer', {})
        if isinstance(_override_storm_sewer, dict):
            _sub_cfg_storm_sewer['init_config'] = deep_merge_configs(
                _sub_cfg_storm_sewer.get('init_config', {}), _override_storm_sewer
            )
        self._pending_module_configs['storm_sewer'] = _sub_cfg_storm_sewer
        setattr(self, 'storm_sewer', None)
        _sub_cfg_sanitary_sewer = {'_class': 'SewerSystem', 'init_config': {}, 'acquire_keys': {('UrbanHydro', 'in_san'): 'inflow'}}
        _override_sanitary_sewer = kwargs.get('sanitary_sewer', {})
        if isinstance(_override_sanitary_sewer, dict):
            _sub_cfg_sanitary_sewer['init_config'] = deep_merge_configs(
                _sub_cfg_sanitary_sewer.get('init_config', {}), _override_sanitary_sewer
            )
        self._pending_module_configs['sanitary_sewer'] = _sub_cfg_sanitary_sewer
        setattr(self, 'sanitary_sewer', None)
        self._attr_types['state_vars'].extend(['impervious', 'households', 'combined_sewer', 'storm_sewer', 'sanitary_sewer'])

        # --- PARAMETERS ---
        self.combined_fraction = kwargs.get('combined_fraction', 0.6)
        self._attr_types['parameters'].extend(['combined_fraction'])

        # --- Register Behaviours ---
        for name in ['urban_prepare_climate', 'urban_distribute', 'urban_update_outputs']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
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
