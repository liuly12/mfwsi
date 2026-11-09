# -*- coding: utf-8 -*-
"""IOManager: Orchestrates message passing and state updates."""
import copy
import logging
from typing import Dict, List, Any
from datetime import timedelta

from mfwsi.structure.module import Module
from mfwsi.utils.dict_tools import deep_copy
from .request import Request, InputEnquireTemplate, OutputNotifyTemplate
from .io_template import IOTemplate
from .records import IORecords

logger = logging.getLogger(__name__)

class IOManager:
    """Manages the external inputs and outputs of a Module."""

    def __init__(self, module: Module, io_template: IOTemplate):
        self.module = module
        
        self.inputs = {attr: None for attr in self.module._attr_types['inputs']}
        self.outputs = {attr: None for attr in self.module._attr_types['outputs']}
        self._sync_from_module()
        
        self.inputs_default = {attr: deep_copy(getattr(self.module, attr)) for attr in self.inputs}
        self.outputs_default = {attr: deep_copy(getattr(self.module, attr)) for attr in self.outputs}
        
        self.records = IORecords(list(self.inputs.keys()), list(self.outputs.keys()))
        
        self.request_templates = {'input_enquire': {}, 'output_notify': {}}
        self.handler_templates = {}
        
        self._request_lib = io_template.request_templates
        self._handler_lib = io_template.handler_templates
        
        self.connected_arcs = {'receiving': {}, 'sending': {}}

    def _sync_from_module(self):
        for attr in self.inputs:
            self.inputs[attr] = deep_copy(getattr(self.module, attr))
        for attr in self.outputs:
            self.outputs[attr] = deep_copy(getattr(self.module, attr))

    def register_arcs(self):
        """Bind arcs to request/handler templates."""
        # 1. Register Requests
        for req_type, attr_templates in self._request_lib.items():
            for self_attr, key_templates in attr_templates.items():
                for req_key, req_tmpl in key_templates.items():
                    tmpl = copy.deepcopy(req_tmpl)
                    tmpl.arcs = []
                    tmpl.arc_ratios = {}
                    
                    for arc_name, arc in self.connected_arcs['sending'].items():
                        if arc.to_node._type == tmpl.to_module_type:
                            tmpl.arcs.append(arc_name)
                            tmpl.arc_ratios[arc_name] = arc.ratios.get(self_attr, 1.0)
                            
                    if tmpl.arcs:
                        self.request_templates[req_type].setdefault(self_attr, {})[req_key] = tmpl

        # 2. Register Handlers (Inputs only)
        for input_attr in self.inputs.keys():
            lib_handlers = self._handler_lib.get(input_attr, {})
            
            for arc in self.connected_arcs['receiving'].values():
                for h_key, h_tmpl in lib_handlers.items():
                    if arc.from_node._type == h_key[0] or h_key[0] == '*':
                        self.handler_templates.setdefault(input_attr, {})[h_key] = h_tmpl

    def prepare_step(self):
        """Called BEFORE module.run_behaviours()."""
        self._dispatch_requests('input_enquire')
        for attr in self.inputs:
            setattr(self.module, attr, deep_copy(self.inputs[attr]))

    def finalize_step(self):
        """Called AFTER module.run_behaviours()."""
        for attr in self.outputs:
            self.outputs[attr] = deep_copy(getattr(self.module, attr))
        self._dispatch_requests('output_notify')

    def _dispatch_requests(self, req_type: str):
        bc_attr_type = req_type.split('_')[0] + 's'
        
        for self_attr, templates in self.request_templates[req_type].items():
            for req_key, tmpl in templates.items():
                attr_records = getattr(self.records, f"{bc_attr_type.rstrip('s')}_records")[self_attr]
                
                for arc_name in tmpl.arcs:
                    arc = self.connected_arcs['sending'][arc_name]
                    arc_ratio = tmpl.arc_ratios[arc_name]
                    aux_vals = {k: getattr(self.module, k) for k in tmpl.auxiliary_attrs}
                    
                    # Polymorphic dispatch
                    if isinstance(tmpl, InputEnquireTemplate):
                        info = tmpl.enquire_attrs
                        target_handler = (info, '_general_enquire')
                        info = tmpl.preprocessor(info, aux_vals, arc_ratio)
                        
                    elif isinstance(tmpl, OutputNotifyTemplate):
                        target_val = getattr(self, bc_attr_type)[self_attr]
                        info = tmpl.preprocessor(deep_copy(target_val), aux_vals, arc_ratio)
                        target_handler = (tmpl.target_attr, tmpl.target_handler)
                    
                    request = Request(
                        _type=req_type, self_attr=self_attr,
                        target_attr_handler=target_handler,
                        valid_until=self.module.t + timedelta(seconds=self.module.delta_t),
                        info=info
                    )
                    arc.deliver_request(request)
                    
                    if tmpl.distribute_mode == 'sequential':
                        collector_vals = tmpl.postprocessor(attr_records, aux_vals)
                        if collector_vals is not None:
                            getattr(self, bc_attr_type)[self_attr] = collector_vals
                            
                if tmpl.distribute_mode == 'parallel':
                    aux_vals = {k: getattr(self.module, k) for k in tmpl.auxiliary_attrs}
                    collector_vals = tmpl.postprocessor(attr_records, aux_vals)
                    if collector_vals is not None:
                        getattr(self, bc_attr_type)[self_attr] = collector_vals

    def handle_request(self, arc_name: str, from_module_type: str, request: Request) -> Request:
        if request._type == 'input_enquire':
            request.feedback = self._general_enquire(request.info)
            
        elif request._type == 'output_notify':
            target_attr, target_handler = request.target_attr_handler
            handler_key = (from_module_type, target_handler)
            wildcard_key = ('*', target_handler)
            
            attr_handlers = self.handler_templates.get(target_attr, {})
            
            if handler_key in attr_handlers:
                tmpl = attr_handlers[handler_key]
            elif wildcard_key in attr_handlers:
                tmpl = attr_handlers[wildcard_key]
            else:
                raise ValueError(
                    f"[{self.module._name}] No valid handler found for attribute '{target_attr}' "
                    f"from '{from_module_type}' (handler_name: '{target_handler}'). "
                    f"Please explicitly register it in the IOTemplate. Implicit passthrough is forbidden."
                )
                
            aux_vals = {k: getattr(self.module, k) for k in tmpl.auxiliary_attrs}
            tmpl.check_type(request.info)
            
            new_val, request = tmpl.handler(self.inputs[target_attr], request, aux_vals)
            self.inputs[target_attr] = new_val
            self.records.add_input_record(target_attr, arc_name, request.valid_until, new_val)
            
        return request

    def record_request_feedback(self, arc_name: str, self_attr: str, request: Request):
        bc_attr_type = request._type.split('_')[0] + '_records'
        getattr(self.records, bc_attr_type)[self_attr][(arc_name, request.valid_until)] = request.feedback

    def _general_enquire(self, attrs: List[str]) -> Dict[str, Any]:
        feedback = {}
        for attr in attrs:
            if attr in self.inputs:
                val = self.inputs[attr]
            elif attr in self.outputs:
                val = self.outputs[attr]
            else:
                val = getattr(self.module, attr)
            feedback[attr] = deep_copy(val)
        return feedback

    def reset_timestep(self):
        self.records.clean_expired(self.module.t)
        for attr in self.inputs:
            self.inputs[attr] = self.records.get_latest_input(attr, self.inputs_default[attr])
        self.outputs = deep_copy(self.outputs_default)