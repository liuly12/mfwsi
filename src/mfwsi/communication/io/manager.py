# -*- coding: utf-8 -*-
"""IOManager: Orchestrates message passing and state updates."""
import copy
import logging
from typing import Dict, List, Any
from datetime import timedelta

from mfwsi.structure.module import Module
from mfwsi.utils.dict_tools import deep_copy, merge_nested_dict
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
        """Bind arcs to request/handler templates. No auto-decisions."""
        for req_type, attr_templates in self._request_lib.items():
            for self_attr, key_templates in attr_templates.items():
                for req_key, req_tmpl in key_templates.items():
                    tmpl = copy.deepcopy(req_tmpl)
                    tmpl.arcs = []
                    tmpl.arc_ratios = {}
    
                    for arc_name, arc in self.connected_arcs['sending'].items():
                        if arc.to_node._type == tmpl.to_module_type:
                            tmpl.arcs.append(arc_name)
                            tmpl.arc_ratios[arc_name] = arc.ratios.get(self_attr)
    
                    if tmpl.arcs:
                        if (tmpl.distribute_mode == 'parallel' 
                            and all(v is None for v in tmpl.arc_ratios.values())):
                            logger.info(
                                f"[{self.module._name}.{tmpl.request_name}] parallel mode "
                                f"with {len(tmpl.arcs)} arcs but no 'ratios' specified. "
                                f"Each arc will receive the FULL payload (100%). "
                                f"To distribute, specify 'ratios' on each Arc."
                            )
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
                aux_base = {k: getattr(self.module, k) for k in tmpl.auxiliary_attrs}
                aux_base.setdefault('_name', self.module._name)
    
                if tmpl.distribute_mode == 'sequential':
                    self._dispatch_sequential(tmpl, req_type, self_attr, aux_base, attr_records, bc_attr_type)
                else:  # parallel
                    self._dispatch_parallel(tmpl, req_type, self_attr, aux_base, attr_records, bc_attr_type)
    
    
    def _dispatch_sequential(self, tmpl, req_type, self_attr, aux_base, attr_records, bc_attr_type):
        """Sequential: send one → collect one → update → send next. Each arc uses the latest value."""
        for arc_name in tmpl.arcs:
            current_value = getattr(self, bc_attr_type)[self_attr]  # ← latest value, updated by prior collector
            arc_ratio = tmpl.arc_ratios[arc_name]
    
            aux_vals = {**aux_base, '_arc_ratio': arc_ratio}
            request = self._build_and_preprocess(tmpl, req_type, self_attr, current_value, aux_vals)
    
            self.connected_arcs['sending'][arc_name].deliver_request(request)
    
            collector_vals, _ = tmpl.postprocessor(None, None, aux_vals, attr_records)
            if collector_vals is not None:
                getattr(self, bc_attr_type)[self_attr] = collector_vals
    
    
    def _dispatch_parallel(self, tmpl, req_type, self_attr, aux_base, attr_records, bc_attr_type):
        """Parallel: send all arcs with a single snapshot value, then collect once."""
        snapshot_value = getattr(self, bc_attr_type)[self_attr]  # ← snapshot before any dispatch
    
        for arc_name in tmpl.arcs:
            arc_ratio = tmpl.arc_ratios[arc_name]
            aux_vals = {**aux_base, '_arc_ratio': arc_ratio}
            request = self._build_and_preprocess(tmpl, req_type, self_attr, snapshot_value, aux_vals)
            self.connected_arcs['sending'][arc_name].deliver_request(request)
    
        # Collect once after all arcs are sent
        collector_vals, _ = tmpl.postprocessor(None, None, aux_base, attr_records)
        if collector_vals is not None:
            getattr(self, bc_attr_type)[self_attr] = collector_vals
    
    
    def _build_and_preprocess(self, tmpl, req_type, self_attr, bound_attr_value, aux_vals):
        """Build the Request skeleton and run the preprocessor."""
        if isinstance(tmpl, InputEnquireTemplate):
            target_handler = (tmpl.enquire_attrs, '_general_enquire')
            bound_attr = tmpl.enquire_attrs
        elif isinstance(tmpl, OutputNotifyTemplate):
            target_handler = (tmpl.target_attr, tmpl.target_handler)
            bound_attr = deep_copy(bound_attr_value)
        else:
            raise TypeError(f"Unknown template type: {type(tmpl).__name__}")
    
        request = Request(
            _type=req_type,
            self_attr=self_attr,
            target_attr_handler=target_handler,
            valid_until=self.module.t + timedelta(seconds=self.module.delta_t),
            info=None,
        )

        _, request = tmpl.preprocessor(bound_attr, request, aux_vals, None)
    
        if request.info is None:
            raise ValueError(
                f"Preprocessor for '{tmpl.request_name}' did not populate 'request.info'. "
                f"The new API requires preprocessors to assign directly to 'request.info' "
                f"(e.g., `request.info = ...`), not to return a value via `result`."
            )
        return request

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
            aux_vals.setdefault('_name', self.module._name)
            tmpl.check_type(request.info)
            
            # 3. Execute handler
            new_val, updated_request = tmpl.handler(self.inputs[target_attr], request, aux_vals, None)
            
            self.inputs[target_attr] = new_val
            self.records.add_input_record(target_attr, arc_name, updated_request.valid_until, new_val)
            return updated_request
            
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
    
    def save_lib_to_yaml(self, path: str) -> None:
        """Save the class-level IO declarations (not instance bindings)."""
        tmpl = IOTemplate()
        tmpl.request_templates = copy.deepcopy(self._request_lib)
        tmpl.handler_templates = copy.deepcopy(self._handler_lib)
        tmpl.save_to_yaml(path)
        logger.info(f"Saved IO declarations to {path}")
    
    def extend_lib(self, extra_io_template, *, copy: bool = False) -> None:
        """Merge an ``IOTemplate``'s declarations into this manager's live lib.
    
        Uses the same key rules as ``IOTemplate.add_*_templates``:
          request  -> {req_type: {self_attr: {(to_module_type, request_name): tmpl}}}
          handler  -> {self_attr: {(from_module_type, handler_name): tmpl}}
    
        Idempotent re-adding is allowed; overriding an *existing different* entry
        logs a WARNING (not an error -- re-loading io_lib is a normal case).
        Call ``model.initialize()`` afterwards to re-derive templates, and
        ``save_lib_to_yaml()`` to persist the merged lib back to disk.
    
        Args:
            extra_io_template: an ``IOTemplate`` built with ``add_*_templates``.
            copy: deep-copy incoming templates (default False -> share references).
        """
        if not isinstance(extra_io_template, IOTemplate):
            raise TypeError(
                f"extend_lib expects an IOTemplate, got "
                f"{type(extra_io_template).__name__}."
            )
    
        def _warn(key, old, new):
            logger.warning(
                "[IOManager] IO entry %s overridden by extend_lib "
                "(old=%r -> new=%r).", key,
                getattr(old, 'request_name', getattr(old, 'handler_name', old)),
                getattr(new, 'request_name', getattr(new, 'handler_name', new)),
            )
    
        for req_type in ('input_enquire', 'output_notify'):
            merge_nested_dict(
                self._request_lib.setdefault(req_type, {}),
                extra_io_template.request_templates.get(req_type, {}),
                copy=copy, on_conflict=_warn,
            )
    
        merge_nested_dict(
            self._handler_lib,
            extra_io_template.handler_templates,
            copy=copy, on_conflict=_warn,
        )
    
    
    def remove_handler_from_lib(self, self_attr, from_module_type, handler_name):
        """Remove a registered handler by (self_attr, (from_module_type, handler_name)).
    
        Symmetric counterpart to extend_lib. Idempotent: removing a key that is
        absent is a no-op (WARNING, not error). Empty intermediate dicts are
        pruned so the lib stays clean.
        """
        key = (from_module_type, handler_name)
        attr_lib = self._handler_lib.get(self_attr)
        if attr_lib is None or key not in attr_lib:
            logging.warning(
                'remove_handler: no handler %r on attr %r -- nothing removed',
                handler_name, self_attr,
            )
            return
        removed = attr_lib.pop(key)
        logging.info(
            'remove_handler: removed %r handler %r on attr %r',
            from_module_type, handler_name, self_attr,
        )
        # prune empty intermediate dict so lookups stay honest
        if not attr_lib:
            del self._handler_lib[self_attr]
        return removed
    
    
    def remove_request_from_lib(self, request_type, self_attr, to_module_type, request_name):
        key = (to_module_type, request_name)
        inner = self._request_lib.get(request_type, {}).get(self_attr)
        if inner is None or key not in inner:
            logging.warning(
                'remove_request: no request %r on attr %r -- nothing removed',
                request_name, self_attr,
            )
            return
        removed = inner.pop(key)
        if not inner:
            del self._request_lib[request_type][self_attr]
        return removed