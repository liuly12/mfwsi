# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: GroundwaterTank

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class GroundwaterTank(Module):
    """Auto-generated module: GroundwaterTank"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'behaviour_running_order' not in kwargs:
            self._behaviour_running_order = ['mass_balance']

        # --- INPUTS ---
        self.recharge = kwargs.get('recharge', {})
        self.well_fluxes = kwargs.get('well_fluxes', {})
        self.external_heads = kwargs.get('external_heads', {'gw': {}, 'surface_wb': {}, 'pipe': {}})
        self.external_inflows = kwargs.get('external_inflows', {})
        self._attr_types['inputs'].extend(['recharge', 'well_fluxes', 'external_heads', 'external_inflows'])

        # --- OUTPUTS ---
        self.external_inflow_demands = kwargs.get('external_inflow_demands', {})
        self.external_outflows = kwargs.get('external_outflows', {})
        self._attr_types['outputs'].extend(['external_inflow_demands', 'external_outflows'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self.head = kwargs.get('head', 0.0)
        self._attr_types['state_vars'].extend(['storage', 'head'])

        # --- PARAMETERS ---
        self.capacity = kwargs.get('capacity', 1000000000.0)
        self.z_surface = kwargs.get('z_surface', 100.0)
        self.z_bottom = kwargs.get('z_bottom', 0.0)
        self.area = kwargs.get('area', 100.0)
        self.s = kwargs.get('s', 0.01)
        self.external_conductance = kwargs.get('external_conductance', {})
        self._attr_types['parameters'].extend(['capacity', 'z_surface', 'z_bottom', 'area', 's', 'external_conductance'])

        # --- Register Behaviours ---
        for name in ['initialise']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['mass_balance']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)
        for name in ['update_head']:
            if name not in self._behaviours['auxiliary_behaviours']:
                self._behaviours['auxiliary_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

        # --- Execute Initialisation Behaviours ---
        self.initialise()

    # --- INITIALISATION_BEHAVIOURS ---
    def initialise(self):
        """Initialize capacity and external flux dictionaries."""
        self.storage = (self.head - self.z_bottom) * self.area * self.s
        self.capacity = (self.z_surface - self.z_bottom) * self.area * self.s
    
        # Initialize external flux dictionaries based on provided conductance keys
        for name in self.external_conductance.keys():
            if name not in self.external_inflows:
                self.external_inflows[name] = 0.0
            if name not in self.external_inflow_demands:
                self.external_inflow_demands[name] = 0.0
            if name not in self.external_outflows:
                self.external_outflows[name] = 0.0

    # --- RUNNING_BEHAVIOURS ---
    def mass_balance(self):
        """Perform mass balance, including exchanges with adjacent boundaries."""
        # Update head first based on current storage
        self.update_head()
    
        # 1. Interaction with adjacent GW tanks
        for gw_name, gw_head in self.external_heads.get('gw', {}).items():
            delta_h = gw_head - self.head
            cond = self.external_conductance.get(gw_name, 0.0)
            
            if delta_h < 0:
                # Flow out to neighbor GW
                flux = min(self.storage, abs(cond * delta_h))
                self.storage -= flux
                self.external_outflows[gw_name] = flux
                self.external_inflow_demands[gw_name] = 0.0
            else:
                # Neighbor GW has higher head, wait for them to push
                self.external_outflows[gw_name] = 0.0
                self.external_inflow_demands[gw_name] = 0.0
    
        # 2. Interaction with surface water bodies (river/lake/wetland)
        for ext_name, (ext_head, ext_datum) in self.external_heads.get('surface_wb', {}).items():
            cond = self.external_conductance.get(ext_name, 0.0)
            
            if ext_head > self.head:
                # Surface water infiltrates to GW
                delta_h = ext_head - ext_datum
                flux = cond * delta_h
                self.external_inflow_demands[ext_name] = flux
                self.external_outflows[ext_name] = 0.0
            else:
                # Baseflow from GW to surface water
                delta_h = self.head - ext_head
                flux = cond * delta_h
                taken = min(self.storage, flux)
                self.storage -= taken
                self.external_inflow_demands[ext_name] = 0.0
                self.external_outflows[ext_name] = taken
    
        # 3. Interaction with pipes
        for ext_name, ext_head in self.external_heads.get('pipe', {}).items():
            cond = self.external_conductance.get(ext_name, 0.0)
            delta_h = ext_head - self.head
            
            if delta_h > 0:
                # Pipe leaking into GW
                flux = cond * delta_h
                self.external_inflow_demands[ext_name] = flux
                self.external_outflows[ext_name] = 0.0
            else:
                # GW draining into pipe
                flux = cond * abs(delta_h)
                taken = min(self.storage, flux)
                self.storage -= taken
                self.external_inflow_demands[ext_name] = 0.0
                self.external_outflows[ext_name] = taken
    
        # 4. Receive external inflows pushed from other modules
        for ext_name, ext_inflow in self.external_inflows.items():
            self.storage += ext_inflow
    
        # 5. Add recharge from land units
        for land_name, recharge_vol in self.recharge.items():
            self.storage += recharge_vol
    
        # 6. Process well fluxes (positive = injection, negative = abstraction)
        for well_name, well_flux in self.well_fluxes.items():
            if well_flux > 0:
                self.storage += well_flux
            else:
                taken = min(self.storage, abs(well_flux))
                self.storage -= taken

    # --- AUXILIARY_BEHAVIOURS ---
    def update_head(self):
        """Update groundwater head based on current storage."""
        self.head = self.storage / (self.area * self.s) + self.z_bottom
