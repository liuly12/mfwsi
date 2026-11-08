# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.utils.module_loader module.
Validates dynamic module family scanning, strict path control, and class path resolution.
"""
import pytest
from pathlib import Path
from mfwsi.utils import module_loader
from mfwsi.utils.module_loader import scan_module_family, load_class_from_path
from mfwsi.structure.module import Module


# =========================================================================
# Fixture for creating a fake modulelib environment
# =========================================================================

@pytest.fixture
def fake_modulelib(tmp_path, monkeypatch):
    """Creates a fake modulelib structure in a temporary dir and patches the root."""
    fake_root = tmp_path / "modulelib"
    fake_root.mkdir()
    
    # Patch the root so module_loader treats tmp_path as the actual modulelib
    monkeypatch.setattr(module_loader, "_get_modulelib_root", lambda: fake_root.resolve())
    return fake_root


# =========================================================================
# Tests for scan_module_family
# =========================================================================

def test_scan_module_family_success(fake_modulelib):
    """Test successfully scanning a family directory containing a valid Module class."""
    family = "test_family"
    family_dir = fake_modulelib / "test_family" / "subdir"
    family_dir.mkdir(parents=True)
    
    # Create a valid module file
    module_file = family_dir / "dummy.py"
    module_file.write_text(
        "from mfwsi.structure.module import Module\n"
        "class DummyComponent(Module):\n"
        "    pass\n",
        encoding="utf-8"
    )
    
    result = scan_module_family(family)
    
    assert "DummyComponent" in result
    assert issubclass(result["DummyComponent"], Module)
    assert result["DummyComponent"].__name__ == "DummyComponent"


def test_scan_module_family_not_found(fake_modulelib):
    """Test that a RuntimeError is raised if the directory or classes don't exist."""
    with pytest.raises(RuntimeError, match="does not exist"):
        scan_module_family("non_existent_family")
        
    # Create empty dir
    (fake_modulelib / "empty_family").mkdir()
    with pytest.raises(RuntimeError, match="No Module classes found"):
        scan_module_family("empty_family")


def test_scan_module_family_security_intercept(fake_modulelib, tmp_path):
    """Test that scan_module_family refuses to scan outside the modulelib root."""
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    
    # Attempting to traverse outside the fake modulelib root using ../
    with pytest.raises(ValueError, match="Security Error"):
        scan_module_family("../outside")


# =========================================================================
# Tests for load_class_from_path
# =========================================================================

def test_load_class_from_path_success():
    """Test resolving a standard fully-qualified class path string."""
    # Resolving a built-in library class
    cls = load_class_from_path("mfwsi.structure.module.Module")
    assert cls is Module


def test_load_class_from_path_failure_invalid_format():
    """Test that a ValueError is raised if the path lacks a dot."""
    with pytest.raises(ValueError, match="must be a dotted string"):
        load_class_from_path("Module")


def test_load_class_from_path_failure_missing_module():
    """Test that an ImportError is raised if the module path is invalid."""
    with pytest.raises(ImportError, match="Could not import module"):
        load_class_from_path("non.existent.module.MyClass")


def test_load_class_from_path_failure_missing_class():
    """Test that an ImportError is raised if the class is missing in a valid module."""
    with pytest.raises(ImportError, match="has no attribute 'MissingClass'"):
        load_class_from_path("mfwsi.structure.module.MissingClass")