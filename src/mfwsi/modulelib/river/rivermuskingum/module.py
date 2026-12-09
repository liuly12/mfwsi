# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: RiverMuskingum

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class RiverMuskingum(Module):
    """Auto-generated module: RiverMuskingum"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'behaviour_running_order' not in kwargs:
            self._behaviour_running_order = ['river_muskingum_routing']

        # --- INPUTS ---
        self.inflow = kwargs.get('inflow', 0.0)
        self.attempted_seepage = kwargs.get('attempted_seepage', 0.0)
        self.pet = kwargs.get('pet', 0.0)
        self._attr_types['inputs'].extend(['inflow', 'attempted_seepage', 'pet'])

        # --- OUTPUTS ---
        self.outflow = kwargs.get('outflow', 0.0)
        self.evap_loss = kwargs.get('evap_loss', 0.0)
        self.seepage_loss = kwargs.get('seepage_loss', 0.0)
        self._attr_types['outputs'].extend(['outflow', 'evap_loss', 'seepage_loss'])

        # --- STATE_VARS ---
        self.storage = kwargs.get('storage', 0.0)
        self._attr_types['state_vars'].extend(['storage'])

        # --- PARAMETERS ---
        self.length = kwargs.get('length', 1000.0)
        self.bottom_width = kwargs.get('bottom_width', 5.0)
        self.side_slope = kwargs.get('side_slope', 1.0)
        self.channel_depth = kwargs.get('channel_depth', 3.0)
        self.mannning_n = kwargs.get('mannning_n', 0.03)
        self.slope = kwargs.get('slope', 0.001)
        self.datum = kwargs.get('datum', 0.0)
        self.depth = kwargs.get('depth', 0.0)
        self.top_width = kwargs.get('top_width', 0.0)
        self.area = kwargs.get('area', 0.0)
        self.wetted_perimeter = kwargs.get('wetted_perimeter', 0.0)
        self.hydraulic_radius = kwargs.get('hydraulic_radius', 0.0)
        self.channel_velocity = kwargs.get('channel_velocity', 0.0)
        self.K = kwargs.get('K', None)
        self.x = kwargs.get('x', 0.2)
        self.prev_inflow_vol = kwargs.get('prev_inflow_vol', 0.0)
        self.prev_outflow_vol = kwargs.get('prev_outflow_vol', 0.0)
        self.bed_conductivity = kwargs.get('bed_conductivity', 0.0)
        self._attr_types['parameters'].extend(['length', 'bottom_width', 'side_slope', 'channel_depth', 'mannning_n', 'slope', 'datum', 'depth', 'top_width', 'area', 'wetted_perimeter', 'hydraulic_radius', 'channel_velocity', 'K', 'x', 'prev_inflow_vol', 'prev_outflow_vol', 'bed_conductivity'])

        # --- Register Behaviours ---
        for name in ['river_muskingum_routing']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)
        for name in ['calc_geometry', 'estimate_K', 'muskingum_coefficients']:
            if name not in self._behaviours['auxiliary_behaviours']:
                self._behaviours['auxiliary_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
    def river_muskingum_routing(self):
        """River flood routing using the Muskingum method with evaporation and seepage losses."""
        # 1. Mix inflow into storage
        self.storage += self.inflow
    
        # 2. Calculate seepage loss
        self.seepage_loss = min(self.attempted_seepage, self.storage)
        if self.attempted_seepage > self.storage:
            print(f"Warning: River {self._name} attempted seepage {self.attempted_seepage:.2f} m3 exceeds storage {self.storage:.2f} m3. Limited to available storage.")
        self.storage -= self.seepage_loss
    
        # 3. Calculate evaporation loss
        self.calc_geometry()
        surface_area = self.top_width * self.length
        evap_volume = self.pet * surface_area * self.delta_t
        evap_volume = min(evap_volume, self.storage * 0.5)  # Cap evaporation at 50% of storage
        
        self.evap_loss = evap_volume
        self.storage -= self.evap_loss
    
        # 4. Determine Muskingum parameters
        self.estimate_K()
        x_val = max(0.0, min(0.5, self.x))  # Clamp x to [0, 0.5]
    
        # 5. Sub-timestep routing (to ensure numerical stability)
        if self.K <= 0 or self.K < self.delta_t * 0.1:
            # K is too small, degrade to simple outflow (all storage becomes outflow)
            total_outflow = self.storage
            self.outflow = total_outflow
            self.storage = 0.0
            self.prev_inflow_vol = self.inflow
            self.prev_outflow_vol = total_outflow
        else:
            # Calculate number of sub-timesteps
            n_sub = max(1, int(self.delta_t / self.K) + 1)
            sub_dt = self.delta_t / n_sub
            sub_inflow_vol = self.inflow / n_sub
    
            C0, C1, C2 = self.muskingum_coefficients(self.K, x_val, sub_dt)
    
            I1 = self.prev_inflow_vol
            Q1 = self.prev_outflow_vol
            total_outflow = 0.0
    
            for _ in range(n_sub):
                I2 = sub_inflow_vol
                Q2 = C0 * I2 + C1 * I1 + C2 * Q1
                Q2 = max(0.0, Q2)
                total_outflow += Q2
                I1 = I2
                Q1 = Q2
    
            # Limit outflow to available storage
            total_outflow = min(total_outflow, self.storage)
    
            # 6. Remove outflow from storage
            self.outflow = total_outflow
            self.storage -= total_outflow
    
            # 7. Update Muskingum state variables
            self.prev_inflow_vol = self.inflow
            self.prev_outflow_vol = total_outflow
    
        # 8. Update diagnostic outputs
        self.calc_geometry()
        if self.depth > 0 and self.K is not None and self.K > 0:
            self.channel_velocity = self.length / self.K if isinstance(self.K, (int, float)) else 0.0
        else:
            self.channel_velocity = 0.0

    # --- AUXILIARY_BEHAVIOURS ---
    def calc_geometry(self):
        """Calculate channel hydraulic geometry based on current storage (trapezoidal cross-section)."""
        b = self.bottom_width
        z = self.side_slope
        L = self.length
    
        if self.storage <= 0:
            self.depth = 0.0
            self.area = 0.0
            self.top_width = b
            self.wetted_perimeter = b
            self.hydraulic_radius = 0.0
            return
    
        if z == 0:
            # Rectangular cross-section: V = b * y * L => y = V / (b * L)
            self.depth = self.storage / (b * L)
            self.area = b * self.depth
            self.top_width = b
            self.wetted_perimeter = b + 2 * self.depth
        else:
            # Trapezoidal cross-section: V = (b + z*y) * y * L
            # Solve quadratic equation: z*L*y^2 + b*L*y - V = 0
            a_coef = z * L
            b_coef = b * L
            c_coef = -self.storage
            discriminant = b_coef**2 - 4 * a_coef * c_coef
            self.depth = (-b_coef + discriminant**0.5) / (2 * a_coef)
            self.area = (b + z * self.depth) * self.depth
            self.top_width = b + 2 * z * self.depth
            self.wetted_perimeter = b + 2 * self.depth * (1 + z**2)**0.5
    
        self.hydraulic_radius = self.area / self.wetted_perimeter if self.wetted_perimeter > 0 else 0.0

    def estimate_K(self):
        """Estimate storage constant K (flood wave travel time) using Manning's equation."""
        self.calc_geometry()
        if self.hydraulic_radius <= 0:
            self.K = self.delta_t  # Fallback to timestep when dry
        else:
            velocity = (1 / self.mannning_n) * (self.hydraulic_radius ** (2/3)) * (self.slope ** 0.5)
            if velocity <= 0:
                self.K = self.delta_t
            else:
                self.K = self.length / velocity

    def muskingum_coefficients(self, K, x, dt):
        """Calculate Muskingum coefficients C0, C1, C2."""
        denominator = K - K * x + 0.5 * dt
        C0 = (-K * x + 0.5 * dt) / denominator
        C1 = (K * x + 0.5 * dt) / denominator
        C2 = (K - K * x - 0.5 * dt) / denominator
        return C0, C1, C2
