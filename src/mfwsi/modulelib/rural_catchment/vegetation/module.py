# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: Vegetation

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module

class Vegetation(Module):
    """Auto-generated module: Vegetation"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- STATE_VARS ---
        self.current_stage = kwargs.get('current_stage', 'fallow')
        self.crop_factor = kwargs.get('crop_factor', 1.0)
        self.crop_cover = kwargs.get('crop_cover', 0.0)
        self.ground_cover = kwargs.get('ground_cover', 0.0)
        self._attr_types['state_vars'].extend(['current_stage', 'crop_factor', 'crop_cover', 'ground_cover'])

        # --- PARAMETERS ---
        self.rooting_depth = kwargs.get('rooting_depth', 1)
        self.et_depletion_factor = kwargs.get('et_depletion_factor', 1)
        self.crop_stage_days = kwargs.get('crop_stage_days', {'initial': (0, 30), 'development': (31, 180), 'mature': (181, 210), 'harvest': (211, 240)})
        self.max_crop_factors_per_stage = kwargs.get('max_crop_factors_per_stage', {'initial': 0.2, 'development': 0.8, 'mature': 1.15})
        self.crop_factor_bare_soil = kwargs.get('crop_factor_bare_soil', 0.15)
        self.max_crop_cover_per_stage = kwargs.get('max_crop_cover_per_stage', {'initial': 0.09, 'development': 0.9, 'mature': 0.9})
        self.max_ground_cover_per_stage = kwargs.get('max_ground_cover_per_stage', {'initial': 0.03, 'development': 0.3, 'mature': 0.3})
        self.current_stage_timeseries = kwargs.get('current_stage_timeseries', [])
        self.crop_factor_timeseries = kwargs.get('crop_factor_timeseries', [])
        self.crop_cover_timeseries = kwargs.get('crop_cover_timeseries', [])
        self.ground_cover_timeseries = kwargs.get('ground_cover_timeseries', [])
        self._attr_types['parameters'].extend(['rooting_depth', 'et_depletion_factor', 'crop_stage_days', 'max_crop_factors_per_stage', 'crop_factor_bare_soil', 'max_crop_cover_per_stage', 'max_ground_cover_per_stage', 'current_stage_timeseries', 'crop_factor_timeseries', 'crop_cover_timeseries', 'ground_cover_timeseries'])

        # --- Register Behaviours ---
        for name in ['validate_config', 'calculate_vegetation_lifecycle']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['obtain_vegetation_status']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

        # --- Execute Initialisation Behaviours ---
        self.validate_config()
        self.calculate_vegetation_lifecycle()

    # --- INITIALISATION_BEHAVIOURS ---
    def validate_config(self):
        """Validate parameter integrity."""
        # 0. Boundary normalization
        #    YAML/JSON delivers lists; hand-written Python configs use tuples.
        #    Normalize to tuple so all downstream code sees exactly one type.
        self.crop_stage_days = {
            stage: tuple(days) if isinstance(days, (list, tuple)) else days
            for stage, days in self.crop_stage_days.items()
        }
    
        required_stages = ['initial', 'development', 'mature', 'harvest']
        total_days = 367
    
        # 1. Stage existence and range validation
        for stage in required_stages:
            if stage not in self.crop_stage_days:
                raise ValueError(f"Vegetation {self._name} init failed: missing stage {stage}")
            days = self.crop_stage_days[stage]
            # Post-normalization this is always a tuple; (list, tuple) is kept as
            # defensive coverage in case normalization was bypassed.
            if not (isinstance(days, (list, tuple)) and len(days) == 2):
                raise ValueError(f"Vegetation {self._name} init failed: crop_stage_days['{stage}'] must be (start, end)")
            start, end = days
            if start < 0 or end > 366:
                raise ValueError(f"Vegetation {self._name} init failed: crop_stage_days['{stage}'] out of range [0, 366]")
    
        # 2. Stage continuity validation
        for i in range(len(required_stages) - 1):
            curr_end = self.crop_stage_days[required_stages[i]][-1]
            next_start = self.crop_stage_days[required_stages[i + 1]][0]
            if curr_end + 1 == next_start:
                continue
            if curr_end == 366 and next_start == 0:
                continue
            raise ValueError(f"Vegetation {self._name} init failed: discontinuity between {required_stages[i]} and {required_stages[i+1]}")
    
        # 3. Overlap validation
        coverage = [False] * 367
        for stage in required_stages:
            start, end = self.crop_stage_days[stage]
            day_range = range(start, end + 1) if start <= end else list(range(start, 367)) + list(range(0, end + 1))
            for day in day_range:
                if coverage[day]:
                    raise ValueError(f"Vegetation {self._name} init failed: overlap at day {day}")
                coverage[day] = True
    
        # 4. Additional parameter checks
        for stage in ['initial', 'development', 'mature']:
            if stage not in self.max_crop_factors_per_stage:
                raise ValueError(f"Vegetation {self._name} init failed: missing max_crop_factors_per_stage['{stage}']")
            if not (0 <= self.max_crop_factors_per_stage[stage] <= 2.0):
                raise ValueError(f"Vegetation {self._name} init failed: invalid max_crop_factors_per_stage['{stage}']")
    
            if stage not in self.max_crop_cover_per_stage:
                raise ValueError(f"Vegetation {self._name} init failed: missing max_crop_cover_per_stage['{stage}']")
            if not (0 <= self.max_crop_cover_per_stage[stage] <= 1.0):
                raise ValueError(f"Vegetation {self._name} init failed: invalid max_crop_cover_per_stage['{stage}']")
    
            if stage not in self.max_ground_cover_per_stage:
                raise ValueError(f"Vegetation {self._name} init failed: missing max_ground_cover_per_stage['{stage}']")
            if not (0 <= self.max_ground_cover_per_stage[stage] <= 1.0):
                raise ValueError(f"Vegetation {self._name} init failed: invalid max_ground_cover_per_stage['{stage}']")
    
        if self.rooting_depth <= 0:
            raise ValueError(f"Vegetation {self._name} init failed: rooting_depth must be > 0")

    def calculate_vegetation_lifecycle(self):
        """Generate the daily time series for crop factors and covers."""
        total_days = 367
        cs_timeseries = [''] * total_days
        cf_timeseries = [0.0] * total_days
        cc_timeseries = [0.0] * total_days
        gc_timeseries = [0.0] * total_days
    
        cf_start_end = {
            'initial':      (self.crop_factor_bare_soil, self.max_crop_factors_per_stage['initial']),
            'development':  (self.max_crop_factors_per_stage['initial'], self.max_crop_factors_per_stage['development']),
            'mature':       (self.max_crop_factors_per_stage['development'], self.max_crop_factors_per_stage['mature']),
            'harvest':       (self.max_crop_factors_per_stage['mature'], self.crop_factor_bare_soil),
        }
        cc_start_end = {
            'initial':      (0.0, self.max_crop_cover_per_stage['initial']),
            'development':  (self.max_crop_cover_per_stage['initial'], self.max_crop_cover_per_stage['development']),
            'mature':       (self.max_crop_cover_per_stage['development'], self.max_crop_cover_per_stage['mature']),
            'harvest':       (self.max_crop_cover_per_stage['mature'], 0.0),
        }
        gc_start_end = {
            'initial':      (0.0, self.max_ground_cover_per_stage['initial']),
            'development':  (self.max_ground_cover_per_stage['initial'], self.max_ground_cover_per_stage['development']),
            'mature':       (self.max_ground_cover_per_stage['development'], self.max_ground_cover_per_stage['mature']),
            'harvest':       (self.max_ground_cover_per_stage['mature'], 0.0),
        }
    
        stages_growing = ['initial', 'development', 'mature', 'harvest']
    
        def _get_stage_progress(day, start, end):
            if start <= end:
                if start <= day <= end:
                    return True, 1.0 if end == start else (day - start) / (end - start)
                return False, None
            else:
                n_days = total_days - start + end + 1
                if day >= start:
                    return True, (day - start) / (n_days - 1)
                elif day <= end:
                    return True, (total_days - start + day) / (n_days - 1)
                return False, None
    
        for day in range(total_days):
            active_stage = None
            progress = None
    
            for stage in stages_growing:
                start, end = self.crop_stage_days[stage]
                belongs, prog = _get_stage_progress(day, start, end)
                if belongs:
                    active_stage = stage
                    progress = prog
                    break
    
            if active_stage is None:
                cs_timeseries[day] = 'fallow'
                cf_timeseries[day] = self.crop_factor_bare_soil
                cc_timeseries[day] = 0.0
                gc_timeseries[day] = 0.0
            else:
                cs_timeseries[day] = active_stage
                cf_start, cf_end = cf_start_end[active_stage]
                cf_timeseries[day] = cf_start + (cf_end - cf_start) * progress
                cc_start, cc_end = cc_start_end[active_stage]
                cc_timeseries[day] = cc_start + (cc_end - cc_start) * progress
                gc_start, gc_end = gc_start_end[active_stage]
                gc_timeseries[day] = gc_start + (gc_end - gc_start) * progress
    
        self.current_stage_timeseries = cs_timeseries
        self.crop_factor_timeseries = cf_timeseries
        self.crop_cover_timeseries = cc_timeseries
        self.ground_cover_timeseries = gc_timeseries

    # --- RUNNING_BEHAVIOURS ---
    def obtain_vegetation_status(self):
        """Update current states based on simulation time."""
        day_of_year = self.t.timetuple().tm_yday
        day = day_of_year - 1
        self.current_stage = self.current_stage_timeseries[day]
        self.crop_factor = self.crop_factor_timeseries[day]
        self.crop_cover = self.crop_cover_timeseries[day]
        self.ground_cover = self.ground_cover_timeseries[day]
