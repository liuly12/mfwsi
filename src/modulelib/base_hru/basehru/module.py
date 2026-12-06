# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: BaseHRU

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.composite_module import CompositeModule as CompositeModule

class BaseHRU(CompositeModule):
    """Auto-generated module: BaseHRU"""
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

        # --- PARAMETERS ---
        self.area = kwargs.get('area', 1.0)
        self._attr_types['parameters'].extend(['area'])

        # --- Register Behaviours ---

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()
