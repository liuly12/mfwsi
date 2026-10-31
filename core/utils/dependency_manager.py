# -*- coding: utf-8 -*-
"""
Created on Sun May 10 09:38:37 2026

@author: leyan

Code Dependency Management for dynamic module loading and injection.
"""
import importlib
import types
import functools
from typing import Callable, Dict, Any, Optional


class DependencyManager:
    """
    A hot-swappable, stateless code dependency manager.
    
    This manager handles the lifecycle (registration, loading, and injection) of 
    external code modules. It does NOT cache module instances; dependencies are 
    loaded on-the-fly during injection, ensuring zero overhead for serialization.
    
    Note: This handles "code dependencies" (module imports), distinct from 
    "data variables" resolved by the DeferredExpr class.

    Attributes:
        registry (Dict[str, Dict[str, Any]]): Maps alias names to their module 
            paths, class names, and initialization parameters.
    """

    def __init__(self):
        # alias -> {'module_path': str, 'module_class': str, 'init_params': dict}
        self.registry: Dict[str, Dict[str, Any]] = {}

    # =========================================================================
    # 1. Registration & Removal
    # =========================================================================

    def register(
        self, 
        alias: str, 
        module_path: str,
        module_class: str = '', 
        init_params: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Registers a dependency configuration. Does not load the module immediately.

        Args:
            alias: The name used for injection into the target function.
            module_path: The import path of the module (e.g., 'lib.modules.river').
            module_class: The class name to instantiate. If empty, the module itself is used.
            init_params: Optional dictionary of parameters for class initialization.
        """
        self.registry[alias] = {
            'module_path': module_path,
            'module_class': module_class,
            'init_params': init_params or {}
        }

    def remove(self, alias: str) -> None:
        """
        Removes a registered dependency.

        Args:
            alias: The name of the dependency to remove.

        Raises:
            KeyError: If the alias is not found in the registry.
        """
        if alias not in self.registry:
            raise KeyError(f"Dependency '{alias}' is not registered and cannot be removed.")
        del self.registry[alias]

    # =========================================================================
    # 2. Dependency Loading
    # =========================================================================

    def _load_dependencies(self) -> Dict[str, Any]:
        """
        Loads and instantiates all registered dependencies on-the-fly.

        Returns:
            A dictionary mapping aliases to their instantiated objects.

        Raises:
            ImportError: If a module or class cannot be imported/loaded.
        """
        loaded = {}
        for alias, dep in self.registry.items():
            module_path = dep.get('module_path')
            module_class_name = dep.get('module_class')
            init_params = dep.get('init_params', {})

            if not module_path:
                continue

            try:
                module = importlib.import_module(module_path)
                
                if module_class_name:
                    target = getattr(module, module_class_name, None)
                    if target is None:
                        raise AttributeError(
                            f"Class '{module_class_name}' not found in module '{module_path}'."
                        )
                else:
                    target = module

                # Instantiate if it's a class/callable and requires parameters
                if callable(target) and init_params:
                    loaded[alias] = target(**init_params)
                else:
                    loaded[alias] = target

            except Exception as e:
                raise ImportError(
                    f"Failed to load dependency '{alias}' from '{module_path}': {type(e).__name__}: {e}"
                ) from e
                
        return loaded

    # =========================================================================
    # 3. Injection
    # =========================================================================

    def inject_to(self, method: Callable) -> Callable:
        """
        A decorator that injects loaded dependencies into the function's global namespace.

        Args:
            method: The target function to be decorated.

        Returns:
            A new function object with the injected dependencies merged into its globals.
        """
        # Load fresh instances on-the-fly
        dependencies = self._load_dependencies()

        # Merge current globals with injected dependencies
        new_globals = {**method.__globals__, **dependencies}

        # Rebuild the function with the new global namespace
        new_func = types.FunctionType(
            code=method.__code__,
            globals=new_globals,
            name=method.__name__,
            argdefs=method.__defaults__,
            closure=method.__closure__
        )

        return functools.wraps(method)(new_func)