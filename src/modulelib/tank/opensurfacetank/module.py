# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: OpenSurfaceTank

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class OpenSurfaceTank(Module):
    """Auto-generated module: OpenSurfaceTank"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- INPUTS ---
        self.inflow = kwargs.get('inflow', 0.0)
        self.potential_et = kwargs.get('potential_et', 0.0)
        self._attr_types['inputs'].extend(['inflow', 'potential_et'])

        # --- OUTPUTS ---
        self.outflow = kwargs.get('outflow', 0.0)
        self.actual_et = kwargs.get('actual_et', 0.0)
        self._attr_types['outputs'].extend(['outflow', 'actual_et'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self._attr_types['state_vars'].extend(['storage'])

        # --- PARAMETERS ---
        self.area = kwargs.get('area', 10.0)
        self.depth = kwargs.get('depth', 1.0)
        self.capacity = kwargs.get('capacity', 1000000000.0)
        self._attr_types['parameters'].extend(['area', 'depth', 'capacity'])

        # --- Register Behaviours ---
        for name in ['validate_tank_params']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['mass_balance']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

        # --- Execute Initialisation Behaviours ---
        self.validate_tank_params()

    # --- INITIALISATION_BEHAVIOURS ---
    def validate_tank_params(self):
        """Initialize capacity based on area and depth."""
        self.capacity = self.area * self.depth

    # --- RUNNING_BEHAVIOURS ---
    def mass_balance(self):
        """Pure water mass balance calculation."""
        # 1. Add inflow to storage
        self.storage += self.inflow
        
        # 2. Calculate overflow (outflow)
        self.outflow = 0.0
        if self.storage > self.capacity:
            self.outflow = self.storage - self.capacity
            self.storage = self.capacity
            
        # 3. Calculate actual evaporation
        self.actual_et = self.potential_et
        if self.storage < self.potential_et:
            self.actual_et = self.storage
            
        self.storage -= self.actual_et
