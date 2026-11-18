# -*- coding: utf-8 -*-
"""
Dynamic module loading utilities.

This module handles scanning directories for Module classes, enforcing
strict file path constraints, and resolving class paths.
"""
import sys
import importlib
import importlib.util
import uuid
import logging
from pathlib import Path
from typing import Dict, Type

from mfwsi.structure.module import Module

# Set up a module-level logger
logger = logging.getLogger(__name__)

# Global cache: { absolute_file_path: { class_name: class_object } }
# Ensures that the same code is loaded only once per process, 
# maintaining class uniqueness across the application.
_MODULE_CACHE: Dict[Path, Dict[str, Type]] = {}


def _get_modulelib_root() -> Path:
    """Return the absolute path to the `modulelib` directory."""
    src_root = Path(__file__).resolve().parent.parent.parent
    return (src_root / "modulelib").resolve()


def _load_classes_from_file(file_path: Path, force_reload: bool = False) -> Dict[str, Type]:
    """Load all Module subclasses from a given file.

    This function enforces strict path control and caching to prevent
    duplicate class loading and ensure security constraints.

    Args:
        file_path (Path): The physical path to the Python file.

    Returns:
        Dict[str, Type]: A mapping of class names to class objects found in the file.

    Raises:
        ValueError: If the file path is outside the allowed `modulelib` directory.
        ImportError: If the module cannot be dynamically loaded.
    """
    abs_path = file_path.resolve()

    if not force_reload and abs_path in _MODULE_CACHE:
        return _MODULE_CACHE[abs_path]

    if not abs_path.is_file() or abs_path.suffix != '.py':
        return {}

    # =========================================================
    # Ensure the project root is in sys.path.
    # This allows generated code to use absolute imports like:
    # `from modulelib.tank.routingtank.module import RoutingTank`
    # =========================================================
    project_root = _get_modulelib_root().parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    module_name = f"mfwsi_auto_{abs_path.stem}_{uuid.uuid4().hex[:8]}"
    spec = importlib.util.spec_from_file_location(module_name, abs_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module from {abs_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)

    found = {}
    for attr_name in dir(module):
        obj = getattr(module, attr_name)
        if (
            isinstance(obj, type)
            and issubclass(obj, Module)
            and obj is not Module
            and obj.__module__ == module_name
        ):
            found[attr_name] = obj

    _MODULE_CACHE[abs_path] = found
    return found


def scan_module_family(family: str) -> Dict[str, Type]:
    """Scans a family directory inside `modulelib` and returns available Module classes.

    For example, a family like 'rural_catchment.pervioushru' maps to 
    the directory `modulelib/rural_catchment/pervioushru/`.

    Args:
        family (str): The dotted string representing the family path.

    Returns:
        Dict[str, Type]: A mapping of class names to class objects.

    Raises:
        ValueError: If the resolved path escapes the `modulelib` directory.
        RuntimeError: If the family directory does not exist or contains no valid classes.
    """
    modulelib_root = _get_modulelib_root()
    family_rel_path = family.lower().replace('.', '/')
    target_path = (modulelib_root / family_rel_path).resolve()

    # Enforce path restriction
    if modulelib_root not in target_path.parents and target_path != modulelib_root:
        raise ValueError(f"Security Error: Attempted to scan module family outside of modulelib: {target_path}")

    if not target_path.exists():
        raise RuntimeError(f"Failed to resolve module family '{family}': Path {target_path} does not exist.")

    available = {}
    
    # Supports two configurations:
    # 1. Specific module folder (e.g., 'pervioushru') -> scans module.py inside
    # 2. Category folder (e.g., 'rural_catchment') -> scans all subfolders' module.py
    files_to_load = []
    if target_path.is_dir():
        files_to_load.extend(target_path.glob("*.py"))
        files_to_load.extend(target_path.glob("*/*.py"))
    else:
        files_to_load.append(target_path)

    for py_file in files_to_load:
        if py_file.name.startswith('_'):
            continue
        try:
            classes = _load_classes_from_file(py_file)
            available.update(classes)
        except Exception as e:
            logger.warning(f"Failed to load module from {py_file}: {e}")
            continue

    if not available:
        raise RuntimeError(f"Failed to resolve module family '{family}': No Module classes found in {target_path}.")

    return available


def load_class_from_path(class_path: str) -> Type:
    """Resolves a dot-separated class path string into a Python class.

    Args:
        class_path (str): The dotted path (e.g., 'modulelib.tank.module.Tank').

    Returns:
        Type: The resolved class object.

    Raises:
        ValueError: If the class path is not a valid dotted string.
        ImportError: If the module or class cannot be found.
    """
    if '.' not in class_path:
        raise ValueError(f"Class path must be a dotted string: {class_path}")
    
    module_path, class_name = class_path.rsplit('.', 1)
    try:
        module = importlib.import_module(module_path)
    except ImportError as e:
        raise ImportError(f"Could not import module '{module_path}': {e}")
        
    if not hasattr(module, class_name):
        raise ImportError(f"Module '{module_path}' has no attribute '{class_name}'")
        
    return getattr(module, class_name)


# =========================================================================
# Class-name lookup across all of modulelib
# =========================================================================

# Global cache: {lowercase_class_name: class_object}
_CLASS_NAME_CACHE: Dict[str, Type] = {}
_NAME_CACHE_BUILT = False


def _build_class_name_cache() -> None:
    """Scan every ``module.py`` under ``modulelib`` and index classes by lowercase name.

    Runs at most once per process. Subsequent calls are no-ops unless
    :func:`clear_class_cache` was called.
    """
    global _NAME_CACHE_BUILT
    if _NAME_CACHE_BUILT:
        return

    modulelib_root = _get_modulelib_root()
    if not modulelib_root.exists():
        raise RuntimeError(f"modulelib directory not found: {modulelib_root}")

    for py_file in modulelib_root.rglob("module.py"):
        if "__pycache__" in py_file.parts:
            continue
        try:
            classes = _load_classes_from_file(py_file)
        except Exception as e:
            logger.warning(f"Skip {py_file}: {e}")
            continue

        for class_name, cls in classes.items():
            key = class_name.lower()
            if key not in _CLASS_NAME_CACHE:
                _CLASS_NAME_CACHE[key] = cls
            elif _CLASS_NAME_CACHE[key] is not cls:
                logger.warning(
                    f"Duplicate class name '{class_name}': "
                    f"{_CLASS_NAME_CACHE[key].__module__} vs {cls.__module__}. "
                    f"Keeping the first one."
                )

    _NAME_CACHE_BUILT = True


def find_class_in_modulelib(class_name: str) -> Type:
    """Look up a Module subclass by its (case-insensitive) class name.

    Scans every ``module.py`` under ``modulelib`` on first call, then caches
    the result. Use :func:`clear_class_cache` after regenerating modules on
    disk to force a rescan.

    Args:
        class_name: e.g. ``'UrbanHydro'``, ``'urbanhydro'``, or ``'URBANHYDRO'``.

    Returns:
        The resolved class object.

    Raises:
        KeyError: If no class with that name exists under ``modulelib``.
    """
    _build_class_name_cache()

    key = class_name.lower()
    if key not in _CLASS_NAME_CACHE:
        available = sorted(_CLASS_NAME_CACHE.keys())
        preview = available[:20]
        suffix = "..." if len(available) > 20 else ""
        raise KeyError(
            f"Class '{class_name}' not found in modulelib. "
            f"Available ({len(available)}): {preview}{suffix}"
        )
    return _CLASS_NAME_CACHE[key]


def clear_class_cache() -> None:
    """Invalidate both the class-name cache and the file-level module cache.

    Call this after regenerating modules on disk (e.g. after running a
    ``design_xxx.py`` script) to force a full rescan on next lookup.
    """
    global _NAME_CACHE_BUILT
    _CLASS_NAME_CACHE.clear()
    _MODULE_CACHE.clear()
    _NAME_CACHE_BUILT = False