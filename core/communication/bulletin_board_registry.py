# -*- coding: utf-8 -*-
"""
Registry for managing message routing and bulletin board operations between sub-modules.
"""
from typing import Dict, List
from core.structure.module import Module


class BulletinBoardRegistry:
    """
    Manages publish/acquire mappings and orchestrates the pre-population 
    and routing of data through the bulletin board.
    """
    
    def __init__(self, bulletinboard: dict, composite_module: 'Module'):
        """
        Args:
            bulletinboard: The shared dictionary for data exchange.
            composite_module: The parent CompositeModule instance.
        """
        self._bulletinboard = bulletinboard
        self._composite_module = composite_module
        
        # {receive_module_name: {(source_module_name, source_attr): receive_attr}}
        self.acquire_requests: Dict[str, Dict] = {} 
        # {publish_module_name: [attr_name1, attr_name2...]}
        self.publish_requests: Dict[str, List[str]] = {}

    def register_acquire(self, module_name: str, acquire_keys: Dict):
        """Registers relationships for a module to acquire data."""
        if not acquire_keys: 
            return
        self.acquire_requests[module_name] = acquire_keys
        receive_module = self.resolve_module(module_name)
        is_self = module_name == self._composite_module.__class__.__name__

        for (pub_mod, pub_attr), recv_attr in acquire_keys.items():
            if not hasattr(receive_module, recv_attr):
                raise KeyError(f"Module '{module_name}' has no attribute '{recv_attr}' to receive data.")
            if not is_self and recv_attr not in receive_module._attr_types.get('inputs', []):
                raise ValueError(f"Attribute '{recv_attr}' of '{module_name}' is not declared as an input.")
            
            self.register_publish(pub_mod, [pub_attr])

    def register_publish(self, module_name: str, publish_attrs: List[str]):
        """Registers attributes that a module will publish to the bulletin board."""
        self.publish_requests.setdefault(module_name, [])
        for attr in publish_attrs:
            if attr not in self.publish_requests[module_name]:
                self.publish_requests[module_name].append(attr)

    def validate_and_populate(self):
        """Pre-populates the bulletin board with initial attribute values before execution."""
        for pub_mod, pub_attrs in self.publish_requests.items():
            obj = self.resolve_module(pub_mod)
            for attr in pub_attrs:
                if not hasattr(obj, attr):
                    print(f"Warning: '{pub_mod}' lacks attribute '{attr}' during registration.")
                value = getattr(obj, attr, None)
                obj.publish((pub_mod, attr), value)

    def resolve_module(self, module_name: str) -> Module:
        """Finds a sub-module instance by its name, or returns the CompositeModule itself."""
        # Check if the request is for the CompositeModule itself
        if module_name == self._composite_module.__class__.__name__ or module_name == self._composite_module._name:
            return self._composite_module
        # Check the sub-module index
        if module_name in self._composite_module._module_index:
            return self._composite_module._module_index[module_name]
        
        raise KeyError(f"Module '{module_name}' not found in CompositeModule '{self._composite_module._name}'")

    def execute_acquire(self, module_name: str):
        """Triggers data acquisition for a specific module."""
        if module_name in self.acquire_requests:
            module = self.resolve_module(module_name)
            for acquire_key, receive_attr in self.acquire_requests[module_name].items():
                module.acquire(acquire_key, receive_attr=receive_attr)

    def execute_publish(self, module_name: str):
        """Triggers data publication for a specific module."""
        if module_name in self.publish_requests:
            module = self.resolve_module(module_name)
            for pub_attr in self.publish_requests[module_name]:
                if hasattr(module, pub_attr):
                    module.publish((module_name, pub_attr), getattr(module, pub_attr))