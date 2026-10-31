# -*- coding: utf-8 -*-
"""
Unit tests for core.structure.module module.
Validates initialization, deferred expression resolution, behaviour execution, 
and publish/acquire security mechanisms.
"""
import pytest
from core.structure.module import Module
from core.utils import deferred_expression


# =========================================================================
# Fixtures & Mock Classes
# =========================================================================

class DummyBehaviourModule(Module):
    """A test subclass to simulate physical behaviours."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.execution_log = []

    def step_1(self):
        self.execution_log.append("step_1")

    def step_2(self):
        self.execution_log.append("step_2")


# =========================================================================
# Tests for Initialization
# =========================================================================

def test_module_initialization():
    """Test basic initialization and default values."""
    mod = Module(name="TestMod", t=0, delta_t=3600)
    
    assert mod._name == "TestMod"
    assert mod.t == 0
    assert mod.delta_t == 3600
    assert mod._bulletinboard is None
    assert len(mod._attr_types['inputs']) == 0
    assert len(mod._behaviours['running_behaviours']) == 0


def test_module_deep_copy_of_config():
    """Test that the initial config is safely deep-copied."""
    original_kwargs = {"name": "Test", "nested": {"param": 1}}
    mod = Module(**original_kwargs)
    
    # Modify the original dictionary
    original_kwargs["nested"]["param"] = 999
    
    # The module's internal config should remain unchanged due to deep_copy
    assert mod._init_config["nested"]["param"] == 1


# =========================================================================
# Tests for Deferred Expression Resolution
# =========================================================================

def test_has_unresolved_expressions():
    """Test the detection of unresolved deferred expressions."""
    mod = Module(name="Test")
    assert not mod.has_unresolved_expressions()
    
    mod._deferred_attrs.append("test_attr")
    assert mod.has_unresolved_expressions()


def test_resolve_expressions_success():
    """Test successfully resolving a deferred expression."""
    mod = Module(name="Test")
    # Manually set up a deferred expression attribute
    mod._deferred_attrs.append("area")
    
    # Create a mock expression object
    class MockExpr:
        depends = {"length", "width"}
        def evaluate(self, context):
            return context["length"] * context["width"]
            
    setattr(mod, "__deferred_area", MockExpr())
    
    context = {"length": 10, "width": 5}
    mod.resolve_expressions(context)
    
    assert mod.area == 50
    assert not mod.has_unresolved_expressions()


def test_resolve_expressions_missing_context():
    """Test that attributes remain deferred if context is incomplete."""
    mod = Module(name="Test")
    mod._deferred_attrs.append("area")
    
    class MockExpr:
        depends = {"length", "width"}
        def evaluate(self, context):
            return 0
    
    setattr(mod, "__deferred_area", MockExpr())
    
    # Provide incomplete context
    context = {"length": 10} 
    mod.resolve_expressions(context)
    
    # Should still be deferred, and 'area' should not be set
    assert mod.has_unresolved_expressions()
    assert not hasattr(mod, "area")


def test_resolve_expressions_error():
    """Test that evaluation errors raise a wrapped ValueError."""
    mod = Module(name="Test")
    mod._deferred_attrs.append("area")
    
    class FailingExpr:
        depends = {"length"}
        def evaluate(self, context):
            raise deferred_expression.ExpressionError("Math error")
            
    setattr(mod, "__deferred_area", FailingExpr())
    
    with pytest.raises(ValueError, match="Deferred initialization failed"):
        mod.resolve_expressions({"length": 10})


# =========================================================================
# Tests for Behaviour Execution
# =========================================================================

def test_run_behaviours_success():
    """Test executing behaviours in the correct order."""
    mod = DummyBehaviourModule(name="Test")
    mod._behaviours['running_behaviours'] = ["step_1", "step_2"]
    mod._behaviour_running_order = ["step_2", "step_1"]
    
    mod.run_behaviours()
    
    # Execution should follow the running_order, not the definition order
    assert mod.execution_log == ["step_2", "step_1"]


def test_run_behaviours_invalid_order():
    """Test that unregistered behaviours in the running order raise an error."""
    mod = DummyBehaviourModule(name="Test")
    mod._behaviours['running_behaviours'] = ["step_1"]
    mod._behaviour_running_order = ["step_2"]  # step_2 is not registered
    
    with pytest.raises(ValueError, match="unregistered running behaviours"):
        mod.run_behaviours()


# =========================================================================
# Tests for Bulletin Board Communication (Publish / Acquire)
# =========================================================================

def test_publish_success():
    """Test publishing data to the bulletin board."""
    mod = Module(name="Test")
    mod._bulletinboard = {}  # Simulate injection
    
    mod.publish(("TestMod", "outflow"), 42.5)
    
    assert mod._bulletinboard[("TestMod", "outflow")] == 42.5


def test_publish_no_bulletinboard():
    """Test that publishing without a bulletin board raises RuntimeError."""
    mod = Module(name="Test")
    
    with pytest.raises(RuntimeError, match="has no bulletin board assigned"):
        mod.publish(("TestMod", "outflow"), 42.5)


def test_acquire_success():
    """Test acquiring data and updating an input attribute."""
    mod = Module(name="Test")
    mod._bulletinboard = {("SourceMod", "runoff"): 10.0}
    mod._attr_types['inputs'].append("inflow")  # Must declare as input
    
    mod.acquire(("SourceMod", "runoff"), receive_attr="inflow")
    
    assert mod.inflow == 10.0


def test_acquire_permission_error():
    """Test that acquiring into a non-input attribute is blocked."""
    mod = Module(name="Test")
    mod._bulletinboard = {("SourceMod", "runoff"): 10.0}
    mod._attr_types['inputs'].append("inflow")
    
    # Try to acquire into "state_var" which is not an input
    with pytest.raises(PermissionError, match="is not declared as an input"):
        mod.acquire(("SourceMod", "runoff"), receive_attr="state_var")


def test_acquire_missing_key():
    """Test that acquiring a non-existent key raises KeyError."""
    mod = Module(name="Test")
    mod._bulletinboard = {}
    mod._attr_types['inputs'].append("inflow")
    
    with pytest.raises(KeyError, match="failed to acquire"):
        mod.acquire(("SourceMod", "runoff"), receive_attr="inflow")


def test_acquire_no_bulletinboard():
    """Test that acquiring without a bulletin board raises RuntimeError."""
    mod = Module(name="Test")
    
    with pytest.raises(RuntimeError, match="has no bulletin board assigned"):
        mod.acquire(("SourceMod", "runoff"), receive_attr="inflow")