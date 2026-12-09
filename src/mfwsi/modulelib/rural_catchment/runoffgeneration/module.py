# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: RunoffGeneration

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.composite_module import CompositeModule as CompositeModule
from mfwsi.modulelib.tank.routingtank.module import RoutingTank as RoutingTank

class RunoffGeneration(CompositeModule):
    """Auto-generated module: RunoffGeneration"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if 'behaviour_running_order' not in kwargs:
            self._behaviour_running_order = ['runoff_partition', 'module:surface_runoff_tank', 'module:subsurface_runoff_tank', 'module:recharge_tank', 'runoff_update_outputs']

        # --- INPUTS ---
        self.rainfall = kwargs.get('rainfall', 0.0)
        self.reference_et = kwargs.get('reference_et', 0.0)
        self._attr_types['inputs'].extend(['rainfall', 'reference_et'])

        # --- OUTPUTS ---
        self.surface_runoff = kwargs.get('surface_runoff', 0.0)
        self.subsurface_runoff = kwargs.get('subsurface_runoff', 0.0)
        self.recharge = kwargs.get('recharge', 0.0)
        self._attr_types['outputs'].extend(['surface_runoff', 'subsurface_runoff', 'recharge'])

        # --- STATE_VARS ---
        _sub_cfg_surface_runoff_tank = {'_class': 'RoutingTank', 'init_config': {'residence_time': 2.0}, 'acquire_keys': {('RunoffGeneration', 'surface_inflow'): 'inflow'}}
        _override_surface_runoff_tank = kwargs.get('surface_runoff_tank', {})
        if isinstance(_override_surface_runoff_tank, dict):
            _sub_cfg_surface_runoff_tank['init_config'] = deep_merge_configs(
                _sub_cfg_surface_runoff_tank.get('init_config', {}), _override_surface_runoff_tank
            )
        self._pending_module_configs['surface_runoff_tank'] = _sub_cfg_surface_runoff_tank
        setattr(self, 'surface_runoff_tank', None)
        _sub_cfg_subsurface_runoff_tank = {'_class': 'RoutingTank', 'init_config': {'residence_time': 10.0}, 'acquire_keys': {('RunoffGeneration', 'subsurface_inflow'): 'inflow'}}
        _override_subsurface_runoff_tank = kwargs.get('subsurface_runoff_tank', {})
        if isinstance(_override_subsurface_runoff_tank, dict):
            _sub_cfg_subsurface_runoff_tank['init_config'] = deep_merge_configs(
                _sub_cfg_subsurface_runoff_tank.get('init_config', {}), _override_subsurface_runoff_tank
            )
        self._pending_module_configs['subsurface_runoff_tank'] = _sub_cfg_subsurface_runoff_tank
        setattr(self, 'subsurface_runoff_tank', None)
        _sub_cfg_recharge_tank = {'_class': 'RoutingTank', 'init_config': {'residence_time': 50.0}, 'acquire_keys': {('RunoffGeneration', 'recharge_inflow'): 'inflow'}}
        _override_recharge_tank = kwargs.get('recharge_tank', {})
        if isinstance(_override_recharge_tank, dict):
            _sub_cfg_recharge_tank['init_config'] = deep_merge_configs(
                _sub_cfg_recharge_tank.get('init_config', {}), _override_recharge_tank
            )
        self._pending_module_configs['recharge_tank'] = _sub_cfg_recharge_tank
        setattr(self, 'recharge_tank', None)
        self._attr_types['state_vars'].extend(['surface_runoff_tank', 'subsurface_runoff_tank', 'recharge_tank'])

        # --- PARAMETERS ---
        self.area = kwargs.get('area', 10000.0)
        self.partition_surface = kwargs.get('partition_surface', 0.3)
        self.partition_subsurface = kwargs.get('partition_subsurface', 0.5)
        self.partition_recharge = kwargs.get('partition_recharge', 0.2)
        self._attr_types['parameters'].extend(['area', 'partition_surface', 'partition_subsurface', 'partition_recharge'])

        # --- Register Behaviours ---
        for name in ['runoff_partition', 'runoff_update_outputs']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- RUNNING_BEHAVIOURS ---
    def runoff_partition(self):
        """The first running behaviour calculates the effective precipitation and partition it into three fluxes,
        with each published onto the bulletin board
        """
        eff_mm = max(0.0, self.rainfall - self.reference_et)
        ep_vol = self.area * eff_mm * constants.MM_TO_M
        self.publish(('RunoffGeneration', 'surface_inflow'),
                     ep_vol * self.partition_surface)
        self.publish(('RunoffGeneration', 'subsurface_inflow'),
                     ep_vol * self.partition_subsurface)
        self.publish(('RunoffGeneration', 'recharge_inflow'),
                     ep_vol * self.partition_recharge)

    def runoff_update_outputs(self):
        """The second running behaviour gets value published by submodules and updates the output attributes.
        We want to note self.acquire() is not used here because only 'inputs' attributes can acquire from bulletin board, 
        while 'outputs' attributes currently use this way.
        """
        self.surface_runoff = self._bulletinboard[('surface_runoff_tank', 'outflow')]
        self.subsurface_runoff = self._bulletinboard[('subsurface_runoff_tank', 'outflow')]
        self.recharge = self._bulletinboard[('recharge_tank', 'outflow')]
