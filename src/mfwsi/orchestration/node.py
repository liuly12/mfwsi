# -*- coding: utf-8 -*-
"""Node: A topology node wrapping a computation module and its communication interface."""
from datetime import timedelta
from typing import Dict
from mfwsi.structure.module import Module
from mfwsi.communication.io.manager import IOManager

class Node:
    """Represents a node in the model topology (Module + IOManager)."""
    
    def __init__(self, module: Module, io_manager: IOManager, x: float = None, y: float = None):
        self.module = module
        self.io_manager = io_manager
        self.name = module._name
        self._type = module.__class__.__name__
        
        # Topological metadata
        self.x = x
        self.y = y
        
        # Result saving
        self._save_config: Dict[str, tuple] = {}
        self._results: Dict[str, Dict] = {}

    def __getattr__(self, item):
        """Delegate physical attribute access (t, delta_t, etc.) to the module."""
        # avoid private attr to be unlimited requested
        if item.startswith('__') or item in ('module', '_type', '_save_config', '_results'):
            raise AttributeError(f"'{type(self).__name__}' object has no attribute '{item}'")
        return getattr(self.module, item)

    def run_one_timestep(self):
        """Execute one lifecycle step for this node."""
        # 1. Acquire inputs from connected nodes
        self.io_manager.prepare_step()
        
        # 2. Execute physics
        self.module.run_behaviours()
        
        # 3. Notify outputs to connected nodes
        self.io_manager.finalize_step()
        
        # 4. Record results
        self._save_results()
        
        # 5. Advance local time and clean expired records
        self.module.t += timedelta(seconds=self.module.delta_t)
        self.io_manager.reset_timestep()

    def add_save_target(self, attr_path: str, start_time, end_time, interval: int):
        self._save_config[attr_path] = (start_time, end_time, interval)
        self._results[attr_path] = {}

    def _save_results(self):
        for attr_path, (start, end, interval) in self._save_config.items():
            if start <= self.module.t <= end:
                time_diff = (self.module.t - start).total_seconds()
                if abs(time_diff % (self.module.delta_t * interval)) < 1e-9:
                    val = getattr(self.module, attr_path, None)
                    if val is not None:
                        self._results[attr_path][self.module.t] = val