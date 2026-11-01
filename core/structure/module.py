# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:02:52 2026

@author: leyan
"""
from typing import Dict, Tuple, List, Any, Union
from core.utils import dict_tools, deferred_expression
from datetime import datetime, timedelta

class Module:
    """
    Base class for all physical modules. 
    It is fully encapsulated, has no autonomous external communication capabilities, 
    and can run independently of external inputs.
    """

    def __init__(self, **kwargs):
        self._name = kwargs.get('name', '')
        
        # Attribute classifications aligned with the paper
        self._attr_types = {
            'state_vars': [],  # State variables
            'parameters': [],  # Parameters
            'inputs': [],      # Inputs
            'outputs': []      # Outputs
        }
        
        # Behaviour classifications
        self._behaviours = {
            'initialisation_behaviours': [],  # Called during initialization
            'running_behaviours': [],       # Called at every timestep
            'auxiliary_behaviours': []        # Event-driven, called only when needed
        }
        
        # Allows runtime adjustment of running order (e.g., when dynamic components are injected)
        self._behaviour_running_order = kwargs.get(
            'behaviour_running_order', 
            self._behaviours['running_behaviours']
        )
        
        # Injected by the CompositeModule for internal communication
        self._bulletinboard = None  
        
        # Time and timestep
        self.t = kwargs.get('t', None)
        self.delta_t = kwargs.get('delta_t', None)
        self._validate_time_types() # Enforce strict time type validation
        
        # Store a copy of the initial config
        self._init_config = dict_tools.deep_copy(kwargs)
        
        # Store all attribute names requiring deferred resolution
        self._deferred_attrs: List[str] = []

    # -------------------------------------------------------------------------
    # Deferred Initialization
    # -------------------------------------------------------------------------
    def has_unresolved_expressions(self) -> bool:
        """Check if there are unresolved deferred expressions."""
        return len(self._deferred_attrs) > 0

    def resolve_expressions(self, context: Dict[str, Any]) -> None:
        """
        Resolve all deferred expressions within this module.

        The caller (e.g., CompositeModule) is responsible for building the context.
        Keys in the context must follow the 'namespace.attr' format.

        Args:
            context (Dict[str, Any]): A dictionary containing values of all dependency variables.

        Raises:
            ValueError: If dependencies are missing or expression evaluation fails.
        """
        if not self._deferred_attrs:
            return

        still_deferred = []

        for attr_name in self._deferred_attrs:
            expr = getattr(self, f'__deferred_{attr_name}', None)
            if expr is None:
                continue

            # Check if all dependencies are present in the context
            missing = [dep for dep in expr.depends if dep not in context]
            if missing:
                still_deferred.append(attr_name)
                continue

            try:
                resolved_value = expr.evaluate(context)
                setattr(self, attr_name, resolved_value)
            except deferred_expression.ExpressionError as e:
                raise ValueError(
                    f"Deferred initialization failed for Module '{self._name}', "
                    f"attribute '{attr_name}': {str(e)}"
                ) from e

        self._deferred_attrs = still_deferred

    # -------------------------------------------------------------------------
    # Running
    # -------------------------------------------------------------------------
    def run_behaviours(self) -> None:
        """Run behaviours in the specified running order."""
        # Validate running order on the first run
        if not hasattr(self, '_states_validated'):
            unknown_behaviours = [
                b for b in self._behaviour_running_order 
                if b not in self._behaviours['running_behaviours']
            ]
            if unknown_behaviours:
                raise ValueError(
                    f"Module '{self._name}' has unregistered running behaviours "
                    f"in its running order: {unknown_behaviours}"
                )
            self._states_validated = True
        
        for behaviour_name in self._behaviour_running_order:
            getattr(self, behaviour_name)()

    # -------------------------------------------------------------------------
    # Time management
    # -------------------------------------------------------------------------
    def _validate_time_types(self) -> None:
        """
        Validates that 't' is a datetime object and 'delta_t' is a number.
        Ensures consistency for physical calendar time in water system modeling.
        """
        if self.t is not None and not isinstance(self.t, datetime):
            raise TypeError(
                f"Module '{self._name}' initialization failed: 't' must be a datetime object. "
                f"Got {type(self.t).__name__} instead."
            )
            
        if self.delta_t is not None and not isinstance(self.delta_t, (int, float)):
            raise TypeError(
                f"Module '{self._name}' initialization failed: 'delta_t' must be a number (seconds). "
                f"Got {type(self.delta_t).__name__} instead."
            )

    def step_time(self) -> None:
        """Advance the module's local time by its timestep."""
        if self.t is not None and self.delta_t is not None:
            self.t += timedelta(seconds=self.delta_t)

    # -------------------------------------------------------------------------
    # Internal Communication (Publish / Acquire)
    # -------------------------------------------------------------------------
    def publish(self, key: Tuple[str, str], value: Any) -> None:
        """
        Publish an attribute value to the shared bulletin board.

        Args:
            key (Tuple[str, str]): A tuple containing (module_name, attribute_name).
            value (Any): The value to be published.
        """
        if self._bulletinboard is None:
            raise RuntimeError(
                f"Module '{self._name}' has no bulletin board assigned. "
                "Ensure it is part of a CompositeModule."
            )
        self._bulletinboard[key] = value
    
    def acquire(self, key: Tuple[str, str], receive_attr: str) -> None:
        """
        Acquire information from the bulletin board and update a local input attribute.

        Args:
            key (Tuple[str, str]): A tuple containing (source_module_name, source_attribute_name).
            receive_attr (str): The local attribute name to receive the value.

        Raises:
            PermissionError: If the receiving attribute is not declared as an input.
            KeyError: If the requested key is missing from the bulletin board.
        """
        if self._bulletinboard is None:
            raise RuntimeError(
                f"Module '{self._name}' has no bulletin board assigned. "
                "Ensure it is part of a CompositeModule."
            )
            
        # Security check: prevent setattr from polluting non-input attributes
        if receive_attr not in self._attr_types['inputs']:
            raise PermissionError(
                f"Module '{self._name}' rejected update: '{receive_attr}' is not declared as an input."
            )
            
        try:
            value = self._bulletinboard[key]
            setattr(self, receive_attr, value)
        except KeyError:
            raise KeyError(
                f"Module '{self._name}' failed to acquire {key} from the bulletin board. "
                "The source may not have published this value yet."
            )