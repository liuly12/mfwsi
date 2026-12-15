# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.code_generator module.
Validates the generation of source code strings from a ModuleTemplate.
"""
import re
import pytest
import sys
import types

from mfwsi.design.module_template import ModuleTemplate
from mfwsi.design.code_generator import CodeGenerator


# =========================================================================
# Mock Functions
# =========================================================================

def dummy_module_level_func(x):
    """A dummy function for testing module-level function extraction."""
    return x + 1


def dummy_running_behaviour(self):
    """A dummy behaviour for testing method extraction."""
    self.some_state = 42


def dummy_init_behaviour(self):
    """A dummy initialisation behaviour."""
    self._initialized = True


# =========================================================================
# Tests for Basic Skeleton & Imports
# =========================================================================

def test_generate_basic_skeleton():
    """Test generating the basic class skeleton and imports."""
    template = ModuleTemplate(class_name="MyTestModule")
    code = CodeGenerator.generate(template)

    assert "# -*- coding: utf-8 -*-" in code
    assert "from __future__ import annotations" in code
    assert "from mfwsi.utils.config_tools import deep_merge_configs" in code
    assert "from mfwsi.utils.deferred_expression import DeferredExpr" in code
    assert "import mfwsi.utilities as utilities" not in code
    assert "import mfwsi.utils.constants as constants" in code
    assert "class MyTestModule(Module):" in code
    assert '"""Auto-generated module: MyTestModule"""' in code
    assert "def __init__(self, **kwargs):" in code
    assert "super().__init__(**kwargs)" in code


# =========================================================================
# Tests for Module-Level Functions
# =========================================================================

def test_generate_with_module_level_functions():
    """Module-level functions must appear before the class definition."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_module_level_function(dummy_module_level_func)
    code = CodeGenerator.generate(template)

    func_pos = code.find("def dummy_module_level_func(x):")
    class_pos = code.find("class MyTestModule(Module):")

    assert func_pos != -1
    assert class_pos != -1
    assert func_pos < class_pos


# =========================================================================
# Tests for Class Attributes & Type Defaults
# =========================================================================

def test_generate_class_attrs_and_type_defaults():
    """Class attributes and _template_type_defaults are rendered correctly."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_class_attr("gravity", 9.81)
    template.set_type_default("SubModule", {"param": 1})
    code = CodeGenerator.generate(template)

    assert "gravity = 9.81" in code
    # Use regex to avoid dict repr ordering fragility
    assert re.search(r"_template_type_defaults\s*=\s*\{.*'SubModule'.*'param'.*1.*\}", code)


# =========================================================================
# Tests for Attribute Generation (3 branches)
# =========================================================================

def test_generate_normal_attribute():
    """Normal attributes use kwargs.get with default value."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_attr("inflow", "inputs", 10.0)
    code = CodeGenerator.generate(template)

    assert "self.inflow = kwargs.get('inflow', 10.0)" in code
    assert "self._attr_types['inputs'].extend(['inflow'])" in code


def test_generate_fixed_submodule_attribute():
    """Fixed sub-module attributes generate deep_merge_configs override logic."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_attr("river", "state_vars", {"_class": "RiverModule", "init_config": {}})
    code = CodeGenerator.generate(template)

    assert "_sub_cfg_river =" in code
    assert "'_class': 'RiverModule'" in code
    assert "_override_river = kwargs.get('river', {})" in code
    assert "deep_merge_configs(" in code
    assert "self._pending_module_configs['river'] = _sub_cfg_river" in code
    assert "setattr(self, 'river', None)" in code


def test_generate_dynamic_family_attribute():
    """Dynamic module family attributes generate _dynamic_configs registration."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_attr("soils", "state_vars", {"family": "SoilFamily", "default_items": ["a"]})
    code = CodeGenerator.generate(template)

    assert "_dyn_cfg_soils =" in code
    assert "'family': 'SoilFamily'" in code
    assert "_dyn_cfg_soils['items'] = kwargs.get('soils', [])" in code
    assert "self._dynamic_configs['soils'] = _dyn_cfg_soils" in code
    assert "setattr(self, 'soils', [])" in code


def test_generate_empty_attr_type_produces_no_block():
    """Empty attribute categories should not produce comment headers or extend calls."""
    template = ModuleTemplate(class_name="MyTestModule")
    # Don't add any attrs at all
    code = CodeGenerator.generate(template)

    assert "# --- INPUTS ---" not in code
    assert "# --- STATE_VARS ---" not in code
    assert "_attr_types" not in code or "extend" not in code


# =========================================================================
# Tests for Behaviour Generation
# =========================================================================

def test_generate_running_behaviours():
    """Running behaviours are registered via loop and source is extracted."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_behaviours("running_behaviours", [dummy_running_behaviour])
    template.set_behaviour_running_order(["dummy_running_behaviour"])

    code = CodeGenerator.generate(template)

    # Registration loop
    assert "for name in ['dummy_running_behaviour']:" in code
    assert "if name not in self._behaviours['running_behaviours']:" in code
    assert "self._behaviours['running_behaviours'].append(name)" in code

    # Running order guard
    assert "if 'behaviour_running_order' not in kwargs:" in code
    assert "self._behaviour_running_order = ['dummy_running_behaviour']" in code

    # Method body extracted
    assert "def dummy_running_behaviour(self):" in code
    assert "self.some_state = 42" in code


def test_generate_initialisation_behaviours_called_in_init():
    """
    CRITICAL: initialisation_behaviours must be DIRECTLY CALLED at the end
    of __init__, not just registered. This is distinct from other behaviour types.
    """
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_behaviours("initialisation_behaviours", [dummy_init_behaviour])

    code = CodeGenerator.generate(template)

    # Must have the execution block header
    assert "# --- Execute Initialisation Behaviours ---" in code
    # Must directly call the method (not just register it)
    assert "self.dummy_init_behaviour()" in code

    # The call must appear INSIDE __init__, before behaviour method definitions
    init_start = code.find("def __init__(self, **kwargs):")
    init_call_pos = code.find("self.dummy_init_behaviour()", init_start)
    method_def_pos = code.find("def dummy_init_behaviour(self):")

    assert init_call_pos != -1
    assert method_def_pos != -1
    assert init_call_pos < method_def_pos, \
        "Initialisation behaviour call must be inside __init__, before method definitions"


def test_generate_non_init_behaviours_not_called_in_init():
    """Non-initialisation behaviours must NOT be directly called in __init__."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_behaviours("running_behaviours", [dummy_running_behaviour])

    code = CodeGenerator.generate(template)

    assert "# --- Execute Initialisation Behaviours ---" not in code
    assert "self.dummy_running_behaviour()" not in code


def test_generate_empty_behaviour_type_produces_no_block():
    """Empty behaviour categories should not produce registration loops."""
    template = ModuleTemplate(class_name="MyTestModule")
    code = CodeGenerator.generate(template)

    assert "# --- Register Behaviours ---" in code  # Header always present
    # But no actual registration loop for empty types
    assert "for name in []" not in code


# =========================================================================
# Tests for Auto-Resolve Trigger
# =========================================================================

def test_generate_auto_resolve_trigger():
    """_auto_resolve is conditionally invoked in __init__."""
    template = ModuleTemplate(class_name="MyTestModule")
    code = CodeGenerator.generate(template)

    assert "if hasattr(self, '_auto_resolve'):" in code
    assert "self._auto_resolve()" in code


# =========================================================================
# Tests for Error Handling
# =========================================================================

def test_generate_raises_error_on_missing_source_module_level():
    """RuntimeError raised when inspect.getsource fails on module-level function."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.module_level_functions.append(sys.exit)

    with pytest.raises(RuntimeError, match="Cannot extract source"):
        CodeGenerator.generate(template)



def test_generate_raises_error_on_missing_source_behaviour():
    """RuntimeError raised when inspect.getsource fails on a behaviour."""
    # Create a function object with no associated source file.
    # compile() produces a code object; types.FunctionType wraps it into
    # a callable that inspect.getsource() cannot locate.
    code_obj = compile("def _unsourceable_behaviour(self): pass", "<string>", "exec")
    bad_behaviour = types.FunctionType(code_obj.co_consts[0], {})
    bad_behaviour.__name__ = "_unsourceable_behaviour"

    template = ModuleTemplate(class_name="MyTestModule")
    template.add_behaviours("running_behaviours", [bad_behaviour])

    with pytest.raises(RuntimeError, match="Cannot extract source"):
        CodeGenerator.generate(template)


# =========================================================================
# Integration Test: Generated Code Compilability
# =========================================================================

def test_generated_code_is_compilable():
    """
    CRITICAL INTEGRATION TEST: Generated code must be valid Python syntax.
    This catches indentation errors, mismatched brackets, and other issues
    that string-matching tests cannot detect.
    """
    template = ModuleTemplate(class_name="CompilableTestModule")
    template.add_class_attr("version", "1.0")
    template.add_attr("speed", "inputs", 5.0)
    template.add_attr("sensor", "state_vars", {"_class": "Sensor", "init_config": {"rate": 10}})
    template.add_attr("filters", "state_vars", {"family": "FilterFamily"})
    template.add_behaviours("running_behaviours", [dummy_running_behaviour])
    template.add_behaviours("initialisation_behaviours", [dummy_init_behaviour])
    template.set_behaviour_running_order(["dummy_running_behaviour"])
    template.add_module_level_function(dummy_module_level_func)

    code = CodeGenerator.generate(template)

    # Must compile without SyntaxError
    compiled = compile(code, "<generated_test>", "exec")
    assert compiled is not None