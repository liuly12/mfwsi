# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.utils.deferred_expression module.
Validates deferred expression evaluation, error handling, security sandboxing,
and context resolution mechanics.
"""
import pytest
import math
from mfwsi.utils.deferred_expression import (
    DeferredExpr,
    ExpressionError,
    resolve_path_from,
    build_context
)


# =========================================================================
# Tests for DeferredExpr Evaluation
# =========================================================================

def test_basic_expression_evaluation():
    """Test basic arithmetic evaluation with single/multiple expression variables."""
    expr = DeferredExpr("{self.area} * {self.depth}", variables={"self.area", "self.depth"})
    context = {"self.area": 100, "self.depth": 2.5}

    result = expr.evaluate(context)
    assert result == 250.0
    assert isinstance(result, float)


def test_string_variable_evaluation():
    """Test that string expression variables are properly handled via repr()."""
    expr = DeferredExpr("{self.prefix} + 'Module'", variables={"self.prefix"})
    context = {"self.prefix": "Test_"}

    result = expr.evaluate(context)
    assert result == "Test_Module"


def test_math_and_builtins_evaluation():
    """Test that safe builtins and the math module are accessible."""
    expr = DeferredExpr("math.sqrt({self.area}) + abs(-5) + max(1, 10)", variables={"self.area"})
    context = {"self.area": 100}

    result = expr.evaluate(context)
    assert result == (10.0 + 5 + 10)


def test_extra_namespace():
    """Test that users can inject custom functions into the evaluation context."""
    def custom_func(x):
        return x * 10

    expr = DeferredExpr("custom_func({self.val})", variables={"self.val"})
    context = {"self.val": 5}

    result = expr.evaluate(context, extra_namespace={"custom_func": custom_func})
    assert result == 50


def test_missing_variables():
    """Test that missing expression variables raise ExpressionError."""
    expr = DeferredExpr("{self.a} + {self.b}", variables={"self.a", "self.b"})
    context = {"self.a": 10}  # Missing the 'self.b' variable

    with pytest.raises(ExpressionError, match="missing variables"):
        expr.evaluate(context)


def test_invalid_syntax():
    """Test that invalid Python syntax raises ExpressionError."""
    expr = DeferredExpr("1 + ", variables=set())

    with pytest.raises(ExpressionError, match="evaluation failed"):
        expr.evaluate({})


def test_evaluate_empty_variables_set():
    """Test evaluation when variables set is empty (no placeholder replacement needed)."""
    expr = DeferredExpr("1 + 2 * 3", variables=set())
    result = expr.evaluate({})
    assert result == 7


def test_evaluate_repr_handles_special_types():
    """Test that repr() correctly serializes non-trivial types like tuples and None."""
    expr = DeferredExpr("{self.tup}[0] + {self.none_val}", variables={"self.tup", "self.none_val"})
    context = {"self.tup": (10, 20), "self.none_val": None}

    # repr((10,20)) -> '(10, 20)', repr(None) -> 'None'
    # Expression becomes: (10, 20)[0] + None → TypeError wrapped in ExpressionError
    with pytest.raises(ExpressionError, match="evaluation failed"):
        expr.evaluate(context)


def test_extra_namespace_overrides_default():
    """Test that extra_namespace can override default safe builtins (e.g., abs)."""
    def fake_abs(x):
        return -999

    expr = DeferredExpr("abs(-5)", variables=set())
    result = expr.evaluate({}, extra_namespace={"abs": fake_abs})
    assert result == -999


# =========================================================================
# Tests for Security Sandboxing
# =========================================================================

def test_security_import_blocked():
    """Test that the eval sandbox prevents malicious imports written in the expression."""
    expr = DeferredExpr("__import__('os').system('echo test')", variables=set())

    with pytest.raises(ExpressionError, match="evaluation failed"):
        expr.evaluate({})


def test_security_builtins_blocked():
    """Test that builtins like open() are blocked within the eval context."""
    expr = DeferredExpr("open('test.txt', 'w')", variables=set())

    with pytest.raises(ExpressionError, match="evaluation failed"):
        expr.evaluate({})


def test_variable_injection_safe():
    """Test that passing a malicious string via a variable is treated safely as a literal."""
    expr = DeferredExpr("{cmd}", variables={"cmd"})
    context = {"cmd": "__import__('os')"}

    result = expr.evaluate(context)
    assert result == "__import__('os')"


# =========================================================================
# Mocks for Context Resolution Tests
# =========================================================================

class MockCompositeModule:
    """A mock class simulating a CompositeModule for path traversal."""
    def __init__(self, name="Root"):
        self._name = name
        self.val = 100
        # Add nested_composite to static modules
        self._defined_modules = {'static': ['mod_a', 'mod_b', 'nested_composite'], 'dynamic': []}
        self.mod_a = MockLeafModule()

        if name == "Root":
            self.nested_composite = MockCompositeModule("Nested")


class MockLeafModule:
    """A mock class simulating a standard leaf Module."""
    def __init__(self):
        self.depth = 5
        self.items = [10, 20, 30]


# =========================================================================
# Tests for resolve_path_from
# =========================================================================

def test_resolve_path_from_direct_attribute():
    """Test resolving a direct attribute from an object."""
    obj = MockLeafModule()
    result = resolve_path_from(obj, ["depth"], "mod_a.depth")
    assert result == 5


def test_resolve_path_from_list_index():
    """Test resolving an index within a list."""
    obj = MockLeafModule()
    result = resolve_path_from(obj, ["items", "1"], "mod_a.items.1")
    assert result == 20


def test_resolve_path_from_traversal_composite():
    """Test traversing through a nested CompositeModule."""
    obj = MockCompositeModule()
    result = resolve_path_from(obj, ["nested_composite", "val"], "self.nested_composite.val")
    assert result == 100


def test_resolve_path_from_missing_attribute():
    """Test that missing attributes raise AttributeError."""
    obj = MockLeafModule()
    with pytest.raises(AttributeError, match="Attribute 'invalid' not found"):
        resolve_path_from(obj, ["invalid"], "mod_a.invalid")


def test_resolve_path_from_index_out_of_range():
    """Test that out-of-bounds list indices raise IndexError."""
    obj = MockLeafModule()
    with pytest.raises(IndexError, match="Index 5 out of range"):
        resolve_path_from(obj, ["items", "5"], "mod_a.items.5")


def test_resolve_path_from_attribute_on_leaf_value():
    """
    Test that a path continuing past a scalar leaf value fails with a clear
    AttributeError.
    """
    obj = MockLeafModule()
    with pytest.raises(AttributeError, match="Attribute 'sub_attr' not found at 'depth.sub_attr'"):
        resolve_path_from(obj, ["depth", "sub_attr"], "mod_a.depth.sub_attr")


def test_resolve_path_from_traversal_into_leaf_module():
    """
    Test that traversing through a leaf module (which has no _defined_modules)
    is allowed, as long as the target attribute exists.
    """
    class Vegetation:
        def __init__(self):
            self.rooting_depth = 1.0

    class Root:
        def __init__(self):
            self.vegetation = Vegetation()

    result = resolve_path_from(Root(), ["vegetation", "rooting_depth"], "self.vegetation.rooting_depth")
    assert result == 1.0


# =========================================================================
# Tests for build_context
# =========================================================================

def test_build_context_self_variables():
    """Test building context using 'self' variables from the composite object."""
    composite = MockCompositeModule()
    required_vars = ["self.val"]

    context = build_context(composite, required_vars)
    assert context["self.val"] == 100


def test_build_context_submodule_variables():
    """Test building context using variables from a submodule."""
    composite = MockCompositeModule()
    required_vars = ["mod_a.depth", "mod_a.items.0"]

    context = build_context(composite, required_vars)
    assert context["mod_a.depth"] == 5
    assert context["mod_a.items.0"] == 10


def test_build_context_nested_composite():
    """Test building context from a nested composite module."""
    composite = MockCompositeModule()
    required_vars = ["nested_composite.val"]

    context = build_context(composite, required_vars)
    assert context["nested_composite.val"] == 100


def test_build_context_module_not_found():
    """Test that requesting variables from an undefined submodule raises NameError."""
    composite = MockCompositeModule()
    required_vars = ["unknown_module.var"]

    with pytest.raises(NameError, match="Module 'unknown_module' not found"):
        build_context(composite, required_vars)


def test_build_context_invalid_path_format():
    """Test that a path without a dot raises ValueError."""
    composite = MockCompositeModule()
    required_vars = ["invalid_path"]  # Missing '.attr'

    with pytest.raises(ValueError, match="Invalid dependency path"):
        build_context(composite, required_vars)


def test_build_context_dynamic_module():
    """Test that variables from dynamic modules are resolved correctly."""
    composite = MockCompositeModule()
    # Inject a dynamic module
    composite._defined_modules['dynamic'].append('dyn_mod')
    composite.dyn_mod = MockLeafModule()

    required_vars = ["dyn_mod.depth"]
    context = build_context(composite, required_vars)
    assert context["dyn_mod.depth"] == 5