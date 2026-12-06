# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: RoutingTank

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class RoutingTank(Module):
    """Auto-generated module: RoutingTank"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- INPUTS ---
        self.inflow = kwargs.get('inflow', 0.0)
        self._attr_types['inputs'].extend(['inflow'])

        # --- OUTPUTS ---
        self.outflow = kwargs.get('outflow', 0.0)
        self._attr_types['outputs'].extend(['outflow'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self._attr_types['state_vars'].extend(['storage'])

        # --- PARAMETERS ---
        self.residence_time = kwargs.get('residence_time', 1.0)
        self._attr_types['parameters'].extend(['residence_time'])

        # --- Register Behaviours ---
        for name in ['validate_attribute_values']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['routing_balance']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)
        for name in ['check_value_range']:
            if name not in self._behaviours['auxiliary_behaviours']:
                self._behaviours['auxiliary_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

        # --- Execute Initialisation Behaviours ---
        self.validate_attribute_values()

    # --- INITIALISATION_BEHAVIOURS ---
    def validate_attribute_values(self):
        """checks every volume and parameter against its allowed range, raises `ValueError` on violation."""
        checks = [
            # (name,         value,               min,   max)
            ('residence_time', self.residence_time, 1.0, None),
            ('storage',        self.storage,         0.0, None),
            ('inflow',         self.inflow,          0.0, None),
            ('outflow',        self.outflow,         0.0, None),
        ]
        for name, value, lo, hi in checks:
            if not self.check_value_range(value, lo, hi):
                raise ValueError(
                    f'RoutingTank {self._name}: {name}={value} is out of range '
                    f'[{lo}, {hi}].'
                )

    # --- RUNNING_BEHAVIOURS ---
    def routing_balance(self):
        """Linear reservoir routing for one timestep."""
        self.storage += self.inflow
        self.outflow = self.storage / self.residence_time
        self.storage -= self.outflow

    # --- AUXILIARY_BEHAVIOURS ---
    def check_value_range(self, value, min_value=None, max_value=None):
        """the range-check helper called by validate_attribute_values
        
        True if `min_value <= value <= max_value`.
        Either bound may be None (unbounded on that side). At least one bound
        must be supplied, and if both are supplied then max_value must be >= min_value.
        """
        if min_value is None and max_value is None:
            raise ValueError('check_value_range requires at least one bound.')
        if min_value is not None and max_value is not None and max_value < min_value:
            raise ValueError(
                f'check_value_range: max_value ({max_value}) must be >= min_value ({min_value}).'
            )
        if min_value is not None and value < min_value:
            return False
        if max_value is not None and value > max_value:
            return False
        return True
