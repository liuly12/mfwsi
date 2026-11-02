# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.template_base module.
Validates state extraction, YAML serialization, and deserialization of complex objects.
"""
import pytest
import yaml
from pathlib import Path

from mfwsi.design.template_base import TemplateBase


# =========================================================================
# Mock Classes & Functions
# =========================================================================

def dummy_function(x):
    """A dummy function to test callable serialization."""
    return x + 1


class DummyObject:
    """A dummy object to test custom object serialization."""
    def __init__(self, value):
        self.value = value
        self.post_init_called = False

    def __post_init__(self):
        self.post_init_called = True


# =========================================================================
# Tests for Initialization
# =========================================================================

def test_template_base_initialization():
    """Test that default dependencies are registered on init."""
    template = TemplateBase()
    
    # 'utilities' has been removed from the framework, so we only check 'constants'
    assert 'constants' in template.dep_manager.registry
    assert template.dep_manager.registry['constants']['module_path'] == 'mfwsi.utils.constants'
    
    # Ensure 'utilities' is NOT in the registry
    assert 'utilities' not in template.dep_manager.registry


# =========================================================================
# Tests for _get_state
# =========================================================================

def test_get_state_filters_private_and_manager():
    """Test that private attributes and dep_manager are excluded from the state."""
    template = TemplateBase()
    template.public_attr = "visible"
    template._private_attr = "hidden"
    
    state = template._get_state()
    
    assert "public_attr" in state
    assert state["public_attr"] == "visible"
    assert "_private_attr" not in state
    assert "dep_manager" not in state  # Crucial: dep_manager should be excluded


def test_get_state_tuple_keys():
    """Test that tuple keys (both top-level and nested) are converted to '||' joined strings."""
    template = TemplateBase()
    # Simulate a dictionary with a tuple key
    template.my_dict = {("A", "B"): 100, "nested": {("C", "D"): 200}}
    
    state = template._get_state()
    
    assert "my_dict" in state
    # Verify top-level tuple key conversion
    assert "A||B" in state["my_dict"]
    assert state["my_dict"]["A||B"] == 100
    # Verify nested tuple key conversion
    assert "C||D" in state["my_dict"]["nested"]
    assert state["my_dict"]["nested"]["C||D"] == 200


# =========================================================================
# Integration Tests for YAML Save & Load
# =========================================================================

def test_save_and_load_yaml_round_trip(tmp_path):
    """Test saving a complex state to YAML and loading it back."""
    file_path = tmp_path / "test_template.yaml"
    
    # 1. Setup original template
    original = TemplateBase()
    original.simple_string = "hello"
    original.number = 42
    original.my_list = [1, 2, {"nested": True}]
    # Tuple key
    original.my_dict = {("X", "Y"): "tuple_value"}
    # Custom object
    original.custom_obj = DummyObject(value="test")
    # Callable
    original.func = dummy_function
    
    # 2. Save to YAML
    original.save_to_yaml(str(file_path))
    
    # 3. Verify YAML file structure
    with open(file_path, "r", encoding="utf-8") as f:
        raw_yaml = yaml.safe_load(f)
        
    assert raw_yaml["simple_string"] == "hello"
    assert raw_yaml["number"] == 42
    # Verify tuple key converted to string in YAML
    assert "X||Y" in raw_yaml["my_dict"]
    # Verify custom object serialized
    assert raw_yaml["custom_obj"]["__class__"] == "DummyObject"
    assert raw_yaml["custom_obj"]["value"] == "test"
    # Verify callable serialized
    assert raw_yaml["func"]["__callable__"] is True
    
    # 4. Load into a fresh template
    restored = TemplateBase()
    restored.load_from_yaml(str(file_path))
    
    # 5. Assertions for restored state
    assert restored.simple_string == "hello"
    assert restored.number == 42
    assert restored.my_list == [1, 2, {"nested": True}]
    
    # Verify tuple key is restored
    assert ("X", "Y") in restored.my_dict
    assert restored.my_dict[("X", "Y")] == "tuple_value"
    
    # Verify custom object is restored and __post_init__ is called
    assert isinstance(restored.custom_obj, DummyObject)
    assert restored.custom_obj.value == "test"
    assert restored.custom_obj.post_init_called is True
    
    # Verify callable is restored
    assert restored.func is dummy_function
    assert restored.func(10) == 11


def test_load_from_yaml_file_not_found():
    """Test that loading a non-existent YAML raises FileNotFoundError."""
    template = TemplateBase()
    with pytest.raises(FileNotFoundError):
        template.load_from_yaml("non_existent_file_12345.yaml")