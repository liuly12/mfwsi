# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.structure.module module.
Validates initialization, deferred expression resolution, behaviour execution, 
publish/acquire security mechanisms, strict time type validation, and explicit board injection.
"""
import pytest
from datetime import datetime, timedelta
from mfwsi.structure.module import Module
from mfwsi.utils import deferred_expression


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
        Module(name="Test", t=0, delta_t=3600)


def test_invalid_delta_t_type():
    """Test that passing a non-numeric 'delta_t' raises TypeError."""
    with pytest.raises(TypeError, match="'delta_t' must be a number"):
        Module(name="Test", t=datetime(2000, 1, 1), delta_t="3600s")


def test_module_deep_copy_of_config():
    """Test that the initial config is safely deep-copied."""
    original_kwargs = {"name": "Test", "nested": {"param": 1}, "t": datetime(2000, 1, 1)}
    mod = Module(**original_kwargs)
    
    original_kwargs["nested"]["param"] = 999
    assert mod._init_config["nested"]["param"] == 1


def test_behaviour_running_order_from_kwargs():
    """Test that behaviour_running_order can be injected via constructor."""
    mod = DummyBehaviourModule(
        name="Test",
        behaviour_running_order=["step_2", "step_1"]
    )
    mod._behaviours['running_behaviours'] = ["step_1", "step_2"]
    
    mod.run_behaviours()
    assert mod.execution_log == ["step_2", "step_1"]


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
    
    context = {"length": 10} 
    mod.resolve_expressions(context)
    
    assert mod.has_unresolved_expressions()
    assert not hasattr(mod, "area")


def test_resolve_expressions_incremental():
    """Test that deferred attrs resolve incrementally as context grows."""
    mod = Module(name="Test")
    mod._deferred_attrs.extend(["area", "volume"])
    
    class AreaExpr:
        depends = {"length", "width"}
        def evaluate(self, context):
            return context["length"] * context["width"]
    
    class VolumeExpr:
        depends = {"area", "height"}
        def evaluate(self, context):
            return context["area"] * context["height"]
    
    setattr(mod, "__deferred_area", AreaExpr())
    setattr(mod, "__deferred_volume", VolumeExpr())
    
    # First pass: only area can resolve
    mod.resolve_expressions({"length": 10, "width": 5})
    assert mod.area == 50
    assert mod.has_unresolved_expressions()
    assert "volume" in mod._deferred_attrs
    
    # Second pass: volume resolves using already-resolved area
    mod.resolve_expressions({"area": 50, "height": 3})
    assert mod.volume == 150
    assert not mod.has_unresolved_expressions()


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
    mod._behaviour_running_order = ["step_2"]
    
    with pytest.raises(ValueError, match="unregistered running behaviours"):
        mod.run_behaviours()


def test_run_behaviours_validation_only_once():
    """Test that running order validation happens only on first run."""
    mod = DummyBehaviourModule(name="Test")
    mod._behaviours['running_behaviours'] = ["step_1"]
    mod._behaviour_running_order = ["step_1"]
    
    mod.run_behaviours()
    assert hasattr(mod, '_states_validated')
    assert mod._states_validated is True
    
    # Second run should not re-validate (no error even if we tamper)
    mod.execution_log.clear()
    mod.run_behaviours()
    assert mod.execution_log == ["step_1"]


# =========================================================================
# Tests for Bulletin Board Communication (Publish / Acquire)
# =========================================================================

def test_publish_success():
    """Test publishing data to the internal bulletin board."""
    mod = Module(name="Test")
    mod._bulletinboard = {}
    
    mod.publish(("TestMod", "outflow"), 42.5)
    assert mod._bulletinboard[("TestMod", "outflow")] == 42.5


def test_publish_to_explicit_board():
    """Test publishing to an explicitly provided external bulletin board."""
    mod = Module(name="Test")
    external_board = {}
    
    mod.publish(("TestMod", "outflow"), 42.5, bulletinboard=external_board)
    
    assert external_board[("TestMod", "outflow")] == 42.5
    # Internal board should remain untouched
    assert mod._bulletinboard is None


def test_publish_no_bulletinboard():
    """Test that publishing without any bulletin board raises RuntimeError."""
    mod = Module(name="Test")
    
    with pytest.raises(RuntimeError, match="has no bulletin board assigned"):
        mod.publish(("TestMod", "outflow"), 42.5)


def test_acquire_success():
    """Test acquiring data and updating an input attribute from internal board."""
    mod = Module(name="Test")
    mod._bulletinboard = {("SourceMod", "runoff"): 10.0}
    mod._attr_types['inputs'].append("inflow")
    
    mod.acquire(("SourceMod", "runoff"), receive_attr="inflow")
    assert mod.inflow == 10.0


def test_acquire_from_explicit_board():
    """Test acquiring from an explicitly provided external bulletin board."""
    mod = Module(name="Test")
    mod._attr_types['inputs'].append("inflow")
    external_board = {("SourceMod", "runoff"): 99.0}
    
    mod.acquire(("SourceMod", "runoff"), receive_attr="inflow", bulletinboard=external_board)
    assert mod.inflow == 99.0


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
    """Test that acquiring without any bulletin board raises RuntimeError."""
    mod = Module(name="Test")
    
    with pytest.raises(RuntimeError, match="has no bulletin board assigned"):
        mod.acquire(("SourceMod", "runoff"), receive_attr="inflow")


# =========================================================================
# Tests for Time Advancement (step_time)
# =========================================================================

def test_step_time_success():
    """Test that step_time correctly advances the module's local time."""
    start_time = datetime(2000, 1, 1, 12, 0, 0)
    mod = Module(name="Test", t=start_time, delta_t=3600)
    
    mod.step_time()
    
    expected_time = start_time + timedelta(seconds=3600)
    assert mod.t == expected_time


def test_step_time_multiple_steps():
    """Test that consecutive step_time calls accumulate correctly."""
    start_time = datetime(2000, 1, 1, 0, 0, 0)
    mod = Module(name="Test", t=start_time, delta_t=1800)  # 30 min
    
    for _ in range(4):
        mod.step_time()
    
    assert mod.t == start_time + timedelta(seconds=7200)


def test_step_time_with_none_values():
    """Test that step_time safely does nothing if t or delta_t is None."""
    mod1 = Module(name="Test1", t=None, delta_t=3600)
    mod1.step_time()
    assert mod1.t is None
    
    mod2 = Module(name="Test2", t=datetime(2000, 1, 1), delta_t=None)
    mod2.step_time()
    assert mod2.t == datetime(2000, 1, 1)
    
    mod3 = Module(name="Test3", t=None, delta_t=None)
    mod3.step_time()
    assert mod3.t is None