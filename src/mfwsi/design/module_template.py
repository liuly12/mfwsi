# -*- coding: utf-8 -*-
"""
Module development template for generating dynamic modules.
"""
from typing import List, Any, Callable, Dict
import inspect
from mfwsi.design.template_base import TemplateBase


class ModuleTemplate(TemplateBase):
    """Template for developing new modules (formerly StateTemplate)."""

    def __init__(self, class_name: str, base_class: str = 'Module', category: str = 'general'):
        super().__init__()
        self.class_name = class_name
        self.base_class = base_class
        self.category = category
        
        # Attribute classifications aligned with the paper
        self.attrs = {
            'inputs': {},
            'outputs': {},
            'state_vars': {}, 
            'parameters': {}
        }
        self.class_attrs = {}
        self.behaviours = {
            'initialisation_behaviours': [],  # Only accepts self
            'running_behaviours': [],         # Only accepts self
            'auxiliary_behaviours': []        # Can accept external inputs
        }
        self.behaviour_running_order = []
        self._type_defaults = {}
        self.module_level_functions = [] # For multiprocessing
        
        # Register default base dependencies
        if base_class == 'Module':
            self.dep_manager.register('Module', 'mfwsi.structure.module', 'Module')
        elif base_class == 'CompositeModule':
            self.dep_manager.register('CompositeModule', 'mfwsi.structure.composite_module', 'CompositeModule')

    # --------------------------------- Attribute Methods
    def add_class_attr(self, attr_name: str, attr_value: Any) -> None:
        """Add a class-level attribute (shared across all instances)."""
        self.class_attrs[attr_name] = attr_value

    def add_attr(self, attr_name: str, attr_type: str, attr_value: Any,
                 attr_unit: str = '', attr_doc: str = '') -> None:
        """Add an attribute to the template."""
        valid_types = self.attrs.keys()
        if attr_type not in valid_types:
            raise ValueError(f"ModuleTemplate: attr_type must be one of {valid_types}")
            
        # Check for duplicate names across all types
        for valid_type in valid_types:
            if attr_name in self.attrs[valid_type]:
                print(f"Warning: Attribute '{attr_name}' already exists in '{valid_type}'. Replacing.")
                
        self.attrs[attr_type][attr_name] = {
            'value': attr_value,
            'unit': attr_unit,
            'doc': attr_doc
        }

    def remove_attr(self, attr_type: str, attr_name: str) -> None:
        """Remove an attribute from the template."""
        if attr_type in self.attrs:
            if attr_name in self.attrs[attr_type]:
                del self.attrs[attr_type][attr_name]
            else:
                raise ValueError(f"ModuleTemplate: Attribute '{attr_name}' not found.")
        else:
            raise ValueError(f"ModuleTemplate: Invalid attr_type '{attr_type}'.")

    def set_type_default(self, class_name: str, default_config: Dict) -> None:
        """Set default configuration for a sub-module class."""
        self._type_defaults[class_name] = default_config

    # --------------------------------- Behaviour Methods
    def add_behaviours(self, behaviour_type: str, behaviours: List[Callable]) -> None:
        """Add behaviours to the template."""
        valid_types = self.behaviours.keys()
        if behaviour_type not in valid_types:
            raise ValueError(f"ModuleTemplate: behaviour_type must be one of {valid_types}")
        
        for behaviour in behaviours:
            if not callable(behaviour):
                raise TypeError("All behaviours must be callable objects.")
            
            sig = inspect.signature(behaviour)
            params = list(sig.parameters.values())
            
            if behaviour_type in ['initialisation_behaviours', 'running_behaviours']:
                if len(params) != 1 or params[0].name != 'self':
                    raise ValueError(
                        f"Behaviour '{behaviour.__name__}' in '{behaviour_type}' "
                        "must only accept 'self'."
                    )
            else:
                if len(params) < 1 or params[0].name != 'self':
                    raise ValueError(
                        f"Behaviour '{behaviour.__name__}' in 'auxiliary_behaviours' "
                        "must accept at least 'self'."
                    )
        
        self.behaviours[behaviour_type].extend(behaviours)
        # Remove duplicates while preserving order
        self.behaviours[behaviour_type] = list(dict.fromkeys(self.behaviours[behaviour_type]))

    def remove_behaviours(self, behaviour_type: str, behaviour_names: List[str]) -> None:
        """Remove behaviours by name."""
        if behaviour_type not in self.behaviours:
            raise ValueError(f"ModuleTemplate: Invalid behaviour_type '{behaviour_type}'.")
            
        behaviours_to_remove = []
        for behaviour in self.behaviours[behaviour_type]:
            func_name = getattr(behaviour, '__name__', str(behaviour))
            if any(target in func_name for target in behaviour_names):
                behaviours_to_remove.append(behaviour)
                
        for behaviour in behaviours_to_remove:
            self.behaviours[behaviour_type].remove(behaviour)

    def set_behaviour_running_order(self, behaviour_running_order: List) -> None:
        """Set and validate the running order of behaviours."""
        # Collect all valid attribute names
        all_attrs = set()
        for attr_list in self.attrs.values():
            all_attrs.update(attr_list)
            
        # Collect registered running behaviour names
        run_behaviours = [func.__name__ for func in self.behaviours['running_behaviours']]
        
        for behaviour in behaviour_running_order:
            if ':' in behaviour:
                parts = behaviour.split(':')
                if len(parts) != 2 or parts[0] != 'module':
                    raise ValueError(f"Format error: '{behaviour}'. Expected 'module:module_name'")
                
                module_name = parts[1]
                if module_name not in all_attrs:
                    raise ValueError(f"Referenced module attribute '{module_name}' not found.")
            else:
                if behaviour not in run_behaviours:
                    raise ValueError(f"Behaviour '{behaviour}' not registered in running_behaviours.")
                    
        self.behaviour_running_order = behaviour_running_order

    # --------------------------------- Other Methods
    def add_module_level_function(self, func: Callable) -> None:
        """Add a module-level function (generated outside the class)."""
        if not callable(func):
            raise TypeError(f"Module-level function must be callable: {func}")
        self.module_level_functions.append(func)