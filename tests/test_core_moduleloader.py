# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.core.module_loader.
Validates dynamic module family scanning, strict path control, class path resolution,
and the global class-name cache mechanism.
"""
import pytest
from pathlib import Path
from mfwsi.core import module_loader
from mfwsi.core.module_loader import (
    scan_module_family, 
    load_class_from_path, 
    find_class_in_modulelib,
    clear_class_cache
)
from mfwsi.structure.module import Module


# =========================================================================
# Fixtures
# =========================================================================

@pytest.fixture
def fake_modulelib(tmp_path, monkeypatch):
    """
    Creates a fake modulelib structure in a temporary directory and patches 
    the module_loader root to point to it.
    """
    fake_root = tmp_path / "modulelib"
    fake_root.mkdir()
    
    # Patch the root function to return our temporary modulelib
    monkeypatch.setattr(module_loader, "_get_modulelib_root", lambda: fake_root.resolve())
    
    # Prepend tmp_path to sys.path so dynamically generated modules can be imported.
    # monkeypatch will automatically restore sys.path after the test.
    monkeypatch.syspath_prepend(str(tmp_path))
    
    return fake_root


@pytest.fixture
def clean_caches():
    """
    Ensures that all global caches (_MODULE_CACHE and _CLASS_NAME_CACHE) 
    are cleared before and after each test to prevent cross-test pollution.
    """
    clear_class_cache()
    yield
    clear_class_cache()


# =========================================================================
# Tests for scan_module_family
# =========================================================================

def test_scan_module_family_success(fake_modulelib):
    """Test successfully scanning a family directory containing a valid Module class."""
    family = "test_family"
    family_dir = fake_modulelib / "test_family" / "subdir"
    family_dir.mkdir(parents=True)
    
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


# =========================================================================
# Tests for find_class_in_modulelib & Cache Mechanism
# =========================================================================

def test_find_class_by_name_success(fake_modulelib, clean_caches):
    """Test finding a class by name (case-insensitive) and verifying the cache."""
    family_dir = fake_modulelib / "tank" / "mytank"
    family_dir.mkdir(parents=True)
    
    module_file = family_dir / "module.py"
    module_file.write_text(
        "from mfwsi.structure.module import Module\n"
        "class SuperTank(Module):\n"
        "    pass\n",
        encoding="utf-8"
    )
    
    # 1. Search with exact casing
    cls1 = find_class_in_modulelib("SuperTank")
    assert cls1.__name__ == "SuperTank"
    
    # 2. Search with lowercase (case-insensitivity check)
    cls2 = find_class_in_modulelib("supertank")
    assert cls1 is cls2  # Should return the exact same class object from cache


def test_find_class_by_name_not_found(fake_modulelib, clean_caches):
    """Test that searching for a non-existent class raises a helpful KeyError."""
    with pytest.raises(KeyError, match="Class 'NonExistent' not found"):
        find_class_in_modulelib("NonExistent")


def test_file_level_cache_hits(fake_modulelib, clean_caches):
    """Test that _MODULE_CACHE prevents re-executing the same file multiple times."""
    family_dir = fake_modulelib / "tank" / "cache_hit"
    family_dir.mkdir(parents=True)
    module_file = family_dir / "module.py"
    module_file.write_text(
        "from mfwsi.structure.module import Module\n"
        "class CacheHit(Module):\n"
        "    pass\n",
        encoding="utf-8"
    )
    
    # Load once (hits disk)
    dict1 = module_loader._load_classes_from_file(module_file)
    # Load again (should hit _MODULE_CACHE)
    dict2 = module_loader._load_classes_from_file(module_file)
    
    assert dict1["CacheHit"] is dict2["CacheHit"]


def test_clear_class_cache_invalidation(fake_modulelib, clean_caches):
    """Test that clear_class_cache() forces a rescan of the disk."""
    import sys
    import shutil

    family_dir = fake_modulelib / "tank" / "dynamic_tank"
    family_dir.mkdir(parents=True)
    module_file = family_dir / "module.py"

    # 1. Initial write: Contains ClassA
    module_file.write_text(
        "from mfwsi.structure.module import Module\n"
        "class ClassA(Module):\n"
        "    pass\n",
        encoding="utf-8",
    )
    
    assert find_class_in_modulelib("ClassA") is not None

    # 2. Modify file on disk: Replace ClassA with ClassB
    module_file.write_text(
        "from mfwsi.structure.module import Module\n"
        "class ClassB(Module):\n"
        "    pass\n",
        encoding="utf-8",
    )

    pycache_dir = family_dir / "__pycache__"
    if pycache_dir.exists():
        shutil.rmtree(pycache_dir)
    
    assert find_class_in_modulelib("ClassA") is not None
    with pytest.raises(KeyError):
        find_class_in_modulelib("ClassB")

    # 3. Clear framework cache and verify new scan
    clear_class_cache()

    keys_to_remove = [k for k in sys.modules if k.startswith("mfwsi_auto_")]
    for k in keys_to_remove:
        del sys.modules[k]

    cls_b = find_class_in_modulelib("ClassB")
    assert cls_b is not None
    assert cls_b.__name__ == "ClassB"
    
    with pytest.raises(KeyError):
        find_class_in_modulelib("ClassA")