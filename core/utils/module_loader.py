# -*- coding: utf-8 -*-
"""
Dynamic module loading utilities.
Handles scanning directories for Module classes and resolving class paths.
"""
import sys
import importlib
from pathlib import Path
from typing import Dict, Type
from core.structure.module import Module

def scan_module_family(family: str) -> Dict[str, Type]:
    """
    Dynamically loads Python files from a directory family and returns available Module classes.
    """
    family_lower = family.lower().replace('.', '/')
    base_path = Path('lib/modules') / family_lower
    family_as_module = f"lib.modules.{family.lower()}"

    if base_path.is_dir():
        for py_file in base_path.glob('*.py'):
            if py_file.name.startswith('_'): continue
            full_module = f"{family_as_module}.{py_file.stem}"
            if full_module not in sys.modules:
                try: importlib.import_module(full_module)
                except ImportError: pass
    else:
        py_path = Path(str(base_path) + '.py')
        if py_path.exists() and family_as_module not in sys.modules:
            try: importlib.import_module(family_as_module)
            except ImportError: pass

    available = {}
    for module_name, module in sys.modules.items():
        if module is None: continue
        if family_lower not in module_name.lower().replace('.', '/'): continue
        for attr_name in dir(module):
            obj = getattr(module, attr_name)
            if (isinstance(obj, type) and issubclass(obj, Module) 
                    and obj is not Module and obj.__module__ == module_name):
                available[attr_name] = obj

    if not available:
        raise RuntimeError(f"Failed to resolve module family '{family}': No classes found.")
    return available

def load_class_from_path(class_path: str) -> Type:
    """Resolves a dot-separated class path string into a Python class."""
    parts = class_path.split('.')
    current = sys.modules[__name__]
    for i, part in enumerate(parts):
        current = getattr(current, part, None)
        if current is None:
            raise ImportError(f"Attribute '{part}' not found in '{'.'.join(parts[:i])}'")
    return current