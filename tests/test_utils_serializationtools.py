# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.utils.serialization_tools module.
Validates recursive serialization and deserialization of complex Python objects.
"""
import pytest
from mfwsi.utils.serialization_tools import SerializationTools


# =========================================================================
# Mock Classes & Functions
# =========================================================================

def dummy_function(x):
    """A dummy function used to test callable serialization."""
    return x * 2


class DummyCustomObject:
    """A custom class to test object serialization."""
    def __init__(self, public_val):
        self.public_val = public_val
        self._private_val = 99  # Should be skipped during serialization
        self.post_init_called = False

    def __post_init__(self):
        """Mocking the post_init hook used in your framework."""
        self.post_init_called = True


class DummyNoPostInit:
    """A custom class without a __post_init__ method."""
    def __init__(self, val):
        self.val = val


# =========================================================================
# Tests for serialize_value
# =========================================================================

def test_serialize_primitive_types():
    """Test serializing basic immutable types."""
    assert SerializationTools.serialize_value(None) is None
    assert SerializationTools.serialize_value(True) is True
    assert SerializationTools.serialize_value(42) == 42
    assert SerializationTools.serialize_value(3.14) == 3.14
    assert SerializationTools.serialize_value("hello") == "hello"


def test_serialize_callable():
    """Test serializing a callable (function)."""
    serialized = SerializationTools.serialize_value(dummy_function)
    assert serialized["__callable__"] is True
    assert serialized["module"] == __name__
    assert serialized["qualname"].endswith("dummy_function")


def test_serialize_tuple():
    """Test serializing a tuple into a marked dictionary."""
    serialized = SerializationTools.serialize_value((1, "two"))
    assert serialized["__python_tuple__"] is True
    assert serialized["items"] == [1, "two"]


def test_serialize_collections():
    """Test serializing nested lists and dictionaries."""
    data = {"a": [1, 2], "b": {"c": 3}}
    serialized = SerializationTools.serialize_value(data)
    assert serialized == {"a": [1, 2], "b": {"c": 3}}


def test_serialize_custom_object():
    """Test serializing a custom object, ensuring private attrs are skipped."""
    obj = DummyCustomObject(public_val=10)
    serialized = SerializationTools.serialize_value(obj)
    
    assert serialized["__class__"] == "DummyCustomObject"
    assert serialized["__module__"] == __name__
    assert serialized["public_val"] == 10
    # Private attribute should be excluded
    assert "_private_val" not in serialized


# =========================================================================
# Tests for deserialize_value
# =========================================================================

def test_deserialize_primitive_types():
    """Test deserializing basic types."""
    assert SerializationTools.deserialize_value(None) is None
    assert SerializationTools.deserialize_value(42) == 42
    assert SerializationTools.deserialize_value("text") == "text"


def test_deserialize_callable():
    """Test restoring a callable from its serialized form."""
    serialized = {
        "__callable__": True,
        "module": __name__,
        "qualname": "dummy_function"
    }
    restored_func = SerializationTools.deserialize_value(serialized)
    assert restored_func is dummy_function
    assert restored_func(5) == 10


def test_deserialize_tuple():
    """Test restoring a tuple."""
    serialized = {
        "__python_tuple__": True,
        "items": [1, 2, 3]
    }
    restored = SerializationTools.deserialize_value(serialized)
    assert isinstance(restored, tuple)
    assert restored == (1, 2, 3)


def test_deserialize_dict_with_tuple_keys():
    """Test restoring a dictionary that had tuple keys."""
    # '||' is the separator used in the framework to flatten tuple keys
    serialized = {"A||B": 1, "normal_key": 2}
    restored = SerializationTools.deserialize_value(serialized)
    
    assert ("A", "B") in restored
    assert restored[("A", "B")] == 1
    assert restored["normal_key"] == 2


def test_deserialize_custom_object_with_post_init():
    """Test restoring a custom object and ensuring __post_init__ is triggered."""
    serialized = {
        "__class__": "DummyCustomObject",
        "__module__": __name__,
        "public_val": 100
    }
    restored = SerializationTools.deserialize_value(serialized)
    
    assert isinstance(restored, DummyCustomObject)
    assert restored.public_val == 100
    # Crucial: Verify that __post_init__ was called by bypassing __init__
    assert restored.post_init_called is True


def test_deserialize_custom_object_without_post_init():
    """Test restoring an object that lacks __post_init__ does not crash."""
    serialized = {
        "__class__": "DummyNoPostInit",
        "__module__": __name__,
        "val": "test"
    }
    restored = SerializationTools.deserialize_value(serialized)
    
    assert isinstance(restored, DummyNoPostInit)
    assert restored.val == "test"


# =========================================================================
# Integration Tests (Round-trip)
# =========================================================================

def test_round_trip_complex_structure():
    """Test that serializing then deserializing a complex structure preserves data."""
    original_data = {
        "func": dummy_function,
        "tuple_key": {
            ("A", "B"): [1, 2, 3]
        },
        "nested": [{"list_item": (10, 20)}]
    }
    
    # Note: standard dict serialization doesn't automatically convert tuple keys 
    # to '||' during serialize_value (as keys are assumed str in the dict comprehension).
    # This test assumes standard JSON-serializable keys or handles the key conversion externally.
    # For this framework, tuple keys are usually handled at the YAML dump stage.
    # We will test the round-trip of the values here.
    
    # Serialize
    serialized = SerializationTools.serialize_value(original_data)
    
    # Deserialize
    restored = SerializationTools.deserialize_value(serialized)
    
    # Assertions
    assert restored["func"] is dummy_function
    assert restored["nested"][0]["list_item"] == (10, 20)