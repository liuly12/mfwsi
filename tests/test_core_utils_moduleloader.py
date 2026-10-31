# -*- coding: utf-8 -*-
"""
Unit tests for core.utils.module_loader module.
Validates dynamic module family scanning and class path resolution.
"""
import pytest
import sys
import types
from unittest.mock import patch
from core.utils.module_loader import scan_module_family, load_class_from_path
from core.structure.module import Module


# =========================================================================
# Mock Classes
# =========================================================================

class DummyComponent(Module):
    """A dummy class simulating a subclass of Module."""
    pass


# =========================================================================
# Tests for scan_module_family
# =========================================================================

def test_scan_module_family_success(monkeypatch):
    """Test successfully scanning and finding classes in a module family."""
    family_name = "test_family"
    fake_module_name = f"lib.modules.{family_name}.dummy"
    
    # 1. Create a fake module and inject the DummyComponent
    fake_module = types.ModuleType(fake_module_name)
    DummyComponent.__module__ = fake_module_name
    fake_module.DummyComponent = DummyComponent
    
    # 2. Inject the fake module into sys.modules
    monkeypatch.setitem(sys.modules, fake_module_name, fake_module)
    
    # 3. Mock the Path object to prevent actual file system I/O
    with patch("core.utils.module_loader.Path") as MockPath:
        mock_path = MockPath.return_value
        mock_path.is_dir.return_value = True
        mock_path.glob.return_value = []  # No actual .py files to import
        
        # 4. Execute the function
        result = scan_module_family(family_name)
        
        # 5. Assertions
        assert "DummyComponent" in result
        assert result["DummyComponent"] is DummyComponent


def test_scan_module_family_not_found(monkeypatch):
    """Test that a RuntimeError is raised if no classes are found."""
    # Ensure sys.modules doesn't contain any false positives
    monkeypatch.setattr(sys, "modules", {})
    
    with patch("core.utils.module_loader.Path") as MockPath:
        mock_path = MockPath.return_value
        mock_path.is_dir.return_value = False
        mock_path.exists.return_value = False
        
        with pytest.raises(RuntimeError, match="Failed to resolve module family"):
            scan_module_family("non_existent_family")


# =========================================================================
# Tests for load_class_from_path
# =========================================================================

def test_load_class_from_path_success():
    """
    Test resolving a class from a path string relative to module_loader's namespace.
    Since 'Module' is imported at the top of module_loader.py, it exists in its globals.
    """
    cls = load_class_from_path("Module")
    assert cls is Module


def test_load_class_from_path_failure():
    """Test that an ImportError is raised if the class path is invalid."""
    with pytest.raises(ImportError, match="Attribute 'MissingClass' not found"):
        load_class_from_path("MissingClass")


def test_load_class_from_path_nested_failure():
    """Test that an ImportError is raised if trying to resolve an unimported nested module."""
    # module_loader does not import the entire 'core' module, only specific classes
    with pytest.raises(ImportError, match="Attribute 'core' not found"):
        load_class_from_path("core.structure.module.Module")