# -*- coding: utf-8 -*-
"""
Unit tests for core.structure.module module.
Validates initialization, deferred expression resolution, behaviour execution, 
publish/acquire security mechanisms, and strict time type validation.
"""
import pytest
from datetime import datetime, timedelta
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
# Tests for Initialization & Time Validation
# =========================================================================

def test_module_initialization():
    """Test basic initialization and default values with valid datetime."""
    start_time = datetime(2000, 1, 1, 12, 0, 0)
    mod = Module(name="TestMod", t=start_time, delta_t=3600)
    
    assert mod._name == "TestMod"
    assert mod.t == start_time
    assert mod.delta_t == 3600
    assert mod._bulletinboard is None
    assert len(mod._attr_types['inputs']) == 0
    assert len(mod._behaviours['running_behaviours']) == 0


def test_invalid_time_type():
    """Test that passing a non-datetime 't' raises TypeError during initialization."""
    with pytest.raises(TypeError, match="'t' must be a datetime object"):
        # Passing int instead of datetime
        Module(name="Test", t=0, delta_t=3600)


def test_invalid_delta_t_type():
    """Test that passing a non-numeric 'delta_t' raises TypeError."""
    with pytest.raises(TypeError, match="'delta_t' must be a number"):
        # Passing string instead of int/float
        Module(name="Test", t=datetime(2000, 1, 1), delta_t="3600s")


def test_module_deep_copy_of_config():
    """Test that the initial config is safely deep-copied."""
    original_kwargs = {"name": "Test", "nested": {"param": 1}, "t": datetime(2000, 1, 1)}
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
    mod._deferred_attrs.append("area")
    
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


# =========================================================================
# Tests for Time Advancement (step_time)
# =========================================================================

def test_step_time_success():
    """Test that step_time correctly advances the module's local time."""
    # Use a real datetime object for simulation time
    start_time = datetime(2000, 1, 1, 12, 0, 0)
    mod = Module(name="Test", t=start_time, delta_t=3600)  # delta_t is 1 hour in seconds
    
    mod.step_time()
    
    expected_time = start_time + timedelta(seconds=3600)
    assert mod.t == expected_time


def test_step_time_with_none_values():
    """Test that step_time safely does nothing if t or delta_t is None."""
    # Case 1: t is None (Valid since no type check is triggered if it's None)
    mod1 = Module(name="Test1", t=None, delta_t=3600)
    mod1.step_time()
    assert mod1.t is None
    
    # Case 2: delta_t is None
    mod2 = Module(name="Test2", t=datetime(2000, 1, 1), delta_t=None)
    mod2.step_time()
    assert mod2.t == datetime(2000, 1, 1)
    
    # Case 3: Both are None
    mod3 = Module(name="Test3", t=None, delta_t=None)
    mod3.step_time()
    assert mod3.t is None