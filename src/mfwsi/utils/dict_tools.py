# -*- coding: utf-8 -*-
"""
Dictionary and data structure manipulation utilities.
"""
import copy
import numpy as np
from typing import Dict, Any


def deep_copy(obj: Any, memo: dict = None) -> Any:
    """
    Universal deep copy handling arbitrary nested objects, containers, and basic types.
    Protects against circular references.
    """
    if memo is None:
        memo = {}

    obj_id = id(obj)
    # If already copied, return the copied reference (handles circular references)
    if obj_id in memo:
        return memo[obj_id]

    # 1. Immutable basic types (Note: tuple is REMOVED from here)
    if isinstance(obj, (int, float, str, bytes, bool, type(None), frozenset, np.generic)):
        return obj

    # 2. Container types
    obj_type = type(obj)
    
    if obj_type is dict:
        copy_obj = {}
        memo[obj_id] = copy_obj  # Register BEFORE recursion
        for k, v in obj.items():
            copy_obj[deep_copy(k, memo)] = deep_copy(v, memo)
        return copy_obj
        
    elif obj_type is list:
        copy_obj = []
        memo[obj_id] = copy_obj  # Register BEFORE recursion
        for item in obj:
            copy_obj.append(deep_copy(item, memo))
        return copy_obj
        
    elif obj_type is set:
        copy_obj = set()
        memo[obj_id] = copy_obj  # Register BEFORE recursion
        for item in obj:
            copy_obj.add(deep_copy(item, memo))
        return copy_obj
        
    elif obj_type is tuple:
        # Tuples are immutable, but they can contain mutable objects.
        # We must deep copy the internal elements.
        copy_list = [deep_copy(item, memo) for item in obj]
        copy_obj = tuple(copy_list)
        memo[obj_id] = copy_obj
        return copy_obj
        
    else:
        # 3. Custom objects
        try:
            copy_obj = obj.__class__.__new__(obj.__class__)
            memo[obj_id] = copy_obj  # Register BEFORE recursion
            for attr, value in obj.__dict__.items():
                setattr(copy_obj, attr, deep_copy(value, memo))
            return copy_obj
        except TypeError:
            copy_obj = copy.copy(obj)
            memo[obj_id] = copy_obj  # Register BEFORE recursion
            if hasattr(obj, '__dict__'):
                for attr, value in obj.__dict__.items():
                    setattr(copy_obj, attr, deep_copy(value, memo))
            return copy_obj


def recursive_override_dicts(base_config: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Deep merges two dictionaries, with values from 'override' taking precedence.
    Supports nested dictionary structures.
    """
    merged = base_config.copy()
    for key, val in override.items():
        if isinstance(val, dict) and key in merged and isinstance(merged[key], dict):
            merged[key] = recursive_override_dicts(merged[key], val)
        else:
            merged[key] = val
    return merged


def merge_nested_dict(base: dict, override: dict, *,
                      copy: bool = False, on_conflict=None) -> dict:
    """Deep-merge ``override`` into ``base`` IN PLACE, with conflict detection.

    - Nested dict levels are recursed (keyed by attr / request_type).
    - At a leaf, if ``base`` already holds a different object under the same key,
      ``on_conflict(key, old, new)`` is invoked BEFORE overwriting.
    - ``copy=True`` deep-copies each incoming leaf value (default False, matching
      the framework's shared-reference convention).

    Returns ``base`` (mutated in place) for chaining.
    """
    for key, val in override.items():
        if isinstance(val, dict) and key in base and isinstance(base[key], dict):
            merge_nested_dict(base[key], val, copy=copy, on_conflict=on_conflict)
        else:
            if copy:
                val = deep_copy(val)
            if key in base and base[key] is not val and on_conflict is not None:
                on_conflict(key, base[key], val)
            base[key] = val
    return base