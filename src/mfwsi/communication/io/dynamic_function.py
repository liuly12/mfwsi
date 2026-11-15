# -*- coding: utf-8 -*-
"""Self-contained dynamic function created from a string code block."""
import traceback
from mfwsi.core.dependency_manager import DependencyManager

class DynamicFunction:
    """Executes inline string code with injected context and dependencies."""
    
    def __init__(self, code: str, dependencies: list = None):
        self.code = code.strip()
        self.dependencies = dependencies or []
        
        compile(self.code, '<dynamic_function>', 'exec')
        
        self._dep_manager = DependencyManager()
        for dep in self.dependencies:
            alias, module_path = dep[:2]
            class_name = dep[2] if len(dep) == 3 else ''
            self._dep_manager.register(alias, module_path, class_name)
            
        self._loaded_deps = self._dep_manager._load_dependencies()

    def __call__(self, bound_attr=None, request=None, aux_attrs=None, attr_records=None):
        # The unified context injected into the user's code block
        context = {
            'bound_attr': bound_attr,
            'request': request,
            'aux_attrs': aux_attrs,
            'attr_records': attr_records,
            'result': bound_attr,  # Default result is the original attribute value
            **self._loaded_deps
        }
        
        try:
            exec(self.code, {}, context)
        except Exception as e:
            tb = traceback.extract_tb(e.__traceback__)
            user_tb = [f for f in tb if f.filename == '<dynamic_function>']
            msg = f"Error in dynamic function execution: {e}"
            if user_tb:
                msg += f"\n   Line {user_tb[-1].lineno}: {user_tb[-1].line}"
            raise RuntimeError(msg) from e
            
        # Unified return: (processed_value, updated_request)
        return context.get('result', bound_attr), context.get('request', request)