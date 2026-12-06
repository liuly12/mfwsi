# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: WWTP

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class WWTP(Module):
    """Auto-generated module: WWTP"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- INPUTS ---
        self.inflow = kwargs.get('inflow', 0.0)
        self._attr_types['inputs'].extend(['inflow'])

        # --- OUTPUTS ---
        self.treated_effluent = kwargs.get('treated_effluent', 0.0)
        self.bypass = kwargs.get('bypass', 0.0)
        self._attr_types['outputs'].extend(['treated_effluent', 'bypass'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self.storm_tank = kwargs.get('storm_tank', 0.0)
        self._attr_types['state_vars'].extend(['storage', 'storm_tank'])

        # --- PARAMETERS ---
        self.treatment_capacity = kwargs.get('treatment_capacity', 86400.0)
        self.storm_tank_capacity = kwargs.get('storm_tank_capacity', 10000.0)
        self.bypass_fraction = kwargs.get('bypass_fraction', 0.0)
        self._attr_types['parameters'].extend(['treatment_capacity', 'storm_tank_capacity', 'bypass_fraction'])

        # --- Register Behaviours ---
        for name in ['wwtp_process']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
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
