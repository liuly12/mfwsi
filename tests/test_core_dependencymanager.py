# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.dependency_manager module.
Validates dependency registration, removal, dynamic loading, and injection.
"""
import pytest
import types
from mfwsi.core.dependency_manager import DependencyManager


# =========================================================================
# Fixtures & Mock Classes
# =========================================================================

class DummyClass:
    """A fake class to test dynamic instantiation."""
    def __init__(self, param=None):
        self.param = param

    def get_value(self):
        return self.param


@pytest.fixture
def mock_import(monkeypatch):
    """
    Mocks importlib.import_module to simulate external modules.
    Creates a fake module 'fake_module' containing DummyClass.
    """
    fake_mod = types.ModuleType("fake_module")
    fake_mod.DummyClass = DummyClass
    fake_mod.module_variable = "I am a module variable"

    def _mock_import(name, *args, **kwargs):
        if name == "fake_module":
            return fake_mod
        raise ImportError(f"No module named '{name}'")

    monkeypatch.setattr("importlib.import_module", _mock_import)
    return fake_mod


# =========================================================================
# Tests for Registration & Removal
# =========================================================================

def test_register_dependency():
    """Test that a dependency can be registered correctly."""
    manager = DependencyManager()
    manager.register(
        alias="test_alias",
        module_path="fake_module",
        module_class="DummyClass",
        init_params={"param": 42}
    )

    assert "test_alias" in manager.registry
    assert manager.registry["test_alias"]["module_path"] == "fake_module"
    assert manager.registry["test_alias"]["module_class"] == "DummyClass"
    assert manager.registry["test_alias"]["init_params"] == {"param": 42}


def test_remove_dependency():
    """Test removing a registered dependency."""
    manager = DependencyManager()
    manager.register("test_alias", "fake_module")
    manager.remove("test_alias")

    assert "test_alias" not in manager.registry


def test_remove_non_existent_dependency():
    """Test that removing an unregistered dependency raises a KeyError."""
    manager = DependencyManager()
    with pytest.raises(KeyError, match="is not registered"):
        manager.remove("non_existent")


# =========================================================================
# Tests for Dynamic Loading (_load_dependencies)
# =========================================================================

def test_load_module_only(mock_import):
    """Test loading a module itself without a specific class."""
    manager = DependencyManager()
    manager.register(alias="my_module", module_path="fake_module")

    loaded = manager._load_dependencies()

    assert "my_module" in loaded
    assert loaded["my_module"].module_variable == "I am a module variable"


def test_load_class_with_params(mock_import):
    """Test loading a class and instantiating it with parameters."""
    manager = DependencyManager()
    manager.register(
        alias="my_class",
        module_path="fake_module",
        module_class="DummyClass",
        init_params={"param": 100}
    )

    loaded = manager._load_dependencies()

    assert isinstance(loaded["my_class"], DummyClass)
    assert loaded["my_class"].get_value() == 100


def test_load_class_without_init_params_returns_class_itself(mock_import):
    """
    When module_class is specified but init_params is empty/None,
    the class object itself should be returned (not instantiated).
    This validates the 'callable(target) and init_params' guard.
    """
    manager = DependencyManager()
    manager.register(
        alias="raw_class",
        module_path="fake_module",
        module_class="DummyClass",
        init_params=None
    )

    loaded = manager._load_dependencies()

    # Should be the class itself, NOT an instance
    assert loaded["raw_class"] is DummyClass
    assert not isinstance(loaded["raw_class"], DummyClass)


def test_load_skips_empty_module_path():
    """Dependencies with empty module_path should be silently skipped."""
    manager = DependencyManager()
    manager.register(alias="empty_dep", module_path="", module_class="SomeClass")

    loaded = manager._load_dependencies()

    assert "empty_dep" not in loaded
    assert len(loaded) == 0


def test_load_missing_module():
    """Test that loading a non-existent module raises ImportError."""
    manager = DependencyManager()
    manager.register(alias="bad_module", module_path="missing_module_path")

    with pytest.raises(ImportError, match="Failed to load dependency 'bad_module'"):
        manager._load_dependencies()


def test_load_missing_class(mock_import):
    """Test that loading a non-existent class from an existing module raises ImportError."""
    manager = DependencyManager()
    manager.register(alias="bad_class", module_path="fake_module", module_class="MissingClass")

    with pytest.raises(ImportError, match="Class 'MissingClass' not found"):
        manager._load_dependencies()


# =========================================================================
# Tests for Injection (inject_to)
# =========================================================================

def test_inject_to_function(mock_import):
    """Test injecting a module directly into a function's globals."""
    manager = DependencyManager()
    manager.register(alias="injected_mod", module_path="fake_module")

    def target_function():
        return injected_mod.module_variable

    injected_func = manager.inject_to(target_function)
    result = injected_func()

    assert result == "I am a module variable"


def test_inject_to_function_with_class_instance(mock_import):
    """Test injecting a class instance and using its methods."""
    manager = DependencyManager()
    manager.register(
        alias="injected_obj",
        module_path="fake_module",
        module_class="DummyClass",
        init_params={"param": 999}
    )

    def target_function():
        return injected_obj.get_value()

    injected_func = manager.inject_to(target_function)
    result = injected_func()

    assert result == 999


def test_injection_overrides_global(mock_import):
    """Test that the injected dependency overrides existing global variables."""
    manager = DependencyManager()
    manager.register(alias="my_var", module_path="fake_module")

    def target_function():
        return my_var.module_variable

    # Create an isolated globals dict to avoid polluting the test module's namespace
    isolated_globals = {**target_function.__globals__, "my_var": "original_value"}
    isolated_func = types.FunctionType(
        code=target_function.__code__,
        globals=isolated_globals,
        name=target_function.__name__,
        argdefs=target_function.__defaults__,
        closure=target_function.__closure__
    )

    injected_func = manager.inject_to(isolated_func)
    result = injected_func()

    # The injected module should take precedence over the original string
    assert result == "I am a module variable"


def test_inject_to_preserves_function_metadata(mock_import):
    """functools.wraps should preserve __name__, __doc__, etc."""
    manager = DependencyManager()
    manager.register(alias="dep", module_path="fake_module")

    def original_func():
        """Original docstring."""
        return dep.module_variable

    injected_func = manager.inject_to(original_func)

    assert injected_func.__name__ == "original_func"
    assert injected_func.__doc__ == "Original docstring."
    assert injected_func.__wrapped__ is original_func


def test_inject_multiple_dependencies(mock_import):
    """Multiple dependencies can be injected and used simultaneously."""
    manager = DependencyManager()
    manager.register(alias="mod", module_path="fake_module")
    manager.register(
        alias="obj",
        module_path="fake_module",
        module_class="DummyClass",
        init_params={"param": "multi_test"}
    )

    def target_function():
        return mod.module_variable + "_" + obj.get_value()

    injected_func = manager.inject_to(target_function)
    result = injected_func()

    assert result == "I am a module variable_multi_test"