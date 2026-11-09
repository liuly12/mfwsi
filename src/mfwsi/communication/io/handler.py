# -*- coding: utf-8 -*-
"""Handler template for passively processing incoming requests."""
from typing import List, Tuple, Callable, Any
import builtins
import logging

from mfwsi.core.template_base import TemplateBase

logger = logging.getLogger(__name__)

class HandlerTemplate(TemplateBase):
    """Template for handling incoming requests (Handler)."""

    def __init__(self, handler_name: str, self_attr: str, handler: Callable,
                 from_module_type: str = None, accepted_info_type: str = None,
                 auxiliary_attrs: List[str] = None, dependencies: List[Tuple[str, str, str]] = None):
        super().__init__()
        
        self.handler_name = handler_name
        self.self_attr = self_attr
        self.from_module_type = from_module_type
        self.accepted_info_type = accepted_info_type
        self.auxiliary_attrs = auxiliary_attrs or []
        
        for dep in (dependencies or []):
            alias, module_path = dep[:2]
            class_name = dep[2] if len(dep) == 3 else ''
            self.dep_manager.register(alias, module_path, class_name)
            
        self.validate()
        
        if not handler:
            raise ValueError(f"Handler '{handler_name}' must provide a callable function. Implicit passthrough is forbidden.")
        self.handler = self.dep_manager.inject_to(handler)

    def validate(self):
        if not all([self.from_module_type, self.accepted_info_type]):
            raise ValueError("Handler requires both 'from_module_type' and 'accepted_info_type'")

    def check_type(self, request_info: Any):
        if self.accepted_info_type == 'NoneType':
            return
            
        try:
            expected_type = getattr(builtins, self.accepted_info_type)
        except AttributeError:
            try:
                expected_type = self.dep_manager._load_dependencies()[self.accepted_info_type]
            except KeyError:
                raise ValueError(f"Type '{self.accepted_info_type}' not found in builtins or dependencies.")
                
        if not isinstance(request_info, expected_type):
            raise TypeError(f"Handler expects {expected_type.__name__}, got {type(request_info).__name__}")