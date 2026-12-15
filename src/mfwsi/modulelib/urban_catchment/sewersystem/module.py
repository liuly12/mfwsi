# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: SewerSystem

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class SewerSystem(Module):
    """Auto-generated module: SewerSystem"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- INPUTS ---
        self.inflow = kwargs.get('inflow', 0.0)
        self._attr_types['inputs'].extend(['inflow'])

        # --- OUTPUTS ---
        self.outflow = kwargs.get('outflow', 0.0)
        self.overflow = kwargs.get('overflow', 0.0)
        self.leakage = kwargs.get('leakage', 0.0)
        self._attr_types['outputs'].extend(['outflow', 'overflow', 'leakage'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self._attr_types['state_vars'].extend(['storage'])

        # --- PARAMETERS ---
        self.total_storage_capacity = kwargs.get('total_storage_capacity', 1000.0)
        self.max_outflow_rate = kwargs.get('max_outflow_rate', 43200.0)
        self.leakage_fraction = kwargs.get('leakage_fraction', 0.0)
        self._attr_types['parameters'].extend(['total_storage_capacity', 'max_outflow_rate', 'leakage_fraction'])

        # --- Register Behaviours ---
        for name in ['sewer_balance']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
    def sewer_balance(self):
        """Generic sewer mass balance."""
        self.storage += self.inflow
        self.leakage = self.storage * self.leakage_fraction
        self.storage -= self.leakage
    
        max_vol_out = self.max_outflow_rate * (self.delta_t / constants.DAY_TO_SECOND)
        self.outflow = min(max_vol_out, self.storage)
        self.storage -= self.outflow
    
        self.overflow = max(0.0, self.storage - self.total_storage_capacity)
        self.storage -= self.overflow
