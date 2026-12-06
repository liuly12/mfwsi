# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: PerviousHRU

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from modulelib.base_hru.basehru.module import BaseHRU as BaseHRU
from modulelib.rural_catchment.soil.module import Soil as Soil
from modulelib.rural_catchment.vegetation.module import Vegetation as Vegetation
from modulelib.tank.opensurfacetank.module import OpenSurfaceTank as OpenSurfaceTank

class PerviousHRU(BaseHRU):
    """Auto-generated module: PerviousHRU"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'behaviour_running_order' not in kwargs:
            self._behaviour_running_order = ['module:vegetation', 'module:canopy_storage', 'perv_pot_et', 'perv_attempt_infilt', 'module:soil', 'perv_partition']

        # --- INPUTS ---
        self.irrigation = kwargs.get('irrigation', 0.0)
        self._attr_types['inputs'].extend(['irrigation'])

        # --- OUTPUTS ---
        self.irrigation_demand = kwargs.get('irrigation_demand', 0.0)
        self._attr_types['outputs'].extend(['irrigation_demand'])

        # --- STATE_VARS ---
        _sub_cfg_soil = {'_class': 'Soil', 'init_config': {'area': DeferredExpr('{self.area}', variables=['self.area']), 'depth': DeferredExpr('{self.vegetation.rooting_depth}', variables=['self.vegetation.rooting_depth'])}, 'acquire_keys': {('PerviousHRU', 'attempted_infiltration'): 'attempted_infiltration', ('PerviousHRU', 'potential_et'): 'potential_et'}}
        _override_soil = kwargs.get('soil', {})
        if isinstance(_override_soil, dict):
            _sub_cfg_soil['init_config'] = deep_merge_configs(
                _sub_cfg_soil.get('init_config', {}), _override_soil
            )
        self._pending_module_configs['soil'] = _sub_cfg_soil
        setattr(self, 'soil', None)
        _sub_cfg_vegetation = {'_class': 'Vegetation', 'init_config': {}}
        _override_vegetation = kwargs.get('vegetation', {})
        if isinstance(_override_vegetation, dict):
            _sub_cfg_vegetation['init_config'] = deep_merge_configs(
                _sub_cfg_vegetation.get('init_config', {}), _override_vegetation
            )
        self._pending_module_configs['vegetation'] = _sub_cfg_vegetation
        setattr(self, 'vegetation', None)
        _sub_cfg_canopy_storage = {'_class': 'OpenSurfaceTank', 'init_config': {'area': DeferredExpr('{self.area}', variables=['self.area']), 'depth': DeferredExpr('{self.canopy_interception_depth}', variables=['self.canopy_interception_depth'])}, 'acquire_keys': {('PerviousHRU', 'rainfall'): 'inflow', ('PerviousHRU', 'reference_et'): 'potential_et'}}
        _override_canopy_storage = kwargs.get('canopy_storage', {})
        if isinstance(_override_canopy_storage, dict):
            _sub_cfg_canopy_storage['init_config'] = deep_merge_configs(
                _sub_cfg_canopy_storage.get('init_config', {}), _override_canopy_storage
            )
        self._pending_module_configs['canopy_storage'] = _sub_cfg_canopy_storage
        setattr(self, 'canopy_storage', None)
        self._attr_types['state_vars'].extend(['soil', 'vegetation', 'canopy_storage'])

        # --- PARAMETERS ---
        self.irrigation_efficiency = kwargs.get('irrigation_efficiency', 1.0)
        self.maximum_allowable_depletion_fraction = kwargs.get('maximum_allowable_depletion_fraction', 0.0)
        self.canopy_interception_depth = kwargs.get('canopy_interception_depth', 0.001)
        self.surface_runoff_coefficient = kwargs.get('surface_runoff_coefficient', 0.25)
        self.percolation_coefficient = kwargs.get('percolation_coefficient', 0.1)
        self._attr_types['parameters'].extend(['irrigation_efficiency', 'maximum_allowable_depletion_fraction', 'canopy_interception_depth', 'surface_runoff_coefficient', 'percolation_coefficient'])

        # --- Register Behaviours ---
        for name in ['perv_pot_et', 'perv_attempt_infilt', 'perv_partition']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
    def perv_pot_et(self):
        """计算潜在蒸发量及灌溉需求，考虑植被生长状态"""
        total_available_water = self.soil.field_capacity - self.soil.wilting_point
        readily_available_water = total_available_water * self.vegetation.et_depletion_factor
        root_zone_depletion = max(0.0, self.soil.field_capacity - self.soil.storage)
    
        if root_zone_depletion < readily_available_water:
            crop_water_stress = 1.0
        else:
            denom = (1 - self.vegetation.et_depletion_factor) * total_available_water
            crop_water_stress = max(0.0, (total_available_water - root_zone_depletion) / denom) if denom > 0 else 0.0
    
        potential_et = self.reference_et * self.vegetation.crop_factor * crop_water_stress
        self.publish(('PerviousHRU', 'potential_et'), potential_et)
    
        # ★ 还原旧版缺失的灌溉需求计算
        net_irrigation_demand = 0.0
        if self.maximum_allowable_depletion_fraction is not None:
            if self.vegetation.current_stage != 'fallow':
                max_allowable_depletion = total_available_water * self.maximum_allowable_depletion_fraction
                if root_zone_depletion > max_allowable_depletion:
                    net_irrigation_demand = root_zone_depletion - max_allowable_depletion
        self.irrigation_demand = net_irrigation_demand / self.irrigation_efficiency

    def perv_attempt_infilt(self):
        """计算计划入渗"""
        attempted_infiltration = self.canopy_storage.outflow + self.irrigation
        self.publish(('PerviousHRU', 'attempted_infiltration'), attempted_infiltration)

    def perv_partition(self):
        """分配有效降水至径流产流"""
        self.actual_et = self.soil.actual_et + self.canopy_storage.actual_et
        eff_precip = self.soil.effective_precipitation
        
        # ★ 严格使用传入的参数，而不是写死的数字
        self.surface_runoff = eff_precip * self.surface_runoff_coefficient + self.soil.infiltration_excess
        remaining = eff_precip * (1.0 - self.surface_runoff_coefficient)
        self.percolation = remaining * self.percolation_coefficient
        self.subsurface_runoff = remaining - self.percolation
