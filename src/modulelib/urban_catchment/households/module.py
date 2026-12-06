# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: Households

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class Households(Module):
    """Auto-generated module: Households"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- OUTPUTS ---
        self.wastewater = kwargs.get('wastewater', 0.0)
        self._attr_types['outputs'].extend(['wastewater'])

        # --- PARAMETERS ---
        self.population = kwargs.get('population', 1000.0)
        self.per_capita_use = kwargs.get('per_capita_use', 150.0)
        self.return_factor = kwargs.get('return_factor', 0.9)
        self._attr_types['parameters'].extend(['population', 'per_capita_use', 'return_factor'])

        # --- Register Behaviours ---
        for name in ['hh_gen_ww']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
    def hh_gen_ww(self):
        """Generate wastewater based on population and daily usage, scaled by delta_t."""
        daily_ww = self.population * self.per_capita_use * self.return_factor / constants.M3_TO_L
        self.wastewater = daily_ww * (self.delta_t / constants.DAY_TO_SECOND)
