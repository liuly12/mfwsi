# -*- coding: utf-8 -*-
"""
Generates Python source code from a ModuleTemplate.
"""
import inspect
from pathlib import Path

class CodeGenerator:
    """Generates executable Python code strings from a template."""

    @classmethod
    def generate(cls, template: 'ModuleTemplate') -> str:
        lines = []
        class_name = template.class_name
        base_class_name = template.base_class
        
        lines.append(f"# -*- coding: utf-8 -*-")
        # Enable deferred evaluation of type annotations (PEP 563)
        lines.append("from __future__ import annotations")
        lines.append(f"# Auto-generated module code for: {class_name}\n")
        
        # 1. Imports
        lines.append("from mfwsi.utils.config_tools import deep_merge_configs")
        lines.append("from mfwsi.utils.deferred_expression import DeferredExpr")
        for alias, dep in template.dep_manager.registry.items():
            if dep['module_class']:
                lines.append(f"from {dep['module_path']} import {dep['module_class']} as {alias}")
            else:
                lines.append(f"import {dep['module_path']} as {alias}")
        lines.append("")

        # 2. Module-Level Functions
        for func in template.module_level_functions:
            try:
                source = inspect.getsource(func)
                lines.append(source)
            except (TypeError, OSError):
                raise RuntimeError(
                    f"Cannot extract source for module-level function '{func.__name__}'. "
                    f"Ensure it is defined in a valid .py file."
                )
            lines.append("")

        # 3. Class Definition
        lines.append(f"class {class_name}({base_class_name}):")
        lines.append(f'    """Auto-generated module: {class_name}"""')
        
        # 3a. Class Attributes
        if template.class_attrs:
            lines.append("")
            for k, v in template.class_attrs.items():
                lines.append(f"    {k} = {repr(v)}")
                
        # 3b. Type Defaults
        if template._type_defaults:
            lines.append(f"\n    _template_type_defaults = {repr(template._type_defaults)}\n")

        # 3c. __init__ Method
        lines.append("    def __init__(self, **kwargs):")
        lines.append("        super().__init__(**kwargs)")
        
        if template.behaviour_running_order:
            lines.append(f"        if 'behaviour_running_order' not in kwargs:")
            lines.append(f"            self._behaviour_running_order = {template.behaviour_running_order}")
        
        lines.append("")
        for attr_type, attributes in template.attrs.items():
            if not attributes: 
                continue
            lines.append(f"        # --- {attr_type.upper()} ---")
            for attr_name, attr_info in attributes.items():
                val = attr_info.get('value')
                
                if isinstance(val, dict) and 'family' in val:
                    # Dynamic module family
                    lines.append(f"        _dyn_cfg_{attr_name} = {repr(val)}")
                    # Core Fix 1: Retrieve user-provided dynamic component configs from kwargs
                    lines.append(f"        _dyn_cfg_{attr_name}['items'] = kwargs.get('{attr_name}', [])")
                    lines.append(f"        self._dynamic_configs['{attr_name}'] = _dyn_cfg_{attr_name}")
                    lines.append(f"        setattr(self, '{attr_name}', [])")
                    
                elif isinstance(val, dict) and '_class' in val:
                    # Fixed sub-module
                    lines.append(f"        _sub_cfg_{attr_name} = {repr(val)}")
                    # Core Fix 2: Retrieve user-provided fixed sub-component overrides from kwargs
                    lines.append(f"        _override_{attr_name} = kwargs.get('{attr_name}', {{}})")
                    lines.append(f"        if isinstance(_override_{attr_name}, dict):")
                    lines.append(f"            _sub_cfg_{attr_name}['init_config'] = deep_merge_configs(")
                    lines.append(f"                _sub_cfg_{attr_name}.get('init_config', {{}}), _override_{attr_name}")
                    lines.append(f"            )")
                    lines.append(f"        self._pending_module_configs['{attr_name}'] = _sub_cfg_{attr_name}")
                    lines.append(f"        self._defined_modules['static'].append('{attr_name}')")
                    lines.append(f"        setattr(self, '{attr_name}', None)")
                    
                else:
                    # Normal attributes
                    lines.append(f"        self.{attr_name} = kwargs.get('{attr_name}', {repr(val)})")
            
            lines.append(f"        self._attr_types['{attr_type}'].extend({list(attributes.keys())})")
            lines.append("")

        # 3d. Behaviours registration
        lines.append("        # --- Register Behaviours ---")
        for b_type, behaviours in template.behaviours.items():
            if behaviours:
                names = [b.__name__ for b in behaviours]
                lines.append(f"        for name in {names}:")
                lines.append(f"            if name not in self._behaviours['{b_type}']:")
                lines.append(f"                self._behaviours['{b_type}'].append(name)")
        lines.append("")

        # 3e. Call auto_resolve for CompositeModule subclasses
        lines.append("        if hasattr(self, '_auto_resolve'):")
        lines.append("            self._auto_resolve()")
        lines.append("")
        
        # 3f. Execute initialisation behaviours
        init_behaviours = template.behaviours.get('initialisation_behaviours', [])
        if init_behaviours:
            lines.append("        # --- Execute Initialisation Behaviours ---")
            for behaviour in init_behaviours:
                lines.append(f"        self.{behaviour.__name__}()")
            lines.append("")

        # 4. Behaviour Methods
        for b_type, behaviours in template.behaviours.items():
            if not behaviours: continue
            lines.append(f"    # --- {b_type.upper()} ---")
            for func in behaviours:
                try:
                    source = inspect.getsource(func)
                    indented_source = "\n".join("    " + line for line in source.splitlines())
                    lines.append(indented_source)
                except (TypeError, OSError):
                    raise RuntimeError(f"Cannot extract source for behavior '{func.__name__}'. "
                                       f"Ensure it is defined in a valid .py file.")
                lines.append("")

        return "\n".join(lines)