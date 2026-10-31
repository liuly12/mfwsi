# -*- coding: utf-8 -*-
"""
Configuration merging utilities for CompositeModule.
Handles recursive dictionary merging and class-based list merging.
"""
from typing import Dict, Any

def deep_merge_configs(base: Dict, override: Dict) -> Dict:
    """Recursively merges dictionary configurations."""
    result = base.copy()
    for key, value in override.items():
        if key not in result:
            result[key] = value
        elif isinstance(result[key], dict) and isinstance(value, dict):
            if is_dynamic_module_config(result[key]) and is_dynamic_module_config(value):
                result[key] = merge_dynamic_module_config(result[key], value)
            else:
                result[key] = deep_merge_configs(result[key], value)
        elif is_class_keyed_list(result[key]) and is_class_keyed_list(value):
            result[key] = merge_list_by_class(result[key], value)
        else:
            result[key] = value
    return result

def is_class_keyed_list(val: Any) -> bool:
    """Checks if a list is a valid list of dictionaries containing '_class' keys."""
    return isinstance(val, list) and len(val) > 0 and all(
        isinstance(item, dict) and '_class' in item for item in val
    )

def merge_list_by_class(base_list: list, override_list: list) -> list:
    """Merges two lists of dictionaries based on their '_class' key."""
    merged = {item['_class']: item.copy() for item in base_list}
    for item in override_list:
        cls = item.get('_class')
        if cls in merged:
            merged[cls].update(item)
        else:
            merged[cls] = item.copy()
    return list(merged.values())

def is_dynamic_module_config(config: Dict) -> bool:
    """Checks if a dictionary represents a dynamic module family configuration."""
    return isinstance(config, dict) and 'family' in config and 'default_items' in config

def merge_dynamic_module_config(base: Dict, override: Dict) -> Dict:
    """Merges dynamic module family configurations."""
    merged = base.copy()
    base_items = base.get('default_items', [])
    override_items = override.get('default_items', [])
    seen = set(base_items)
    combined = list(base_items)
    for item in override_items:
        if item not in seen:
            combined.append(item)
            seen.add(item)
    merged['default_items'] = combined

    base_init = base.get('init_config_per_item', {})
    override_init = override.get('init_config_per_item', {})
    if base_init or override_init:
        merged['init_config_per_item'] = deep_merge_configs(base_init, override_init)

    if 'family' in override: merged['family'] = override['family']
    if 'items' in override: merged['items'] = override['items']
    return merged