# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:02:52 2026

@author: leyan
"""
from typing import Dict, List, Any
import inspect
import sys

from mfwsi.utils.deferred_expression import DeferredExpr, build_context, resolve_path_from
from mfwsi.structure.module import Module
from mfwsi.communication.bulletin_board_registry import BulletinBoardRegistry

# Utility functions
from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.structure.submodule_ordering import build_variable_graph, sort_submodules
from mfwsi.core.module_loader import scan_module_family, load_class_from_path


class CompositeModule(Module):
    """
    A composite module that encapsulates and orchestrates sub-modules via a bulletin board.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # --- Sub-module Management ---
        self._defined_modules = {'static': [], 'dynamic': []}   
        self._module_index: Dict[str, 'Module'] = {}            
        self._dynamic_configs: Dict[str, Dict] = {}             
        self._type_defaults: Dict[str, Dict] = {}               
        self._pending_module_configs: Dict[str, Dict] = {}      
        
        # --- Communication Management ---
        self._bulletinboard = {}  
        self._comm_registry = BulletinBoardRegistry(self._bulletinboard, self)
        
        self._init_type_defaults(kwargs)

    def _init_type_defaults(self, kwargs: dict) -> None:
        """Merges template-level and runtime type defaults into self._type_defaults."""
        if hasattr(self.__class__, '_template_type_defaults'):
            for class_name, defaults in self.__class__._template_type_defaults.items():
                if class_name in self._type_defaults:
                    self._type_defaults[class_name] = deep_merge_configs(
                        self._type_defaults[class_name], defaults
                    )
                else:
                    self._type_defaults[class_name] = defaults
        
        runtime_defaults = kwargs.pop('type_defaults', {})
        for class_name, defaults in runtime_defaults.items():
            if class_name in self._type_defaults:
                self._type_defaults[class_name] = deep_merge_configs(
                    self._type_defaults[class_name], defaults
                )
            else:
                self._type_defaults[class_name] = defaults

    # =========================================================================
    # 2. Dependency Resolution & Instantiation
    # =========================================================================

    def _auto_resolve(self) -> None:
        """Main entry point for resolving and instantiating sub-modules."""
        self._resolve_dynamic_modules()
        
        all_configs = {**self._pending_module_configs}
        graph = build_variable_graph(all_configs)
        order = sort_submodules(graph)

        for module_name in order:
            if module_name not in all_configs:
                continue

            config = all_configs[module_name]
            init_config = config.get('init_config', {})
            
            resolved_init = {}
            for key, val in init_config.items():
                if isinstance(val, DeferredExpr):
                    try:
                        resolved_init[key] = self._try_resolve_expr(val)
                    except Exception as e:
                        raise RuntimeError(f"Failed to resolve DeferredExpr for '{module_name}.{key}': {e}")
                else:
                    resolved_init[key] = val
            
            config_with_resolved = {**config, 'init_config': resolved_init}
            self._create_module_instance(module_name, config_with_resolved)
            
            del self._pending_module_configs[module_name]
            
        for module_name in order:
            child = self._module_index.get(module_name)
            if isinstance(child, CompositeModule):
                child._auto_resolve()
            self._resolve_single_module(module_name, child)
        
        # Register outputs for all instantiated sub-modules
        for module_name, module in self._module_index.items():
            self._comm_registry.register_publish(module_name, module._attr_types['outputs'])


    def _try_resolve_expr(self, expr: 'DeferredExpr') -> Any:
        """Resolves a single expression using current context of instantiated modules."""
        context = {}
        for dep in expr.variables:
            parts = dep.split('.')
            obj = self if parts[0] == 'self' else self._module_index[parts[0]]
            context[dep] = resolve_path_from(obj, parts[1:], dep)
        return expr.evaluate(context)

    def _resolve_single_module(self, ref_name: str, child: 'Module') -> bool:
        """Resolves remaining DeferredExpr for a given module."""
        if not hasattr(child, 'has_unresolved_expressions') or not child.has_unresolved_expressions():
            return True
    
        required_vars = self._collect_required_vars(child)
        context = build_context(self, required_vars)
        if any(v not in context for v in required_vars):
            return False
    
        child.resolve_expressions(context)
        return not child.has_unresolved_expressions()

    def _collect_required_vars(self, child: 'Module') -> List[str]:
        """Extracts all unresolved dependency paths from a module."""
        all_deps = set()
        for attr_name in child._deferred_attrs:
            expr = getattr(child, f'__deferred_{attr_name}', None)
            if expr: 
                all_deps.update(expr.variables)
        return list(all_deps)

    def _resolve_dynamic_modules(self):
        """Scans and instantiates modules belonging to a dynamic family."""
        if not hasattr(self, '_resolved_dynamic_lists'):
            self._resolved_dynamic_lists = set()
        
        for list_attr, config in self._dynamic_configs.items():
            if list_attr in self._resolved_dynamic_lists:
                continue
            
            family = config['family']
            init_config_per_item = config.get('init_config_per_item', {})
            items = config.get('items', [])
            default_items = config.get('default_items', [])
    
            available_classes = scan_module_family(family)
            resolved_items = self._merge_items_with_defaults(default_items, items)
            created_list = []
    
            for idx, item_cfg in enumerate(resolved_items):
                cls_name = item_cfg.get('_class')
                if cls_name not in available_classes:
                    raise KeyError(f"Class '{cls_name}' not found in family '{family}'")
    
                item_init = {k: v for k, v in item_cfg.items() if k not in ('_class', 'name', 'acquire_keys')}
                merged_init = {**init_config_per_item, **item_init}
                acquire_keys = item_cfg.get('acquire_keys') or init_config_per_item.get('acquire_keys')
                instance_name = item_cfg.get('name', f"{list_attr}_{idx}")
    
                state_config = {'init_config': merged_init, 'acquire_keys': acquire_keys}
                instance = self._create_module_instance(
                    module_name=instance_name,
                    module_config=state_config,
                    module_class=available_classes[cls_name],
                    skip_attr_registration=True,
                    module_category='dynamic'
                )
                created_list.append(instance)
    
            setattr(self, list_attr, created_list)
            if list_attr not in self._defined_modules.get('dynamic', []):
                self._defined_modules.setdefault('dynamic', []).append(list_attr)
            self._resolved_dynamic_lists.add(list_attr)

    def _merge_items_with_defaults(self, default_items: list, user_items: list) -> list:
        """Merges default dynamic module definitions with user overrides."""
        if not default_items:
            return list(user_items) if user_items else []
    
        user_by_class = {}
        extra_items = []
        for item in user_items:
            cls_name = item.get('_class', '')
            if cls_name in default_items:
                user_by_class[cls_name] = item
            else:
                extra_items.append(item)
    
        merged = []
        for cls_name in default_items:
            if cls_name in user_by_class:
                merged.append(user_by_class[cls_name].copy())
            else:
                merged.append({'_class': cls_name})
    
        merged.extend(extra_items)
        return merged

    def _create_module_instance(
        self,
        module_name: str,
        module_config: Dict,
        module_class=None,
        skip_attr_registration=False,
        module_category='static'
    ) -> 'Module':
        """Instantiates a sub-module, merges type defaults, and injects the bulletin board."""
        # Check whether this module has already been created
        if module_name in self._module_index:
            print(f"[DEBUG WARNING] Module '{module_name}' is being re-created! Overwriting previous instance.")
        
        if module_class is None:
            module_class = module_config.get('_class')
            if isinstance(module_class, str):
                if '.' in module_class:
                    # Case A: Dotted absolute path; delegate directly to module_loader
                    module_class = load_class_from_path(module_class)
                else:
                    # Case B: Simple class name; must be resolved from the current module's global namespace
                    current_module = sys.modules.get(self.__class__.__module__)
                    if current_module and hasattr(current_module, module_class):
                        module_class = getattr(current_module, module_class)
                    else:
                        raise ImportError(
                            f"Cannot resolve class '{module_class}' in module "
                            f"'{self.__class__.__module__}'. Ensure it is imported in the generated code."
                        )
        class_name = module_class.__name__
    
        type_default = self._type_defaults.get(class_name, {})
        instance_init = module_config.get('init_config', {})
        final_init = deep_merge_configs(type_default, instance_init) if type_default else instance_init.copy()
    
        final_init['t'] = self.t
        final_init['delta_t'] = self.delta_t
        
        instance = module_class(name=module_name, **final_init)

        # --- Bulletin board wiring ---
        # Leaf modules share the parent composite's board so that sibling modules
        # within the same composite can exchange data through plain
        # `self.publish(...)` / `self.acquire(...)` calls.
        #
        # Composite sub-modules retain their *own* board created in
        # `CompositeModule.__init__`. When the parent drives them, it passes the
        # parent board explicitly via `execute_acquire` / `execute_publish`. This
        # keeps each composite layer isolated while still allowing cross-level
        # communication.
        if not isinstance(instance, CompositeModule):
            instance._bulletinboard = self._bulletinboard
        
        if not skip_attr_registration:
            setattr(self, module_name, instance)
            if module_name not in self._defined_modules[module_category]:
                self._defined_modules[module_category].append(module_name)
        
        self._module_index[module_name] = instance
        
        acquire_keys = module_config.get('acquire_keys')
        if acquire_keys:
            self._comm_registry.register_acquire(module_name, acquire_keys)
        
        return instance

    # =========================================================================
    # 3. Validation
    # =========================================================================

    def _validate_behaviour_running_order(self):
        """Ensures all instantiated modules are included in the running order."""
        ordered_modules = []
        for behaviour_name in self._behaviour_running_order:
            if ':' in behaviour_name:
                ordered_modules.append(behaviour_name.split(':')[1])
            else:
                try:
                    method = getattr(self, behaviour_name)
                    if callable(method):
                        source = inspect.getsource(method)
                    else:
                        raise ValueError(f"'{behaviour_name}' is not a callable method.")
                except (TypeError, OSError):
                    print(f"Warning: Could not inspect source for '{behaviour_name}'. Skipping check.")
                    return
                
                if '.run_behaviours()' in source or '.run_behaviours(' in source:
                    raise ValueError(
                        f"Behaviour '{behaviour_name}' directly calls 'run_behaviours()', which is forbidden. "
                        f"Use 'module_name:run_behaviours()' in the running order instead."
                    )

        all_defined = set(self._defined_modules.get('static', []) + list(self._module_index.keys()))
        undefined_in_order = set(ordered_modules) - all_defined
        if undefined_in_order:
            raise ValueError(f"Running order contains undefined modules: {undefined_in_order}")
    
        undefined_in_definitions = all_defined - set(ordered_modules)
        if undefined_in_definitions:
            print(f"Warning: Defined modules not scheduled in running order: {undefined_in_definitions}")

    # =========================================================================
    # 4. Core Execution Loop
    # =========================================================================

    def run_behaviours(self):
        """
        Main execution loop (called per timestep).
        Orchestrates data acquisition, computation, publication, and time advancement.
        """
        if not hasattr(self, '_states_validated'):
            self._validate_behaviour_running_order()
            self._comm_registry.validate_and_populate()
            self._states_validated = True
        
        # Initial publish of all existing attributes
        for mod_name in self._comm_registry.publish_requests.keys():
            self._comm_registry.execute_publish(mod_name)
        
        # Execute in the specified running order
        for behaviour_name in self._behaviour_running_order:
            if ':' in behaviour_name:
                _, module_name = behaviour_name.split(':', 1)
                module = self._comm_registry.resolve_module(module_name)
    
                # Acquire -> Run -> Publish -> Advance Time
                self._comm_registry.execute_acquire(module_name)
                module.run_behaviours()
                self._comm_registry.execute_publish(module_name)
    
                module.step_time()
    
            else:
                my_name = self.__class__.__name__
    
                # Acquire -> Run -> Publish for the CompositeModule's own behaviours
                self._comm_registry.execute_acquire(my_name)
                getattr(self, behaviour_name)()
                self._comm_registry.execute_publish(my_name)

    def _update_all_module_t(self):
        """Synchronizes the time attribute across all sub-modules recursively."""
        for module_name, module in self._module_index.items():
            module.t = self.t
            if hasattr(module, '_update_all_module_t'):
                module._update_all_module_t()