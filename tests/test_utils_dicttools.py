# -*- coding: utf-8 -*-
"""
Created on Thu Oct 29 17:07:58 2026

@author: leyan

Unit tests for utils.dict_tools module.
Validates deep copy behavior (including circular references) and recursive dictionary merging.
"""
import pytest
import numpy as np
from mfwsi.utils.dict_tools import deep_copy, recursive_override_dicts, merge_nested_dict


class DummyObject:
    """A simple custom object used for testing deep_copy."""
    def __init__(self, value):
        self.value = value
        self.nested_list = [1, 2, 3]


class NewFailsButCopyable:
    """
    Object whose direct __new__ raises TypeError, but can be copied via copy.copy
    because it defines __reduce__ to bypass __new__ during pickling/copying.
    This correctly triggers the except TypeError fallback in deep_copy.
    """
    def __new__(cls, *args, **kwargs):
        raise TypeError("Cannot create instance via __new__ directly")

    def __init__(self, value):
        self.value = value

    def __reduce__(self):
        # Return a callable that bypasses __new__, plus args for __setstate__/reconstruction
        return (_reconstruct_no_new, (self.value,))


def _reconstruct_no_new(value):
    """Module-level helper to reconstruct NewFailsButCopyable without calling __new__."""
    obj = object.__new__(NewFailsButCopyable)
    obj.value = value
    return obj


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
    # Immutable types should return the same object (identity preserved)
    assert deep_copy("test") is "test"


def test_deep_copy_containers():
    """Ensure container types are deeply copied and independent of the original."""
    original_dict = {"a": 1, "b": [1, 2, 3], "c": {"d": 4}}
    copied_dict = deep_copy(original_dict)

    assert copied_dict == original_dict
    assert copied_dict is not original_dict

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

    copied_obj.nested_list.append(4)
    assert obj.nested_list == [1, 2, 3]


def test_deep_copy_circular_reference():
    """Ensure circular references do not cause a RecursionError."""
    list_a = [1, 2]
    list_b = [3, 4]
    list_a.append(list_b)
    list_b.append(list_a)

    copied_a = deep_copy(list_a)

    assert copied_a[2][2] is copied_a
    assert copied_a is not list_a
    assert copied_a[2] is not list_b


def test_deep_copy_set_and_tuple():
    """Ensure sets and tuples are handled correctly with deep independence."""
    original = (1, {2, 3}, [4, 5])
    copied = deep_copy(original)

    assert copied == original
    assert copied is not original
    assert isinstance(copied[1], set)
    assert isinstance(copied[2], list)

    # Verify deep independence of mutable elements inside tuple
    copied[1].add(99)
    copied[2].append(6)
    assert 99 not in original[1]
    assert original[2] == [4, 5]


def test_deep_copy_numpy_array():
    """Ensure numpy arrays are properly deep copied (not just np.generic scalars)."""
    arr = np.array([[1, 2], [3, 4]])
    copied_arr = deep_copy(arr)

    assert np.array_equal(copied_arr, arr)
    assert copied_arr is not arr
    copied_arr[0, 0] = 999
    assert arr[0, 0] == 1


def test_deep_copy_fallback_branch():
    """Test the except TypeError fallback when __new__ fails but copy.copy succeeds."""
    # Create instance bypassing __new__ (which always raises TypeError)
    obj = object.__new__(NewFailsButCopyable)
    obj.value = [1, 2, 3]

    # deep_copy should:
    # 1. Try __new__ → TypeError
    # 2. Fall back to copy.copy → succeeds via __reduce__
    # 3. Deep-copy __dict__ attributes
    copied = deep_copy(obj)

    assert copied is not obj
    assert isinstance(copied, NewFailsButCopyable)
    assert copied.value == [1, 2, 3]

    # Verify deep independence of mutable attribute
    copied.value.append(4)
    assert obj.value == [1, 2, 3]


# =========================================================================
# Tests for recursive_override_dicts
# =========================================================================

def test_override_flat_dict():
    base = {"a": 1, "b": 2}
    override = {"b": 3, "c": 4}
    result = recursive_override_dicts(base, override)

    assert result == {"a": 1, "b": 3, "c": 4}
    assert base == {"a": 1, "b": 2}


def test_override_nested_dict():
    base = {"config": {"param1": 10, "param2": 20}, "other": "value"}
    override = {"config": {"param2": 30, "param3": 40}}
    result = recursive_override_dicts(base, override)

    expected = {"config": {"param1": 10, "param2": 30, "param3": 40}, "other": "value"}
    assert result == expected


def test_override_type_mismatch():
    base = {"config": {"param1": 10}}
    override = {"config": "string_replacement"}
    result = recursive_override_dicts(base, override)

    assert result == {"config": "string_replacement"}


def test_override_empty():
    base = {"a": 1, "b": {"c": 2}}
    override = {}
    result = recursive_override_dicts(base, override)

    assert result == base
    assert result is not base


# =========================================================================
# Tests for merge_nested_dict
# =========================================================================

def test_merge_nested_inplace():
    """merge_nested_dict mutates base in place and returns it."""
    base = {"a": 1, "nested": {"x": 10}}
    override = {"b": 2, "nested": {"y": 20}}
    ret = merge_nested_dict(base, override)

    assert ret is base
    assert base == {"a": 1, "b": 2, "nested": {"x": 10, "y": 20}}


def test_merge_nested_copy_mode():
    """With copy=True, leaf values from override are deep-copied."""
    shared_list = [1, 2, 3]
    base = {}
    override = {"items": shared_list}

    merge_nested_dict(base, override, copy=True)
    assert base["items"] == [1, 2, 3]
    assert base["items"] is not shared_list

    # Without copy, reference is shared
    base2 = {}
    merge_nested_dict(base2, override, copy=False)
    assert base2["items"] is shared_list


def test_merge_nested_on_conflict():
    """on_conflict callback is invoked before overwriting an existing key."""
    conflicts = []

    def record_conflict(key, old, new):
        conflicts.append((key, old, new))

    base = {"a": 1, "nested": {"val": "old"}}
    override = {"a": 2, "nested": {"val": "new"}}

    merge_nested_dict(base, override, on_conflict=record_conflict)

    assert base == {"a": 2, "nested": {"val": "new"}}
    assert len(conflicts) == 2
    keys_conflicted = {c[0] for c in conflicts}
    assert keys_conflicted == {"a", "val"}


def test_merge_nested_no_conflict_on_new_key():
    """on_conflict should NOT be called for keys that don't exist in base."""
    conflicts = []
    merge_nested_dict({}, {"new_key": "value"}, on_conflict=lambda k, o, n: conflicts.append(k))
    assert conflicts == []


def test_merge_nested_no_conflict_when_same_object():
    """on_conflict should NOT fire when base[key] is val (same identity)."""
    shared = [1, 2]
    base = {"a": shared}
    conflicts = []
    merge_nested_dict(base, {"a": shared}, on_conflict=lambda k, o, n: conflicts.append(k))
    assert conflicts == []


def test_merge_nested_override_dict_with_non_dict():
    """When override has non-dict where base has dict, replace entirely."""
    base = {"config": {"a": 1}}
    merge_nested_dict(base, {"config": "replaced"})
    assert base == {"config": "replaced"}


def test_merge_nested_override_non_dict_with_dict():
    """When override has dict where base has non-dict, replace entirely."""
    base = {"config": "old_string"}
    merge_nested_dict(base, {"config": {"a": 1}})
    assert base == {"config": {"a": 1}}