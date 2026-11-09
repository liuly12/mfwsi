# -*- coding: utf-8 -*-
"""Request entity and its templates for external communication."""
from dataclasses import dataclass
from typing import List, Dict, Any, Callable, Tuple, Optional
from datetime import datetime
import logging

from mfwsi.core.template_base import TemplateBase
from mfwsi.utils.dict_tools import deep_copy

logger = logging.getLogger(__name__)

@dataclass
class Request:
    """Message payload for inter-module communication."""
    _type: str                   # 'input_enquire' or 'output_notify'
    self_attr: str               # The attribute on the sender side
    target_attr_handler: Any     # Tuple for notify, or list of attrs for enquire
    valid_until: datetime
    info: Any                    # The payload data
    feedback: Any = None         # The returned data


class BaseRequestTemplate(TemplateBase):
    """Base class for all request templates."""
    def __init__(self, request_name: str, self_attr: str, to_module_type: str,
                 distribute_mode: str = 'sequential',
                 preprocessor: Optional[Callable] = None, postprocessor: Optional[Callable] = None,
                 auxiliary_attrs: List[str] = None, dependencies: List[Tuple[str, str, str]] = None):
        super().__init__()
        self.request_name = request_name
        self.self_attr = self_attr
        self.to_module_type = to_module_type
        self.distribute_mode = distribute_mode
        self.auxiliary_attrs = auxiliary_attrs or []
        
        for dep in (dependencies or []):
            self.dep_manager.register(dep[0], dep[1], dep[2] if len(dep) == 3 else '')
            
        self.validate()
        
        self.preprocessor = self.dep_manager.inject_to(preprocessor) if preprocessor else self._default_preprocessor
        self.postprocessor = self.dep_manager.inject_to(postprocessor) if postprocessor else self._default_postprocessor

    def validate(self):
        if self.distribute_mode not in {'sequential', 'parallel'}:
            raise ValueError(f"Invalid distribute_mode: {self.distribute_mode}")

    def _default_preprocessor(self, attr_value, auxiliary_attrs=None, arc_ratio=None):
        raise NotImplementedError

    def _default_postprocessor(self, attr_records: Dict, auxiliary_attrs=None):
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

    def _default_preprocessor(self, attr_value, auxiliary_attrs=None, arc_ratio=None):
        # For enquire, there is no payload data to preprocess
        return {attr: None for attr in self.enquire_attrs}

    def _default_postprocessor(self, attr_records: Dict, auxiliary_attrs=None):
        values = list(attr_records.values())
        return deep_copy(list(values[0].values())[0]) if values else None


class OutputNotifyTemplate(BaseRequestTemplate):
    """Template specifically for pushing (notifying) data to another module."""
    def __init__(self, request_name: str, self_attr: str, to_module_type: str,
                 target_attr: str, target_handler: str, **kwargs):
        self.target_attr = target_attr
        self.target_handler = target_handler
        self.request_type = 'output_notify'
        super().__init__(request_name, self_attr, to_module_type, **kwargs)

    def _default_preprocessor(self, attr_value, auxiliary_attrs=None, arc_ratio=None):
        return attr_value * arc_ratio if arc_ratio else attr_value

    def _default_postprocessor(self, attr_records: Dict, auxiliary_attrs=None):
        values = list(attr_records.values())
        if not values:
            return None
        if self.distribute_mode == 'sequential':
            return deep_copy(values[-1])
        else:
            valid_values = [v for v in values if v is not None]
            return sum(valid_values) if valid_values else None