# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.module_template module.
Validates attribute management, behaviour signature checks, running order constraints,
and edge cases like deduplication and substring matching.
"""
import pytest
from mfwsi.design.module_template import ModuleTemplate


# =========================================================================
# Mock Functions
# =========================================================================

def valid_run_behavior(self):
    """Valid signature: only accepts self."""
    pass

def invalid_run_behavior(self, extra_arg):
    """Invalid signature: accepts extra argument."""
    pass

def valid_auxiliary_behavior(self, x):
    """Valid signature: accepts self and extra args."""
    pass

def invalid_auxiliary_behavior():
    """Invalid signature: missing self."""
    pass

def dummy_module_level_func(x):
    return x * 2


# =========================================================================
# Tests for Initialization
# =========================================================================

def test_module_template_initialization():
    """Test basic initialization and dependency registration for default Module."""
    template = ModuleTemplate(class_name="TestModule")
    
    assert template.class_name == "TestModule"
    assert template.base_class == "Module"
    assert "Module" in template.dep_manager.registry
    assert template.dep_manager.registry["Module"]["module_path"] == "mfwsi.structure.module"


def test_composite_module_initialization():
    """Test initialization with CompositeModule base class."""
    template = ModuleTemplate(class_name="CompTest", base_class="CompositeModule")
    
    assert template.base_class == "CompositeModule"
    assert "CompositeModule" in template.dep_manager.registry
    assert template.dep_manager.registry["CompositeModule"]["module_path"] == "mfwsi.structure.composite_module"


# =========================================================================
# Tests for Attribute Management
# =========================================================================

def test_add_attr():
    """Test adding valid attributes to different categories."""
    template = ModuleTemplate("Test")
    template.add_attr("inflow", "inputs", 10.0, "m3/s", "Inflow rate")
    
    assert "inflow" in template.attrs["inputs"]
    assert template.attrs["inputs"]["inflow"]["value"] == 10.0
    assert template.attrs["inputs"]["inflow"]["unit"] == "m3/s"
    assert template.attrs["inputs"]["inflow"]["doc"] == "Inflow rate"


def test_add_attr_invalid_type():
    """Test that adding an attribute with an invalid type raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="attr_type must be one of"):
        template.add_attr("bad_attr", "invalid_type", 0)


def test_add_attr_duplicate_name_warning(capfd):
    """Test that adding an attribute with a duplicate name across types prints a warning
    and adds the new one WITHOUT removing the old one (coexistence behavior)."""
    template = ModuleTemplate("Test")
    template.add_attr("shared_name", "inputs", 10.0)
    template.add_attr("shared_name", "parameters", 20.0)

    captured = capfd.readouterr()

    # Warning should be printed
    assert "Warning: Attribute 'shared_name' already exists" in captured.out

    # Old attribute remains in original type (no removal)
    assert "shared_name" in template.attrs["inputs"]
    assert template.attrs["inputs"]["shared_name"]["value"] == 10.0

    # New attribute is added to the new type
    assert "shared_name" in template.attrs["parameters"]
    assert template.attrs["parameters"]["shared_name"]["value"] == 20.0


def test_remove_attr():
    """Test removing an existing attribute."""
    template = ModuleTemplate("Test")
    template.add_attr("temp", "state_vars", 25.0)
    template.remove_attr("state_vars", "temp")
    
    assert "temp" not in template.attrs["state_vars"]


def test_remove_attr_not_found():
    """Test that removing a non-existent attribute raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="Attribute 'missing' not found"):
        template.remove_attr("state_vars", "missing")


def test_remove_attr_invalid_type():
    """Test that removing from an invalid attr_type raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="Invalid attr_type"):
        template.remove_attr("nonexistent_type", "some_attr")


def test_set_type_default():
    """Test setting default configurations for sub-modules."""
    template = ModuleTemplate("Test")
    template.set_type_default("RiverModule", {"length": 100})
    
    assert "RiverModule" in template._type_defaults
    assert template._type_defaults["RiverModule"]["length"] == 100


# =========================================================================
# Tests for Behaviour Management
# =========================================================================

def test_add_valid_running_behaviour():
    """Test adding a running behaviour with the correct signature."""
    template = ModuleTemplate("Test")
    template.add_behaviours("running_behaviours", [valid_run_behavior])
    
    assert valid_run_behavior in template.behaviours["running_behaviours"]


def test_add_invalid_running_behaviour():
    """Test that a running behaviour with extra arguments raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="must only accept 'self'"):
        template.add_behaviours("running_behaviours", [invalid_run_behavior])


def test_add_valid_auxiliary_behaviour():
    """Test adding an auxiliary behaviour with extra arguments."""
    template = ModuleTemplate("Test")
    template.add_behaviours("auxiliary_behaviours", [valid_auxiliary_behavior])
    
    assert valid_auxiliary_behavior in template.behaviours["auxiliary_behaviours"]


def test_add_invalid_auxiliary_behaviour():
    """Test that an auxiliary behaviour without 'self' raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="must accept at least 'self'"):
        template.add_behaviours("auxiliary_behaviours", [invalid_auxiliary_behavior])


def test_add_behaviours_deduplication():
    """Test that adding the same behaviour twice does not create duplicates."""
    template = ModuleTemplate("Test")
    template.add_behaviours("running_behaviours", [valid_run_behavior, valid_run_behavior])
    
    assert len(template.behaviours["running_behaviours"]) == 1


def test_add_behaviours_non_callable():
    """Test that adding a non-callable object as behaviour raises TypeError."""
    template = ModuleTemplate("Test")
    with pytest.raises(TypeError, match="All behaviours must be callable"):
        template.add_behaviours("running_behaviours", ["not_a_function"])


def test_add_behaviours_invalid_type():
    """Test that an invalid behaviour_type raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="behaviour_type must be one of"):
        template.add_behaviours("invalid_type", [valid_run_behavior])


def test_remove_behaviours():
    """Test removing a behaviour by its exact name."""
    template = ModuleTemplate("Test")
    template.add_behaviours("running_behaviours", [valid_run_behavior])
    template.remove_behaviours("running_behaviours", ["valid_run_behavior"])
    
    assert len(template.behaviours["running_behaviours"]) == 0


def test_remove_behaviours_substring_matching():
    """
    Document current substring matching behavior in remove_behaviours.
    'run_behavior' matches both 'valid_run_behavior' and 'another_run_behavior'.
    """
    def another_run_behavior(self): pass
    
    template = ModuleTemplate("Test")
    template.add_behaviours("running_behaviours", [valid_run_behavior, another_run_behavior])
    
    template.remove_behaviours("running_behaviours", ["run_behavior"])
    assert len(template.behaviours["running_behaviours"]) == 0


def test_remove_behaviours_invalid_type():
    """Test that removing from an invalid behaviour_type raises ValueError."""
    template = ModuleTemplate("Test")
    with pytest.raises(ValueError, match="Invalid behaviour_type"):
        template.remove_behaviours("nonexistent_type", ["some_name"])


# =========================================================================
# Tests for Running Order Validation
# =========================================================================

def test_set_behaviour_running_order():
    """Test setting a valid running order."""
    template = ModuleTemplate("Test")
    template.add_attr("my_submodule", "state_vars", None)
    template.add_behaviours("running_behaviours", [valid_run_behavior])
    
    order = ["valid_run_behavior", "module:my_submodule"]
    template.set_behaviour_running_order(order)
    
    assert template.behaviour_running_order == order


def test_set_behaviour_running_order_invalid_module():
    """Test that referencing a non-existent sub-module in the order raises ValueError."""
    template = ModuleTemplate("Test")
    template.add_behaviours("running_behaviours", [valid_run_behavior])
    
    with pytest.raises(ValueError, match="Referenced module attribute 'missing_mod' not found"):
        template.set_behaviour_running_order(["module:missing_mod"])


def test_set_behaviour_running_order_invalid_behaviour():
    """Test that referencing an unregistered behaviour in the order raises ValueError."""
    template = ModuleTemplate("Test")
    
    with pytest.raises(ValueError, match="Behaviour 'missing_beh' not registered"):
        template.set_behaviour_running_order(["missing_beh"])


def test_set_behaviour_running_order_invalid_format():
    """Test that an invalid module prefix format raises ValueError."""
    template = ModuleTemplate("Test")
    
    with pytest.raises(ValueError, match="Format error"):
        template.set_behaviour_running_order(["invalid_prefix:my_submodule"])


def test_set_behaviour_running_order_module_format_parts():
    """Test that module: reference with wrong number of parts raises ValueError."""
    template = ModuleTemplate("Test")
    
    with pytest.raises(ValueError, match="Format error"):
        template.set_behaviour_running_order(["module:a:b"])


# =========================================================================
# Tests for Module-Level Functions
# =========================================================================

def test_add_module_level_function():
    """Test adding a module-level function."""
    template = ModuleTemplate("Test")
    template.add_module_level_function(dummy_module_level_func)
    
    assert dummy_module_level_func in template.module_level_functions


def test_add_invalid_module_level_function():
    """Test that adding a non-callable object raises TypeError."""
    template = ModuleTemplate("Test")
    with pytest.raises(TypeError, match="must be callable"):
        template.add_module_level_function("not_a_function")