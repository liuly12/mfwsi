# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.design.module_builder module.
Validates file generation, dynamic class loading, hot-reloading, and path resolution.
"""
import pytest
import sys
import time
import shutil
from pathlib import Path

from mfwsi.design.module_template import ModuleTemplate
from mfwsi.design.module_builder import ModuleBuilder
import mfwsi.design.module_builder as mb_module


# =========================================================================
# Mock Functions
# =========================================================================

def dummy_behavior(self):
    """A simple behaviour to be included in the generated module."""
    self.test_val = 99


# =========================================================================
# Fixtures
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
    
    # Cleanup the temp directory created by tempfile.mkdtemp()
    shutil.rmtree(module_path.parent.parent, ignore_errors=True)


def test_build_in_standard_dir(temp_module_dir):
    """Test generating a module in a custom directory (output_dir=tmp_path)."""
    template = ModuleTemplate(class_name="StandardModule", category="land")
    
    cls = ModuleBuilder.build(template, is_temp=False, output_dir=temp_module_dir)
    
    expected_dir = temp_module_dir / "land" / "standardmodule"
    assert expected_dir.exists()
    assert (expected_dir / "module.py").exists()
    
    # Verify __init__.py at both module and category levels
    assert (expected_dir / "__init__.py").exists()
    assert (temp_module_dir / "land" / "__init__.py").exists()
    
    instance = cls(name="test")
    assert instance._name == "test"


def test_build_default_output_dir(tmp_path, monkeypatch):
    """
    Test that build() uses project_root/src/mfwsi/modulelib/<category> 
    when is_temp=False and output_dir=None.
    """
    # Mock __file__ so that Path(__file__).resolve().parent.parent.parent.parent 
    # resolves to our tmp_path.
    # Structure: tmp_path / src / mfwsi / design / module_builder.py
    fake_file = tmp_path / "src" / "mfwsi" / "design" / "module_builder.py"
    fake_file.parent.mkdir(parents=True, exist_ok=True)
    fake_file.touch()
    
    monkeypatch.setattr(mb_module, '__file__', str(fake_file))
    
    template = ModuleTemplate(class_name="DefaultModule", category="sea")
    cls = ModuleBuilder.build(template, is_temp=False, output_dir=None)
    
    expected_base = tmp_path / "src" / "mfwsi" / "modulelib" / "sea"
    expected_dir = expected_base / "defaultmodule"
    
    assert expected_dir.exists()
    assert (expected_dir / "module.py").exists()
    assert (expected_dir / "__init__.py").exists()
    assert (expected_base / "__init__.py").exists()


# =========================================================================
# Tests for _load_class_from_file()
# =========================================================================

def test_load_class_from_file_hot_reloading(tmp_path):
    """Test that modifying the file and reloading picks up the new changes."""
    module_dir = tmp_path / "dummy_mod"
    module_dir.mkdir()

    (module_dir / "__init__.py").touch()
    (tmp_path / "__init__.py").touch()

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


def test_pycache_cleaned_on_reload(tmp_path):
    """Verify that __pycache__ is removed before reloading to prevent stale bytecode."""
    module_dir = tmp_path / "cache_test_mod"
    module_dir.mkdir()

    (module_dir / "__init__.py").touch()
    (tmp_path / "__init__.py").touch()

    file_path = module_dir / "module.py"
    pycache = module_dir / "__pycache__"

    file_path.write_text(
        "from mfwsi.structure.module import Module\n"
        "class CacheTest(Module):\n"
        "    v = 1\n",
        encoding="utf-8"
    )
    ModuleBuilder._load_class_from_file(module_dir, "CacheTest")

    pycache.mkdir(exist_ok=True)
    dummy_pyc = pycache / "fake_module.cpython-39.pyc"
    dummy_pyc.write_bytes(b"\x00\x00\x00\x00")
    assert dummy_pyc.exists()

    file_path.write_text(
        "from mfwsi.structure.module import Module\n"
        "class CacheTest(Module):\n"
        "    v = 2\n",
        encoding="utf-8"
    )
    ModuleBuilder._load_class_from_file(module_dir, "CacheTest")

    if pycache.exists():
        assert not dummy_pyc.exists(), "Stale .pyc files should be cleaned up"


def test_load_class_from_file_missing(tmp_path):
    """Test that loading a non-existent module file raises ImportError."""
    module_dir = tmp_path / "missing_dir"
    module_dir.mkdir()
    
    with pytest.raises(ImportError, match="Could not load module from"):
        ModuleBuilder._load_class_from_file(module_dir, "MissingClass")


def test_load_class_from_file_class_not_found(tmp_path):
    """Test that a valid file missing the expected class name raises ImportError."""
    module_dir = tmp_path / "wrong_class_mod"
    module_dir.mkdir()
    file_path = module_dir / "module.py"

    # Write a valid Module subclass, but with a different name than expected
    file_path.write_text(
        "from mfwsi.structure.module import Module\n"
        "class OtherClass(Module):\n"
        "    pass\n",
        encoding="utf-8"
    )

    with pytest.raises(ImportError, match="Class 'ExpectedClass' not found"):
        ModuleBuilder._load_class_from_file(module_dir, "ExpectedClass")


def test_load_class_from_file_syntax_error(tmp_path):
    """Test that a syntax error in the generated file raises an exception."""
    module_dir = tmp_path / "bad_mod"
    module_dir.mkdir()
    file_path = module_dir / "module.py"
    
    file_path.write_text("class BrokenClass(:\n    pass", encoding="utf-8")
    
    with pytest.raises(SyntaxError):
        ModuleBuilder._load_class_from_file(module_dir, "BrokenClass")