# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.utils.config_tools module.
Validates recursive dictionary merging and specialized list/config merging logic.
"""
import pytest
from mfwsi.utils.config_tools import (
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


def test_deep_merge_immutability():
    """Test that neither base nor override (including nested objects) are mutated."""
    base = {"nested": {"a": 1}, "list": [1, 2]}
    override = {"nested": {"b": 2}, "list": [3]}
    
    base_copy = {"nested": {"a": 1}, "list": [1, 2]}
    override_copy = {"nested": {"b": 2}, "list": [3]}
    
    deep_merge_configs(base, override)
    
    assert base == base_copy
    assert override == override_copy


def test_deep_merge_dynamic_vs_plain_dict():
    """Test that dynamic config merged with plain dict falls back to recursive merge."""
    base = {
        "component": {
            "family": "test",
            "default_items": ["A"],
            "extra": "base_val"
        }
    }
    override = {
        "component": {
            "new_key": "override_val"
            # Not a dynamic config (missing 'default_items')
        }
    }
    
    result = deep_merge_configs(base, override)
    
    # Should do normal recursive merge, not dynamic merge
    assert result["component"]["family"] == "test"
    assert result["component"]["default_items"] == ["A"]
    assert result["component"]["extra"] == "base_val"
    assert result["component"]["new_key"] == "override_val"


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
    assert is_class_keyed_list([{"_class": "A"}, "string"]) is False  # mixed types


def test_merge_list_by_class_basic():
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
    result_dict = {item["_class"]: item for item in result}
    
    assert len(result_dict) == 3
    assert result_dict["A"] == {"_class": "A", "val": 99, "name": "base_a"}
    assert result_dict["B"] == {"_class": "B", "val": 2}
    assert result_dict["C"] == {"_class": "C", "val": 3}


def test_merge_list_by_class_preserves_order():
    """Test that merged list preserves base order then appends new override items."""
    base = [{"_class": "B"}, {"_class": "A"}]
    override = [{"_class": "C"}, {"_class": "A"}]
    
    result = merge_list_by_class(base, override)
    classes = [item["_class"] for item in result]
    
    # Base order: B, A; then new from override: C
    assert classes == ["B", "A", "C"]


def test_deep_merge_with_class_list():
    """Test that deep_merge_configs correctly dispatches to list merging."""
    base = {"modules": [{"_class": "A", "val": 1}]}
    override = {"modules": [{"_class": "A", "val": 2}, {"_class": "B", "val": 3}]}
    
    result = deep_merge_configs(base, override)
    
    assert len(result["modules"]) == 2
    result_dict = {item["_class"]: item for item in result["modules"]}
    assert result_dict["A"] == {"_class": "A", "val": 2}
    assert result_dict["B"] == {"_class": "B", "val": 3}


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


def test_merge_dynamic_module_config_full():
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
    
    assert result["family"] == "family_b"
    assert result["items"] == {"new": "data"}
    assert result["default_items"] == ["item1", "item2", "item3"]
    assert result["init_config_per_item"] == {"param1": 10, "param2": 20}


def test_merge_dynamic_module_config_empty_init_configs():
    """Test that empty init_config_per_item dicts from base are preserved as-is."""
    base = {"family": "f", "default_items": [], "init_config_per_item": {}}
    override = {"family": "f", "default_items": [], "init_config_per_item": {}}

    result = merge_dynamic_module_config(base, override)

    # base.copy() preserves the key; condition skips merge but does not delete
    assert "init_config_per_item" in result
    assert result["init_config_per_item"] == {}


def test_merge_dynamic_module_config_override_only_init():
    """Test merging when only override has init_config_per_item."""
    base = {"family": "f", "default_items": ["A"]}
    override = {"family": "f", "default_items": [], "init_config_per_item": {"x": 1}}
    
    result = merge_dynamic_module_config(base, override)
    
    assert result["init_config_per_item"] == {"x": 1}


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