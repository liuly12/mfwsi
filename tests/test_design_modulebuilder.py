# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.module_builder module.
Validates file generation, dynamic class loading, and hot-reloading.
"""
import pytest
import sys
import time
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
# Tests for build() - Temp Directory Mode
# =========================================================================

def test_build_in_temp_dir():
    """Test generating a module in a temporary directory (is_temp=True)."""
    template = ModuleTemplate(class_name="TempModule")
    template.add_attr("value", "inputs", 10.0)
    template.add_behaviours("running_behaviours", [dummy_behavior])
    
    # Build in temp mode
    cls = ModuleBuilder.build(template, is_temp=True)
    
    # 1. Verify the class is correctly loaded
    assert isinstance(cls, type)
    assert cls.__name__ == "TempModule"
    
    # 2. Verify the class can be instantiated
    instance = cls(name="test_instance")
    assert instance.value == 10.0
    
    # 3. Verify files were created in a temp directory
    # We can locate the file path via the class's module reference
    module_path = Path(sys.modules[cls.__module__].__file__)
    assert module_path.name == "module.py"
    assert module_path.parent.name == "tempmodule"
    
    assert (module_path.parent / "template.yaml").exists()
    assert (module_path.parent / "__init__.py").exists()


# =========================================================================
# Tests for build() - Standard Directory Mode
# =========================================================================

def test_build_in_standard_dir(tmp_path, monkeypatch):
    """Test generating a module in the 'modulelib' directory (is_temp=False)."""
    # Change working directory to tmp_path to avoid polluting the real project
    monkeypatch.chdir(tmp_path)
    
    template = ModuleTemplate(class_name="StandardModule")
    
    # Build in standard mode
    cls = ModuleBuilder.build(template, is_temp=False)
    
    # 1. Verify the directory structure
    expected_dir = tmp_path / "modulelib" / "standardmodule"
    assert expected_dir.exists()
    assert (expected_dir / "module.py").exists()
    assert (expected_dir / "template.yaml").exists()
    assert (expected_dir / "__init__.py").exists()
    
    # 2. Verify the class can be instantiated
    instance = cls(name="test")
    assert instance._name == "test"


# =========================================================================
# Tests for _load_class_from_file()
# =========================================================================

def test_load_class_from_file_hot_reloading(tmp_path):
    """Test that modifying the file and reloading picks up the new changes."""
    # 1. Create a dummy module file manually
    module_dir = tmp_path / "dummy_mod"
    module_dir.mkdir()
    file_path = module_dir / "module.py"
    
    # Version 1
    file_path.write_text("class MyClass:\n    version = 1\n", encoding="utf-8")
    
    cls_v1 = ModuleBuilder._load_class_from_file(module_dir, "MyClass")
    assert cls_v1.version == 1
    
    # 2. Force a tiny delay to ensure the file system timestamp updates
    # This is critical on Windows to bypass .pyc caching issues
    time.sleep(0.1)
    
    # 3. Modify the file on disk (simulate regeneration)
    file_path.write_text("class MyClass:\n    version = 2\n", encoding="utf-8")
    
    # 4. Load again (should trigger the del sys.modules caching logic)
    cls_v2 = ModuleBuilder._load_class_from_file(module_dir, "MyClass")
    assert cls_v2.version == 2
    
    # Ensure they are completely different class objects in memory
    assert cls_v1 is not cls_v2


def test_load_class_from_file_missing(tmp_path):
    """Test that loading a non-existent module file raises ImportError."""
    module_dir = tmp_path / "missing_dir"
    module_dir.mkdir()
    
    # The file module.py does not exist in missing_dir
    with pytest.raises(ImportError, match="Could not load module from"):
        ModuleBuilder._load_class_from_file(module_dir, "MissingClass")


def test_load_class_from_file_syntax_error(tmp_path):
    """Test that a syntax error in the generated file raises an exception."""
    module_dir = tmp_path / "bad_mod"
    module_dir.mkdir()
    file_path = module_dir / "module.py"
    
    # Write invalid Python syntax
    file_path.write_text("class BrokenClass(:\n    pass", encoding="utf-8")
    
    with pytest.raises(SyntaxError):
        ModuleBuilder._load_class_from_file(module_dir, "BrokenClass")