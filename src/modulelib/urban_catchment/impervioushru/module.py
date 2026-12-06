# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: ImperviousHRU

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from modulelib.base_hru.basehru.module import BaseHRU as BaseHRU
from modulelib.tank.opensurfacetank.module import OpenSurfaceTank as OpenSurfaceTank

class ImperviousHRU(BaseHRU):
    """Auto-generated module: ImperviousHRU"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'behaviour_running_order' not in kwargs:
            self._behaviour_running_order = ['imperv_pot_et', 'module:depression_storage', 'imperv_runoff']

        # --- STATE_VARS ---
        _sub_cfg_depression_storage = {'_class': 'OpenSurfaceTank', 'init_config': {'area': DeferredExpr('{self.area}', variables=['self.area']), 'depth': 0.002}, 'acquire_keys': {('ImperviousHRU', 'potential_et'): 'potential_et', ('ImperviousHRU', 'rainfall'): 'inflow'}}
        _override_depression_storage = kwargs.get('depression_storage', {})
        if isinstance(_override_depression_storage, dict):
            _sub_cfg_depression_storage['init_config'] = deep_merge_configs(
                _sub_cfg_depression_storage.get('init_config', {}), _override_depression_storage
            )
        self._pending_module_configs['depression_storage'] = _sub_cfg_depression_storage
        setattr(self, 'depression_storage', None)
        self._attr_types['state_vars'].extend(['depression_storage'])

        # --- PARAMETERS ---
        self.evaporation_reduction_factor = kwargs.get('evaporation_reduction_factor', 0.5)
        self._attr_types['parameters'].extend(['evaporation_reduction_factor'])

        # --- Register Behaviours ---
        for name in ['imperv_pot_et', 'imperv_runoff']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
    def imperv_pot_et(self):
        potential_et = self.reference_et * (1 - self.evaporation_reduction_factor)
        self.publish(('ImperviousHRU', 'potential_et'), potential_et)

    def imperv_runoff(self):
        self.actual_et = self.depression_storage.actual_et
        self.surface_runoff = self.depression_storage.outflow
        self.subsurface_runoff = 0.0
        self.percolation = 0.0
