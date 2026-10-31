# -*- coding: utf-8 -*-
"""
Unit tests for core.utils.config_tools module.
Validates recursive dictionary merging and specialized list/config merging logic.
"""
import pytest
from core.utils.config_tools import (
    deep_merge_configs,
    is_class_keyed_list,
    merge_list_by_class,
    is_dynamic_module_config,
    merge_dynamic_module_config,
)


# =========================================================================
# Tests for Basic Dictionary Merging
# =========================================================================

def test_deep_merge_basic():
    """Test merging of flat dictionaries."""
    base = {"a": 1, "b": 2}
    override = {"b": 3, "c": 4}
    
    result = deep_merge_configs(base, override)
    
    assert result == {"a": 1, "b": 3, "c": 4}
    # Ensure the original base dictionary was not mutated
    assert base == {"a": 1, "b": 2}


def test_deep_merge_nested():
    """Test recursive merging of nested dictionaries."""
    base = {
        "config": {"param1": 10, "param2": 20},
        "other": "value"
    }
    override = {
        "config": {"param2": 30, "param3": 40}
    }
    
    result = deep_merge_configs(base, override)
    
    expected = {
        "config": {"param1": 10, "param2": 30, "param3": 40},
        "other": "value"
    }
    assert result == expected


def test_deep_merge_type_mismatch():
    """Test that overriding a dict with a non-dict replaces it entirely."""
    base = {"config": {"param1": 10}}
    override = {"config": "string_replacement"}
    
    result = deep_merge_configs(base, override)
    assert result == {"config": "string_replacement"}


# =========================================================================
# Tests for Class-Keyed List Merging
# =========================================================================

def test_is_class_keyed_list():
    """Test detection of lists containing '_class' keys."""
    assert is_class_keyed_list([{"_class": "A", "val": 1}]) is True
    assert is_class_keyed_list([{"_class": "A"}, {"_class": "B"}]) is True
    
    # Negative cases
    assert is_class_keyed_list([]) is False
    assert is_class_keyed_list([{"val": 1}]) is False
    assert is_class_keyed_list(["string_item"]) is False
    assert is_class_keyed_list({"not_a_list": True}) is False


def test_merge_list_by_class():
    """Test merging lists based on the '_class' identifier."""
    base_list = [
        {"_class": "A", "val": 1, "name": "base_a"},
        {"_class": "B", "val": 2}
    ]
    override_list = [
        {"_class": "A", "val": 99},
        {"_class": "C", "val": 3}
    ]
    
    result = merge_list_by_class(base_list, override_list)
    
    # Convert to dict for order-independent assertion
    result_dict = {item["_class"]: item for item in result}
    
    assert len(result_dict) == 3
    assert result_dict["A"] == {"_class": "A", "val": 99, "name": "base_a"}
    assert result_dict["B"] == {"_class": "B", "val": 2}
    assert result_dict["C"] == {"_class": "C", "val": 3}


def test_deep_merge_with_class_list():
    """Test that deep_merge_configs correctly dispatches to list merging."""
    base = {"modules": [{"_class": "A", "val": 1}]}
    override = {"modules": [{"_class": "A", "val": 2}, {"_class": "B", "val": 3}]}
    
    result = deep_merge_configs(base, override)
    
    assert len(result["modules"]) == 2
    assert {"_class": "A", "val": 2} in result["modules"]
    assert {"_class": "B", "val": 3} in result["modules"]


# =========================================================================
# Tests for Dynamic Module Config Merging
# =========================================================================

def test_is_dynamic_module_config():
    """Test detection of dynamic module configuration dictionaries."""
    valid_config = {"family": "test_family", "default_items": []}
    assert is_dynamic_module_config(valid_config) is True
    
    # Negative cases
    assert is_dynamic_module_config({}) is False
    assert is_dynamic_module_config({"family": "test"}) is False
    assert is_dynamic_module_config({"default_items": []}) is False
    assert is_dynamic_module_config("not_a_dict") is False


def test_merge_dynamic_module_config():
    """Test merging of dynamic module family configurations."""
    base = {
        "family": "family_a",
        "default_items": ["item1", "item2"],
        "init_config_per_item": {"param1": 10},
        "items": {"existing": "data"}
    }
    override = {
        "family": "family_b",
        "default_items": ["item2", "item3"],
        "init_config_per_item": {"param2": 20},
        "items": {"new": "data"}
    }
    
    result = merge_dynamic_module_config(base, override)
    
    # family and items are overwritten
    assert result["family"] == "family_b"
    assert result["items"] == {"new": "data"}
    
    # default_items are combined and deduplicated
    assert result["default_items"] == ["item1", "item2", "item3"]
    
    # init_config_per_item is recursively merged
    assert result["init_config_per_item"] == {"param1": 10, "param2": 20}


def test_deep_merge_with_dynamic_config():
    """Test that deep_merge_configs correctly dispatches to dynamic config merging."""
    base = {
        "component": {
            "family": "test",
            "default_items": ["A"],
            "init_config_per_item": {"val": 1}
        }
    }
    override = {
        "component": {
            "family": "test",
            "default_items": ["B"],
            "init_config_per_item": {"val2": 2}
        }
    }
    
    result = deep_merge_configs(base, override)
    
    assert result["component"]["family"] == "test"
    assert result["component"]["default_items"] == ["A", "B"]
    assert result["component"]["init_config_per_item"] == {"val": 1, "val2": 2}