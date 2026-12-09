# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: GroundwaterTankExHead

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.modulelib.groundwater.groundwatertank.module import GroundwaterTank as GroundwaterTank

class GroundwaterTankExHead(GroundwaterTank):
    """Auto-generated module: GroundwaterTankExHead"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- Register Behaviours ---
        for name in ['update_head']:
            if name not in self._behaviours['auxiliary_behaviours']:
                self._behaviours['auxiliary_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- AUXILIARY_BEHAVIOURS ---
    def update_head(self):
        """Override to maintain fixed head boundary condition."""
        self.storage = (self.head - self.z_bottom) * self.s * self.area
