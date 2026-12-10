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
        # Defensive initialization in case base class does not create _attr_types
        if not hasattr(self, '_attr_types'):
            self._attr_types = {}
        self._attr_types['inputs'] = inputs or []

        # Create input attributes on the instance so hasattr() works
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

    registry.register_acquire("SubModule", acquire_keys)

    assert "SubModule" in registry.acquire_requests
    assert registry.acquire_requests["SubModule"] == acquire_keys

    # Corresponding publish request should be auto-registered
    assert "SourceMod" in registry.publish_requests
    assert "outflow" in registry.publish_requests["SourceMod"]


def test_register_acquire_invalid_input(registry):
    """Test that registering an acquire key for a non-input attribute raises ValueError."""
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
    registry.register_publish("ModA", ["var2", "var3"])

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

def test_validate_and_populate(registry, capfd):
    """Test pre-population publishes existing attrs and warns about missing ones."""
    registry.publish_requests = {"SubModule": ["test_attr", "missing_attr"]}

    registry.validate_and_populate()

    # Verify warning is printed for the missing attribute
    captured = capfd.readouterr()
    assert "missing_attr" in captured.out
    assert "must be published explicitly" in captured.out

    bb = registry._bulletinboard
    registry._composite_module.sub_mod.publish.assert_any_call(
        ("SubModule", "test_attr"), 100.0, bulletinboard=bb
    )
    registry._composite_module.sub_mod.publish.assert_any_call(
        ("SubModule", "missing_attr"), None, bulletinboard=bb
    )


def test_execute_acquire(registry):
    """Test that execute_acquire pulls registered inputs from the parent board."""
    registry.acquire_requests = {
        "SubModule": {("SourceMod", "outflow"): "inflow"}
    }

    registry.execute_acquire("SubModule")

    registry._composite_module.sub_mod.acquire.assert_called_once_with(
        ("SourceMod", "outflow"),
        receive_attr="inflow",
        bulletinboard=registry._bulletinboard,
    )


def test_execute_publish(registry):
    """Test that execute_publish pushes registered outputs to the parent board."""
    registry.publish_requests = {"SubModule": ["test_attr"]}

    registry.execute_publish("SubModule")

    registry._composite_module.sub_mod.publish.assert_called_once_with(
        ("SubModule", "test_attr"), 100.0,
        bulletinboard=registry._bulletinboard,
    )