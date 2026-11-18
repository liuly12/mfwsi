# -*- coding: utf-8 -*-
"""Request entity and its templates for external communication."""
from dataclasses import dataclass
from typing import List, Any, Tuple, Optional
from datetime import datetime
import logging

from mfwsi.core.template_base import TemplateBase
from mfwsi.utils.dict_tools import deep_copy
from mfwsi.communication.io.dynamic_function import DynamicFunction
import numpy as np

logger = logging.getLogger(__name__)

@dataclass
class Request:
    """Message payload for inter-module communication."""
    _type: str
    self_attr: str
    target_attr_handler: Any
    valid_until: datetime
    info: Any = None
    feedback: Any = None


class BaseRequestTemplate(TemplateBase):
    """Base class for all request templates."""
    
    _rebindable_attrs = ('preprocessor', 'postprocessor')
    
    def __init__(self, request_name: str, self_attr: str, to_module_type: str,
                 distribute_mode: str = 'sequential',
                 preprocessor: Optional[DynamicFunction] = None, 
                 postprocessor: Optional[DynamicFunction] = None,
                 auxiliary_attrs: List[str] = None):
        super().__init__()
        self.request_name = request_name
        self.self_attr = self_attr
        self.to_module_type = to_module_type
        self.distribute_mode = distribute_mode
        self.auxiliary_attrs = auxiliary_attrs or []
            
        self.validate()
        
        # Ensure strict type checking, no inject_to allowed here
        if preprocessor is not None and not isinstance(preprocessor, DynamicFunction):
            raise TypeError(f"preprocessor for '{self.request_name}' must be a DynamicFunction.")
        if postprocessor is not None and not isinstance(postprocessor, DynamicFunction):
            raise TypeError(f"postprocessor for '{self.request_name}' must be a DynamicFunction.")
            
        self.preprocessor = preprocessor if preprocessor else self._default_preprocessor
        self.postprocessor = postprocessor if postprocessor else self._default_postprocessor

    def validate(self):
        if self.distribute_mode not in {'sequential', 'parallel'}:
            raise ValueError(f"Invalid distribute_mode: {self.distribute_mode}")

    def _default_preprocessor(self, bound_attr, request, aux_attrs, attr_records):
        raise NotImplementedError

    def _default_postprocessor(self, bound_attr, request, aux_attrs, attr_records):
        raise NotImplementedError


class InputEnquireTemplate(BaseRequestTemplate):
    """Template specifically for querying (pulling) data from another module."""
    def __init__(self, request_name: str, self_attr: str, to_module_type: str, 
                 enquire_attrs: Tuple[str, ...], **kwargs):
        self.enquire_attrs = enquire_attrs
        self.request_type = 'input_enquire'
        if not isinstance(enquire_attrs, tuple) or not all(isinstance(a, str) for a in enquire_attrs):
            raise ValueError("enquire_attrs must be a tuple of strings.")
        super().__init__(request_name, self_attr, to_module_type, **kwargs)

    def _default_preprocessor(self, bound_attr, request, aux_attrs, attr_records):
        # For enquire, populate request.info with the target attributes to query
        request.info = {attr: None for attr in self.enquire_attrs}
        return None, request

    def _default_postprocessor(self, bound_attr, request, aux_attrs, attr_records):
        if not attr_records:
            return None, request
        
        latest_record = attr_records.latest
        if isinstance(latest_record, dict) and latest_record:
            if len(self.enquire_attrs) == 1:
                return deep_copy(latest_record[self.enquire_attrs[0]]), request
            else:
                return deep_copy(latest_record), request
        return None, request


class OutputNotifyTemplate(BaseRequestTemplate):
    """Template specifically for pushing (notifying) data to another module."""
    def __init__(self, request_name: str, self_attr: str, to_module_type: str,
                 target_attr: str, target_handler: str, **kwargs):
        self.target_attr = target_attr
        self.target_handler = target_handler
        self.request_type = 'output_notify'
        super().__init__(request_name, self_attr, to_module_type, **kwargs)

    def _default_preprocessor(self, bound_attr, request, aux_attrs, attr_records):
        """
        Default preprocessor behavior.
        
        - arc_ratio is None: user did not request scaling → pass through unchanged.
        - arc_ratio is a number and payload is scalable (int/float/ndarray) → apply scaling.
        - arc_ratio is a number but payload is not scalable → fail fast.
          The user explicitly set 'ratios' on the Arc, meaning scaling was intended,
          but the default preprocessor cannot handle this payload type.
          A custom preprocessor is required.
        """
        arc_ratio = aux_attrs.get('_arc_ratio')

        if arc_ratio is None:
            # User did not request scaling
            request.info = bound_attr
        elif isinstance(bound_attr, (int, float, np.ndarray)):
            # Scalable payload - apply ratio
            request.info = bound_attr * arc_ratio
        else:
            # User requested scaling but payload is not scalable - fail fast
            raise TypeError(
                f"Default preprocessor of '{self.request_name}' cannot scale payload "
                f"of type '{type(bound_attr).__name__}' (arc_ratio={arc_ratio}). "
                f"The Arc specifies 'ratios' for '{self.self_attr}', which means scaling "
                f"was intended. The default preprocessor only supports int, float, and "
                f"numpy.ndarray. "
                f"Either: (1) remove 'ratios' from the Arc if scaling is not needed, "
                f"or (2) write a custom DynamicFunction preprocessor that handles scaling "
                f"for this payload type."
            )

        return None, request

    def _default_postprocessor(self, bound_attr, request, aux_attrs, attr_records):
        if not attr_records:
            return None, request
            
        if self.distribute_mode == 'sequential':
            return deep_copy(attr_records.latest), request
        else:
            valid_values = [v for v in attr_records.values() if v is not None]
            result = sum(valid_values) if valid_values else None
            return result, request