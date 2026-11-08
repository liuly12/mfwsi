# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.module_builder module.
Validates file generation, dynamic class loading, and hot-reloading.
"""
import pytest
import sys
import time
import shutil
from pathlib import Path
from mfwsi.design.module_template import ModuleTemplate
from mfwsi.design.module_builder import ModuleBuilder


# =========================================================================
# Mock Functions
# =========================================================================

def dummy_behavior(self):
    """A simple behaviour to be included in the generated module."""
    self.test_val = 99


# =========================================================================
# Fixture for strict cleanup
# =========================================================================

@pytest.fixture
def temp_module_dir(tmp_path):
    """Provides a temporary directory and ensures it is deleted after the test."""
    test_dir = tmp_path / "test_modulelib"
    test_dir.mkdir()
    yield test_dir
    if test_dir.exists():
        shutil.rmtree(test_dir, ignore_errors=True)


# =========================================================================
# Tests for build()
# =========================================================================

def test_build_in_temp_dir():
    """Test generating a module in a temporary directory (is_temp=True)."""
    template = ModuleTemplate(class_name="TempModule")
    template.add_attr("value", "inputs", 10.0)
    template.add_behaviours("running_behaviours", [dummy_behavior])
    
    cls = ModuleBuilder.build(template, is_temp=True)
    
    assert isinstance(cls, type)
    assert cls.__name__ == "TempModule"
    
    instance = cls(name="test_instance")
    assert instance.value == 10.0
    
    module_path = Path(sys.modules[cls.__module__].__file__)
    assert module_path.name == "module.py"
    assert module_path.parent.name == "tempmodule"
    assert (module_path.parent / "__init__.py").exists()
    
    shutil.rmtree(module_path.parent.parent, ignore_errors=True)


def test_build_in_standard_dir(temp_module_dir):
    """Test generating a module in a custom directory (output_dir=tmp_path)."""
    template = ModuleTemplate(class_name="StandardModule", category="land")
    
    cls = ModuleBuilder.build(template, is_temp=False, output_dir=temp_module_dir)
    
    expected_dir = temp_module_dir / "land" / "standardmodule"
    assert expected_dir.exists()
    assert (expected_dir / "module.py").exists()
    assert (expected_dir / "__init__.py").exists()
    
    instance = cls(name="test")
    assert instance._name == "test"


# =========================================================================
# Tests for _load_class_from_file()
# =========================================================================

def test_load_class_from_file_hot_reloading(tmp_path):
    """Test that modifying the file and reloading picks up the new changes."""
    module_dir = tmp_path / "dummy_mod"
    module_dir.mkdir()
    file_path = module_dir / "module.py"

    file_path.write_text(
        "from mfwsi.structure.module import Module\n"
        "class MyClass(Module):\n"
        "    version = 1\n", 
        encoding="utf-8"
    )
    
    cls_v1 = ModuleBuilder._load_class_from_file(module_dir, "MyClass")
    assert cls_v1.version == 1
    
    time.sleep(0.1)

    file_path.write_text(
        "from mfwsi.structure.module import Module\n"
        "class MyClass(Module):\n"
        "    version = 2\n", 
        encoding="utf-8"
    )

    cls_v2 = ModuleBuilder._load_class_from_file(module_dir, "MyClass")
    
    assert cls_v2.version == 2
    assert cls_v1 is not cls_v2


def test_load_class_from_file_missing(tmp_path):
    """Test that loading a non-existent module file raises ImportError."""
    module_dir = tmp_path / "missing_dir"
    module_dir.mkdir()
    
    with pytest.raises(ImportError, match="Could not load module from"):
        ModuleBuilder._load_class_from_file(module_dir, "MissingClass")


def test_load_class_from_file_syntax_error(tmp_path):
    """Test that a syntax error in the generated file raises an exception."""
    module_dir = tmp_path / "bad_mod"
    module_dir.mkdir()
    file_path = module_dir / "module.py"
    
    file_path.write_text("class BrokenClass(:\n    pass", encoding="utf-8")
    
    with pytest.raises(SyntaxError):
        ModuleBuilder._load_class_from_file(module_dir, "BrokenClass")