# -*- coding: utf-8 -*-
"""
Created on Thu Oct 29 16:46:15 2026

@author: leyan

Mathematical formula evaluation for module initialization.
"""
import math
from typing import Dict, Any, Set, List


class ExpressionError(Exception):
    """Exception raised for errors during expression evaluation."""
    pass


class DeferredExpr:
    """
    A deferred evaluation expression for mathematical formulas.
    
    Used in module configurations to represent an attribute whose value needs to be 
    calculated from a parent module's context. 
    
    Usage:
        DeferredExpr('{self.area} * {self.depression_storage_depth}',
                      variables={'self.area', 'self.depression_storage_depth'})
    """

    def __init__(self, expression: str, variables: Set[str]):
        """
        Args:
            expression: The mathematical formula string with placeholders, e.g., '{a} + {b}'.
            variables: A set of variable names required to evaluate the expression.
        """
        self.expression = expression
        self.variables = variables
    
    def evaluate(self, context: Dict[str, Any], extra_namespace: Dict[str, Any] = None) -> Any:
        """
        Safely evaluates the expression within the given context.
        
        Args:
            context: Mapping of variable names to values, e.g., {'self.area': 2000}
            extra_namespace: Additional functions allowed in the evaluation scope.
        
        Returns:
            The evaluated result.
        
        Raises:
            ExpressionError: If required variables are missing or expression is invalid.
        """
        # Check if all required variables are provided in the context
        missing = [var for var in self.variables if var not in context]
        if missing:
            raise ExpressionError(f"Expression '{self.expression}' missing variables: {missing}")

        try:
            resolved = self.expression
            for var in self.variables:
                # Replace {var_name} with the actual value from context
                resolved = resolved.replace(f'{{{var}}}', repr(context[var]))

            safe_namespace = {
                '__builtins__': {},
                'min': min,
                'max': max,
                'abs': abs,
                'round': round,
                'int': int,
                'float': float,
                'bool': bool,
                'math': math,
            }
            if extra_namespace:
                safe_namespace.update(extra_namespace)
            
            return eval(resolved, {'__builtins__': {}}, safe_namespace)
        except Exception as e:
            raise ExpressionError(f"Expression '{self.expression}' evaluation failed: {str(e)}") from e

    def __repr__(self):
        return f"DeferredExpr({self.expression!r}, variables={self.variables!r})"

# =========================================================================
# Context Resolution Helpers (原 context_resolver 的功能)
# =========================================================================
def resolve_path_from(root_obj: Any, path_parts: List[str], full_path: str) -> Any:
    """Traverses an object's attributes to resolve a dot-separated path."""
    current = root_obj
    walked = []
    for i, part in enumerate(path_parts):
        walked.append(part)
        partial_path = '.'.join(walked)
        
        if isinstance(current, list) and part.isdigit():
            idx = int(part)
            if idx >= len(current):
                raise IndexError(f"Index {idx} out of range for path '{full_path}'")
            current = current[idx]
            continue
    
        if not hasattr(current, part):
            raise AttributeError(f"Attribute '{part}' not found at '{partial_path}' in path '{full_path}'")
    
        current = getattr(current, part)
        
        # Ensure we only traverse deeper if it's a list or a CompositeModule
        if i < len(path_parts) - 1:
            if not isinstance(current, list) and not hasattr(current, '_defined_modules'):
                raise AttributeError(f"Cannot traverse into '{partial_path}' (Not a CompositeModule or list)")
            
    return current

def build_context(composite_obj: Any, required_vars: List[str]) -> Dict[str, Any]:
    """Builds a context dictionary for resolving expressions for a specific module."""
    context = {}
    for var_path in required_vars:
        parts = var_path.split('.')
        if len(parts) < 2:
            raise ValueError(f"Invalid dependency path '{var_path}'. Expected 'namespace.attr'.")
        
        first = parts[0]
        if first == 'self':
            start_obj = composite_obj
        elif first in composite_obj._defined_modules['static'] or first in composite_obj._defined_modules['dynamic']:
            start_obj = getattr(composite_obj, first)
        else:
            raise NameError(f"Module '{first}' not found in CompositeModule '{composite_obj._name}'.")
        
        context[var_path] = resolve_path_from(start_obj, parts[1:], var_path)
    return context
