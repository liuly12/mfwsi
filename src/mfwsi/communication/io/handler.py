# -*- coding: utf-8 -*-
"""Handler template for passively processing incoming requests."""
from typing import List, Any, Union
import builtins
import logging

from mfwsi.core.template_base import TemplateBase
from mfwsi.communication.io.dynamic_function import DynamicFunction

logger = logging.getLogger(__name__)

class HandlerTemplate(TemplateBase):
    """Template for handling incoming requests (Handler)."""
    
    _rebindable_attrs = ('handler',)

    def __init__(self, handler_name: str, self_attr: str, handler: DynamicFunction,
                 from_module_type: str = None, accepted_info_type: Union[str, type] = None,
                 auxiliary_attrs: List[str] = None):
        super().__init__()
        
        self.handler_name = handler_name
        self.self_attr = self_attr
        self.from_module_type = from_module_type
        self.accepted_info_type = accepted_info_type
        self.auxiliary_attrs = auxiliary_attrs or []
            
        self.validate()
        
        if not isinstance(handler, DynamicFunction):
            raise ValueError(
                f"Handler '{handler_name}' must be a DynamicFunction. "
                f"Implicit passthrough is forbidden."
            )
        self.handler = handler

    def validate(self):
        if not all([self.from_module_type, self.accepted_info_type]):
            raise ValueError("Handler requires both 'from_module_type' and 'accepted_info_type'")

    def check_type(self, request_info: Any):
        """Verify the incoming payload type."""
        if self.accepted_info_type in ('NoneType', None, type(None)):
            return
            
        if isinstance(self.accepted_info_type, type):
            expected_type = self.accepted_info_type
        else:
            try:
                expected_type = getattr(builtins, self.accepted_info_type)
            except AttributeError:
                handler_deps = getattr(self.handler, '_loaded_deps', {})
                if self.accepted_info_type in handler_deps:
                    expected_type = handler_deps[self.accepted_info_type]
                else:
                    raise ValueError(
                        f"Type '{self.accepted_info_type}' not found in builtins or executor dependencies. "
                        f"Please pass the actual type object (e.g., accepted_info_type=dict)."
                    )
                
        if not isinstance(request_info, expected_type):
            expected_name = getattr(expected_type, '__name__', str(expected_type))
            actual_name = type(request_info).__name__
            raise TypeError(f"Handler '{self.handler_name}' expects {expected_name}, but got {actual_name}.")