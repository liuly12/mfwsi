# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: Soil

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class Soil(Module):
    """Auto-generated module: Soil"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- INPUTS ---
        self.attempted_infiltration = kwargs.get('attempted_infiltration', 0.0)
        self.potential_et = kwargs.get('potential_et', 0.0)
        self._attr_types['inputs'].extend(['attempted_infiltration', 'potential_et'])

        # --- OUTPUTS ---
        self.actual_et = kwargs.get('actual_et', 0.0)
        self.effective_precipitation = kwargs.get('effective_precipitation', 0.0)
        self.infiltration_excess = kwargs.get('infiltration_excess', 0.0)
        self._attr_types['outputs'].extend(['actual_et', 'effective_precipitation', 'infiltration_excess'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self.actual_infiltration = kwargs.get('actual_infiltration', 0.0)
        self._attr_types['state_vars'].extend(['storage', 'actual_infiltration'])

        # --- PARAMETERS ---
        self.depth = kwargs.get('depth', 1.0)
        self.area = kwargs.get('area', 10.0)
        self.total_porosity = kwargs.get('total_porosity', 0.45)
        self.field_capacity = kwargs.get('field_capacity', 0.3)
        self.wilting_point = kwargs.get('wilting_point', 0.15)
        self.infiltration_capacity = kwargs.get('infiltration_capacity', 40.0)
        self._attr_types['parameters'].extend(['depth', 'area', 'total_porosity', 'field_capacity', 'wilting_point', 'infiltration_capacity'])

        # --- Register Behaviours ---
        for name in ['soil_transform']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['soil_water_balance']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

        # --- Execute Initialisation Behaviours ---
        self.soil_transform()

    # --- INITIALISATION_BEHAVIOURS ---
    def soil_transform(self):
        """Convert dimensionless/mm parameters into volume (m3)."""
        soil_volume = self.depth * self.area
        self.total_porosity *= soil_volume
        self.field_capacity *= soil_volume
        self.wilting_point *= soil_volume
        self.infiltration_capacity *= constants.MM_TO_M * self.area

    # --- RUNNING_BEHAVIOURS ---
    def soil_water_balance(self):
        """Pure water mass balance for soil."""
        infil_capacity = min(self.infiltration_capacity, self.total_porosity - self.storage)
        self.actual_infiltration = min(self.attempted_infiltration, infil_capacity)
        self.infiltration_excess = self.attempted_infiltration - self.actual_infiltration
    
        potential_storage = self.storage + self.actual_infiltration - self.potential_et
        if potential_storage > self.field_capacity:
            self.actual_et = self.potential_et
            self.effective_precipitation = potential_storage - self.field_capacity
            self.storage = self.field_capacity
        else:
            self.effective_precipitation = 0.0
            if potential_storage < self.wilting_point:
                self.actual_et = max(0.0, self.storage + self.actual_infiltration - self.wilting_point)
                self.storage = self.storage + self.actual_infiltration - self.actual_et
            else:
                self.actual_et = self.potential_et
                self.storage = potential_storage
