# -*- coding: utf-8 -*-
"""
Created on Thu Oct 29 17:07:58 2026

@author: leyan

Unit tests for utils.dict_tools module.
Validates deep copy behavior (including circular references) and recursive dictionary merging.
"""
import pytest
import numpy as np
from core.utils.dict_tools import deep_copy, recursive_override_dicts


class DummyObject:
    """A simple custom object used for testing deep_copy."""
    def __init__(self, value):
        self.value = value
        self.nested_list = [1, 2, 3]


# =========================================================================
# Tests for deep_copy
# =========================================================================

def test_deep_copy_immutable_types():
    """Ensure immutable basic types are returned directly."""
    assert deep_copy(42) == 42
    assert deep_copy(3.14) == 3.14
    assert deep_copy("test") == "test"
    assert deep_copy(None) is None
    assert deep_copy(True) is True
    assert deep_copy(np.float64(3.14)) == 3.14


def test_deep_copy_containers():
    """Ensure container types are deeply copied and independent of the original."""
    original_dict = {"a": 1, "b": [1, 2, 3], "c": {"d": 4}}
    copied_dict = deep_copy(original_dict)
    
    # Check equality and identity
    assert copied_dict == original_dict
    assert copied_dict is not original_dict
    
    # Modify the copy to ensure it doesn't affect the original
    copied_dict["b"].append(4)
    copied_dict["c"]["d"] = 5
    assert original_dict["b"] == [1, 2, 3]
    assert original_dict["c"]["d"] == 4


def test_deep_copy_custom_object():
    """Ensure custom objects and their attributes are deeply copied."""
    obj = DummyObject("test")
    copied_obj = deep_copy(obj)
    
    assert copied_obj is not obj
    assert copied_obj.value == "test"
    assert copied_obj.nested_list == [1, 2, 3]
    
    # Modify copy
    copied_obj.nested_list.append(4)
    assert obj.nested_list == [1, 2, 3]


def test_deep_copy_circular_reference():
    """Ensure circular references do not cause a RecursionError (Stack Overflow)."""
    # Create a circular reference: list A contains list B, list B contains list A
    list_a = [1, 2]
    list_b = [3, 4]
    list_a.append(list_b)
    list_b.append(list_a)
    
    copied_a = deep_copy(list_a)
    
    # Verify the structure is preserved and still circular
    assert copied_a[2][2] is copied_a
    assert copied_a is not list_a
    assert copied_a[2] is not list_b


def test_deep_copy_set_and_tuple():
    """Ensure sets and tuples are handled correctly."""
    original = (1, {2, 3}, [4, 5])
    copied = deep_copy(original)
    
    assert copied == original
    assert copied is not original
    assert isinstance(copied[1], set)
    assert isinstance(copied[2], list)


# =========================================================================
# Tests for recursive_override_dicts
# =========================================================================

def test_override_flat_dict():
    """Test basic flat dictionary override."""
    base = {"a": 1, "b": 2}
    override = {"b": 3, "c": 4}
    result = recursive_override_dicts(base, override)
    
    assert result == {"a": 1, "b": 3, "c": 4}
    # Ensure the original base dict was not mutated
    assert base == {"a": 1, "b": 2}


def test_override_nested_dict():
    """Test recursive merging of nested dictionaries."""
    base = {
        "config": {"param1": 10, "param2": 20},
        "other": "value"
    }
    override = {
        "config": {"param2": 30, "param3": 40}
    }
    result = recursive_override_dicts(base, override)
    
    expected = {
        "config": {"param1": 10, "param2": 30, "param3": 40},
        "other": "value"
    }
    assert result == expected


def test_override_type_mismatch():
    """Test behavior when overriding a dictionary with a non-dictionary."""
    base = {"config": {"param1": 10}}
    override = {"config": "string_replacement"}
    result = recursive_override_dicts(base, override)
    
    # The override should completely replace the dict with the string
    assert result == {"config": "string_replacement"}


def test_override_empty():
    """Test behavior with empty override."""
    base = {"a": 1, "b": {"c": 2}}
    override = {}
    result = recursive_override_dicts(base, override)
    
    assert result == base
    assert result is not base  # Ensure a new dict is returned
