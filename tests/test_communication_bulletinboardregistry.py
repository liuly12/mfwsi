# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.communication_registry module.
Validates communication mapping, module resolution, and bulletin board execution.
"""
import pytest
from unittest.mock import MagicMock
from mfwsi.communication.bulletin_board_registry import BulletinBoardRegistry
from mfwsi.structure.module import Module


# =========================================================================
# Mock Classes
# =========================================================================

class MockModule(Module):
    """A mock module for testing communication registry."""
    def __init__(self, name, inputs=None):
        super().__init__(name=name)
        self._attr_types['inputs'] = inputs or []
        
        # FIX: Actually create the input attributes on the instance so hasattr() works
        for input_name in self._attr_types['inputs']:
            setattr(self, input_name, None)
            
        self.publish = MagicMock()
        self.acquire = MagicMock()
        self.test_attr = 100.0

class MockCompositeModule(MockModule):
    """A mock composite module containing a sub-module index."""
    def __init__(self, name="TestComposite"):
        super().__init__(name=name)
        self._module_index = {}
        self.sub_mod = MockModule("SubModule", inputs=["inflow"])
        self._module_index["SubModule"] = self.sub_mod


# =========================================================================
# Fixtures
# =========================================================================

@pytest.fixture
def registry():
    """Returns a BulletinBoardRegistry initialized with a mock composite module."""
    bb = {}
    comp = MockCompositeModule()
    return BulletinBoardRegistry(bulletinboard=bb, composite_module=comp)

# =========================================================================
# Tests for Registration
# =========================================================================

def test_register_acquire_success(registry):
    """Test successful registration of acquire keys."""
    acquire_keys = {("SourceMod", "outflow"): "inflow"}
    
    # Register for sub-module
    registry.register_acquire("SubModule", acquire_keys)
    
    # Assertions
    assert "SubModule" in registry.acquire_requests
    assert registry.acquire_requests["SubModule"] == acquire_keys
    
    # It should automatically register the corresponding publish request
    assert "SourceMod" in registry.publish_requests
    assert "outflow" in registry.publish_requests["SourceMod"]


def test_register_acquire_invalid_input(registry):
    """Test that registering an acquire key for a non-input attribute raises ValueError."""
    # "test_attr" is not in SubModule's inputs list
    acquire_keys = {("SourceMod", "outflow"): "test_attr"}
    
    with pytest.raises(ValueError, match="is not declared as an input"):
        registry.register_acquire("SubModule", acquire_keys)


def test_register_acquire_missing_attribute(registry):
    """Test that registering an acquire key for a missing attribute raises KeyError."""
    acquire_keys = {("SourceMod", "outflow"): "non_existent_attr"}
    
    with pytest.raises(KeyError, match="has no attribute"):
        registry.register_acquire("SubModule", acquire_keys)


def test_register_publish_success(registry):
    """Test registering publish attributes manually."""
    registry.register_publish("ModA", ["var1", "var2"])
    registry.register_publish("ModA", ["var2", "var3"]) # Add duplicate and new
    
    assert registry.publish_requests["ModA"] == ["var1", "var2", "var3"]


# =========================================================================
# Tests for Module Resolution
# =========================================================================

def test_resolve_module_self(registry):
    """Test resolving the composite module itself by class name."""
    comp_name = registry._composite_module.__class__.__name__
    resolved = registry.resolve_module(comp_name)
    assert resolved is registry._composite_module


def test_resolve_module_submodule(registry):
    """Test resolving a sub-module by its name."""
    resolved = registry.resolve_module("SubModule")
    assert resolved is registry._composite_module.sub_mod


def test_resolve_module_not_found(registry):
    """Test resolving a non-existent module raises KeyError."""
    with pytest.raises(KeyError, match="not found in CompositeModule"):
        registry.resolve_module("UnknownModule")


# =========================================================================
# Tests for Execution & Validation
# =========================================================================

def test_validate_and_populate(registry):
    """Test pre-populating the bulletin board with initial module values."""
    registry.publish_requests = {"SubModule": ["test_attr", "missing_attr"]}
    
    # SubModule has 'test_attr' (value 100.0) but lacks 'missing_attr'
    registry.validate_and_populate()
    
    # Use assert_any_call because publish is called twice (once for test_attr, once for missing_attr)
    registry._composite_module.sub_mod.publish.assert_any_call(
        ("SubModule", "test_attr"), 100.0
    )
    
    # Verify publish was called for the missing attribute with None
    registry._composite_module.sub_mod.publish.assert_any_call(
        ("SubModule", "missing_attr"), None
    )


def test_execute_acquire(registry):
    """Test triggering data acquisition for a module."""
    registry.acquire_requests = {
        "SubModule": {("SourceMod", "outflow"): "inflow"}
    }
    
    registry.execute_acquire("SubModule")
    
    # Verify the sub-module's acquire method was called
    registry._composite_module.sub_mod.acquire.assert_called_once_with(
        ("SourceMod", "outflow"), receive_attr="inflow"
    )


def test_execute_publish(registry):
    """Test triggering data publication for a module."""
    registry.publish_requests = {"SubModule": ["test_attr"]}
    
    registry.execute_publish("SubModule")
    
    # Verify the sub-module's publish method was called with the correct value
    registry._composite_module.sub_mod.publish.assert_called_once_with(
        ("SubModule", "test_attr"), 100.0
    )