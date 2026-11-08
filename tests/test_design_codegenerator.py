# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.code_generator module.
Validates the generation of source code strings from a ModuleTemplate.
"""
import pytest
import sys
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


# =========================================================================
# Tests for Code Generation
# =========================================================================

def test_generate_basic_skeleton():
    """Test generating the basic class skeleton and imports."""
    template = ModuleTemplate(class_name="MyTestModule")
    code = CodeGenerator.generate(template)
    
    # Verify basic imports and class definition
    assert "# -*- coding: utf-8 -*-" in code
    assert "from __future__ import annotations" in code
    
    # Verify mandatory dependencies
    assert "from mfwsi.utils.config_tools import deep_merge_configs" in code
    assert "from mfwsi.utils.deferred_expression import DeferredExpr" in code
    
    # Verify utilities is no longer in the default registry
    assert "import mfwsi.utilities as utilities" not in code
    # Verify constants is still registered correctly
    assert "import mfwsi.utils.constants as constants" in code
    
    assert "from mfwsi.structure.module import Module as Module" in code
    assert "class MyTestModule(Module):" in code
    assert '"""Auto-generated module: MyTestModule"""' in code
    assert "def __init__(self, **kwargs):" in code
    assert "super().__init__(**kwargs)" in code


def test_generate_with_module_level_functions():
    """Test that module-level functions are inserted outside the class."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_module_level_function(dummy_module_level_func)
    code = CodeGenerator.generate(template)
    
    # The function should be defined before the class
    func_pos = code.find("def dummy_module_level_func(x):")
    class_pos = code.find("class MyTestModule(Module):")
    
    assert func_pos != -1
    assert class_pos != -1
    assert func_pos < class_pos


def test_generate_class_attrs_and_type_defaults():
    """Test generating class attributes and type defaults."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_class_attr("gravity", 9.81)
    template.set_type_default("SubModule", {"param": 1})
    code = CodeGenerator.generate(template)
    
    assert "gravity = 9.81" in code
    assert "_template_type_defaults = {'SubModule': {'param': 1}}" in code


def test_generate_attributes_branches():
    """Test generating the three different types of attributes."""
    template = ModuleTemplate(class_name="MyTestModule")

    # 1. Normal attribute
    template.add_attr("inflow", "inputs", 10.0)

    # 2. Fixed sub-module
    template.add_attr("river", "state_vars", {"_class": "RiverModule", "init_config": {}})

    # 3. Dynamic module family
    template.add_attr("soils", "state_vars", {"family": "SoilFamily", "default_items": ["a"]})

    code = CodeGenerator.generate(template)

    # 1. Assert normal attribute generation
    assert "self.inflow = kwargs.get('inflow', 10.0)" in code
    assert "self._attr_types['inputs'].extend(['inflow'])" in code

    # 2. Assert fixed sub-module generation with the new dynamic merging logic
    assert "_sub_cfg_river = {'_class': 'RiverModule', 'init_config': {}}" in code
    assert "_override_river = kwargs.get('river', {})" in code
    assert "deep_merge_configs(" in code
    assert "self._pending_module_configs['river'] = _sub_cfg_river" in code

    # 3. Assert dynamic module family generation
    assert "_dyn_cfg_soils = {'family': 'SoilFamily', 'default_items': ['a']}" in code
    assert "_dyn_cfg_soils['items'] = kwargs.get('soils', [])" in code
    assert "self._dynamic_configs['soils'] = _dyn_cfg_soils" in code
    
    # 4. Assert attribute types are properly extended
    assert "self._attr_types['state_vars'].extend(['river', 'soils'])" in code


def test_generate_behaviours():
    """Test generating behaviour registration loops and method definitions."""
    template = ModuleTemplate(class_name="MyTestModule")
    template.add_behaviours("running_behaviours", [dummy_running_behaviour])
    template.set_behaviour_running_order(["dummy_running_behaviour"])
    
    code = CodeGenerator.generate(template)
    
    # Assert behaviour registration in __init__
    assert "for name in ['dummy_running_behaviour']:" in code
    assert "if name not in self._behaviours['running_behaviours']:" in code
    assert "self._behaviours['running_behaviours'].append(name)" in code
    
    # Assert running order config
    assert "if 'behaviour_running_order' not in kwargs:" in code
    assert "self._behaviour_running_order = ['dummy_running_behaviour']" in code
    
    # Assert method source extraction
    assert "def dummy_running_behaviour(self):" in code
    assert "self.some_state = 42" in code


def test_generate_auto_resolve_trigger():
    """Test that _auto_resolve is conditionally added to __init__."""
    template = ModuleTemplate(class_name="MyTestModule")
    code = CodeGenerator.generate(template)
    
    assert "if hasattr(self, '_auto_resolve'):" in code
    assert "self._auto_resolve()" in code


def test_generate_raises_error_on_missing_source():
    """Test that it raises RuntimeError if inspect.getsource fails."""
    template = ModuleTemplate(class_name="MyTestModule")
    
    # sys.exit is a built-in, inspect.getsource will fail on it
    template.module_level_functions.append(sys.exit)
    
    with pytest.raises(RuntimeError, match="Cannot extract source"):
        CodeGenerator.generate(template)