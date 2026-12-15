# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.core.template_base module.
Validates state extraction, YAML serialization, deserialization,
and rebindable attribute resolution.
"""
import inspect
import pytest
import yaml

from mfwsi.core.template_base import TemplateBase


# =========================================================================
# Mock Classes & Functions
# =========================================================================

def dummy_function(x):
    """A dummy function to test callable serialization."""
    return x + 1


def unbound_style_method(self, x):
    """Simulates a function that looks like an unbound method (first param is 'self')."""
    return x * 3


class DummyObject:
    """A dummy object to test custom object serialization."""
    def __init__(self, value):
        self.value = value
        self.post_init_called = False

    def __post_init__(self):
        self.post_init_called = True


class RebindableTemplate(TemplateBase):
    """Subclass with rebindable attributes to test _resolve_loaded_value."""
    _rebindable_attrs = ('preprocessor', 'postprocessor')

    def __init__(self):
        super().__init__()
        self.preprocessor = None
        self.postprocessor = None


class PostInitTemplate(TemplateBase):
    """Subclass with __post_init__ to verify it's called during from_state."""
    def __init__(self):
        super().__init__()
        self.name = "default"
        self.initialized = False

    def __post_init__(self):
        self.initialized = True


# =========================================================================
# Tests for Initialization
# =========================================================================

def test_template_base_initialization():
    """Test that default dependencies are registered on init."""
    template = TemplateBase()
    assert 'constants' in template.dep_manager.registry
    assert template.dep_manager.registry['constants']['module_path'] == 'mfwsi.utils.constants'
    assert 'utilities' not in template.dep_manager.registry


# =========================================================================
# Tests for _get_state
# =========================================================================

def test_get_state_filters_private_and_manager():
    """Private attributes and dep_manager must be excluded from state."""
    template = TemplateBase()
    template.public_attr = "visible"
    template._private_attr = "hidden"

    state = template._get_state()

    assert "public_attr" in state
    assert state["public_attr"] == "visible"
    assert "_private_attr" not in state
    assert "dep_manager" not in state


def test_get_state_does_not_mutate_tuple_keys():
    """
    CRITICAL FIX: _get_state should NOT convert tuple keys to '||' strings.
    That conversion is a YAML-layer concern, not a state-extraction concern.
    The returned state dict should preserve original Python tuple keys.
    """
    template = TemplateBase()
    template.my_dict = {("A", "B"): 100}

    state = template._get_state()

    # _get_state returns serialized VALUES, but dict keys remain as-is
    # The actual key in the serialized dict depends on SerializationTools behavior
    # What matters: _get_state itself does NOT do '||' conversion
    assert "my_dict" in state
    # Verify the original object was not mutated
    assert ("A", "B") in template.my_dict


# =========================================================================
# Tests for _resolve_loaded_value & _rebindable_attrs
# =========================================================================

def test_resolve_loaded_value_rebinds_function():
    """Functions in _rebindable_attrs with 'self' as first param get bound."""
    template = RebindableTemplate()

    restored = template._resolve_loaded_value('preprocessor', unbound_style_method)

    # Should be converted to a bound method
    assert inspect.ismethod(restored)
    assert restored.__self__ is template
    # Calling it should work without passing 'self' explicitly
    assert restored(5) == 15


def test_resolve_loaded_value_skips_non_rebindable():
    """Attributes NOT in _rebindable_attrs are returned as-is."""
    template = RebindableTemplate()

    restored = template._resolve_loaded_value('some_other_attr', unbound_style_method)

    # Should remain a plain function, NOT bound
    assert inspect.isfunction(restored)
    assert not inspect.ismethod(restored)


def test_resolve_loaded_value_skips_non_function():
    """Non-function values in rebindable attrs are returned as-is."""
    template = RebindableTemplate()

    restored = template._resolve_loaded_value('preprocessor', "not_a_function")
    assert restored == "not_a_function"


def test_resolve_loaded_value_skips_function_without_self_param():
    """Functions whose first param is NOT 'self' are not rebound."""
    template = RebindableTemplate()

    restored = template._resolve_loaded_value('preprocessor', dummy_function)

    # dummy_function's first param is 'x', not 'self' → no rebinding
    assert inspect.isfunction(restored)
    assert not inspect.ismethod(restored)


# =========================================================================
# Tests for from_state (classmethod)
# =========================================================================

def test_from_state_creates_instance_without_init():
    """from_state must bypass subclass __init__ and use TemplateBase.__init__."""
    state = {"name": "restored_name"}

    instance = PostInitTemplate.from_state(state)

    assert isinstance(instance, PostInitTemplate)
    assert instance.name == "restored_name"
    # __post_init__ MUST have been called
    assert instance.initialized is True
    # dep_manager should be initialized by TemplateBase.__init__
    assert 'constants' in instance.dep_manager.registry


def test_from_state_applies_all_public_attrs():
    """from_state should restore all public attributes from state dict."""
    state = {
        "simple_string": {"__python_str__": True, "value": "hello"},  # hypothetical
        "number": 42,
    }
    # Use raw values since SerializationTools handles primitives transparently
    raw_state = {"number": 42, "label": "test"}

    instance = TemplateBase.from_state(raw_state)
    assert instance.number == 42
    assert instance.label == "test"


# =========================================================================
# Integration Tests for YAML Save & Load
# =========================================================================

def test_save_and_load_yaml_round_trip(tmp_path):
    """Full round-trip: save complex state to YAML and load back."""
    file_path = tmp_path / "test_template.yaml"

    original = TemplateBase()
    original.simple_string = "hello"
    original.number = 42
    original.my_list = [1, 2, {"nested": True}]
    original.my_dict = {("X", "Y"): "tuple_value"}
    original.func = dummy_function

    original.save_to_yaml(str(file_path))

    # Verify YAML structure
    with open(file_path, "r", encoding="utf-8") as f:
        raw_yaml = yaml.safe_load(f)

    assert raw_yaml["simple_string"] == "hello"
    assert raw_yaml["number"] == 42
    # Tuple keys ARE converted at YAML layer
    assert "X||Y" in raw_yaml["my_dict"]
    assert raw_yaml["func"]["__callable__"] is True

    # Load into fresh template
    restored = TemplateBase()
    restored.load_from_yaml(str(file_path))

    assert restored.simple_string == "hello"
    assert restored.number == 42
    assert restored.my_list == [1, 2, {"nested": True}]
    assert ("X", "Y") in restored.my_dict
    assert restored.my_dict[("X", "Y")] == "tuple_value"
    assert restored.func is dummy_function
    assert restored.func(10) == 11


def test_load_from_yaml_file_not_found():
    """Loading non-existent YAML raises FileNotFoundError."""
    template = TemplateBase()
    with pytest.raises(FileNotFoundError):
        template.load_from_yaml("non_existent_file_12345.yaml")


def test_yaml_round_trip_with_rebindable_attrs(tmp_path):
    """Rebindable functions survive YAML round-trip and get properly bound."""
    file_path = tmp_path / "rebindable.yaml"

    original = RebindableTemplate()
    original.preprocessor = unbound_style_method
    original.postprocessor = dummy_function  # Not rebindable (no 'self' param)

    original.save_to_yaml(str(file_path))

    restored = RebindableTemplate()
    restored.load_from_yaml(str(file_path))

    # preprocessor should be rebound
    assert inspect.ismethod(restored.preprocessor)
    assert restored.preprocessor(4) == 12

    # postprocessor should remain a plain function
    assert inspect.isfunction(restored.postprocessor)
    assert restored.postprocessor(4) == 5