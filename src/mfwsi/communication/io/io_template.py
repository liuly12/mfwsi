# -*- coding: utf-8 -*-
"""IOTemplate configuration class."""
from typing import List
from mfwsi.core.template_base import TemplateBase
from .request import BaseRequestTemplate
from .handler import HandlerTemplate

class IOTemplate(TemplateBase):
    """Configures the external communication behavior for a module."""

    def __init__(self):
        super().__init__()
        self.request_templates = {'input_enquire': {}, 'output_notify': {}}
        self.handler_templates = {} # Flattened

    def add_request_templates(self, templates: List[BaseRequestTemplate]):
        for t in templates:
            key = (t.to_module_type, t.request_name)
            self.request_templates[t.request_type].setdefault(t.self_attr, {})[key] = t

    def add_handler_templates(self, templates: List[HandlerTemplate]):
        for t in templates:
            key = (t.from_module_type, t.handler_name)
            self.handler_templates.setdefault(t.self_attr, {})[key] = t