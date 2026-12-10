# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.utils.serialization_tools module.
Validates recursive serialization and deserialization of complex Python objects.
"""
import pytest
import functools
from mfwsi.core.serialization_tools import SerializationTools
from mfwsi.communication.io.dynamic_function import DynamicFunction
from mfwsi.core.template_base import TemplateBase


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

class DummyTemplate(TemplateBase):
    def __init__(self, name=None):
        self.name = name
        self._restored_via_from_state = False

    @classmethod
    def from_state(cls, state: dict):
        instance = cls(name=state.get("name"))
        instance._restored_via_from_state = True
        return instance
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
    """Test serializing a standard callable (function)."""
    serialized = SerializationTools.serialize_value(dummy_function)
    assert serialized["__callable__"] is True
    assert serialized["module"] == __name__
    assert serialized["qualname"].endswith("dummy_function")


def test_serialize_unserializable_callable_raises():
    """
    Callables lacking __qualname__ (like functools.partial) should raise ValueError.
    Note: Python lambdas DO have __qualname__ ('<lambda>'), so they won't raise 
    here, but will fail during deserialization.
    """
    partial_func = functools.partial(dummy_function, 2)
    assert callable(partial_func)
    assert not hasattr(partial_func, '__qualname__')
    
    with pytest.raises(ValueError, match="Cannot serialize callable"):
        SerializationTools.serialize_value(partial_func)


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


@pytest.mark.skipif(DynamicFunction is None, reason="DynamicFunction not available")
def test_serialize_dynamic_function():
    """Test DynamicFunction serialization (highest priority branch)."""
    # DynamicFunction expects dependencies as [(alias, module_path, ...), ...]
    df = DynamicFunction(
        code="result = x + 1",
        dependencies=[("dummy_function", __name__)]
    )
    serialized = SerializationTools.serialize_value(df)

    assert serialized["__dynamic_function__"] is True
    assert serialized["code"] == "result = x + 1"
    # dependencies are serialized as a list of serialized callables or raw values
    assert isinstance(serialized["dependencies"], list)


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
    """Test restoring a dictionary that had tuple keys flattened with '||'."""
    serialized = {"A||B": 1, "normal_key": 2}
    restored = SerializationTools.deserialize_value(serialized)
    
    assert ("A", "B") in restored
    assert restored[("A", "B")] == 1
    assert restored["normal_key"] == 2


def test_string_key_containing_separator_edge_case():
    """
    EDGE CASE: A normal string key containing '||' will be incorrectly
    converted to a tuple during deserialization. This test documents
    the current behavior (potential bug/design trade-off).
    """
    serialized = {"a||b": "value"}
    restored = SerializationTools.deserialize_value(serialized)
    
    # Current implementation WILL convert this to tuple ("a", "b")
    assert ("a", "b") in restored
    assert "a||b" not in restored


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


@pytest.mark.skipif(TemplateBase is None, reason="TemplateBase not available")
def test_deserialize_template_base_subclass():
    """TemplateBase subclasses must use from_state, not __new__+setattr."""
    serialized = {
        "__class__": "DummyTemplate",
        "__module__": __name__,
        "name": "test_tpl"
    }
    restored = SerializationTools.deserialize_value(serialized)
    
    assert isinstance(restored, DummyTemplate)
    assert restored.name == "test_tpl"
    # Verify it went through from_state and not standard __new__ + setattr
    assert getattr(restored, "_restored_via_from_state", False) is True


@pytest.mark.skipif(DynamicFunction is None, reason="DynamicFunction not available")
def test_deserialize_dynamic_function():
    """Test DynamicFunction deserialization restores code and dependencies."""
    serialized = {
        "__dynamic_function__": True,
        "code": "result = x * 3",
        "dependencies": [("dummy_function", __name__)]
    }
    restored = SerializationTools.deserialize_value(serialized)

    assert isinstance(restored, DynamicFunction)
    assert restored.code == "result = x * 3"
    # Verify dependency was correctly restored as a callable
    assert len(restored.dependencies) == 1


# =========================================================================
# Integration Tests (Round-trip)
# =========================================================================

def test_round_trip_complex_structure():
    """Test that serializing then deserializing a complex structure preserves data."""
    original_data = {
        "func": dummy_function,
        "tuple_key_dict": {
            ("A", "B"): [1, 2, 3]
        },
        "nested": [{"list_item": (10, 20)}]
    }
    
    # Serialize
    serialized = SerializationTools.serialize_value(original_data)
    
    # Deserialize
    restored = SerializationTools.deserialize_value(serialized)
    
    # Assertions
    assert restored["func"] is dummy_function
    
    # Verify tuple keys survived the round-trip
    assert ("A", "B") in restored["tuple_key_dict"]
    assert restored["tuple_key_dict"][("A", "B")] == [1, 2, 3]
    
    # Verify nested tuples survived
    assert restored["nested"][0]["list_item"] == (10, 20)
    assert isinstance(restored["nested"][0]["list_item"], tuple)


def test_round_trip_nested_tuples_in_lists():
    """Tuples nested inside lists must be preserved through round-trip."""
    original = [(1, 2), [3, (4, 5)]]
    
    serialized = SerializationTools.serialize_value(original)
    restored = SerializationTools.deserialize_value(serialized)
    
    assert restored == original
    assert isinstance(restored[0], tuple)
    assert isinstance(restored[1][1], tuple)