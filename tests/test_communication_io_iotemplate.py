# -*- coding: utf-8 -*-
from mfwsi.communication.io.io_template import IOTemplate
from mfwsi.communication.io.request import InputEnquireTemplate, OutputNotifyTemplate
from mfwsi.communication.io.handler import HandlerTemplate
from mfwsi.communication.io.dynamic_function import DynamicFunction

dummy_handler = DynamicFunction("result = bound_attr")

def test_add_request_templates():
    io_tmpl = IOTemplate()
    req1 = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('out1',))
    req2 = OutputNotifyTemplate('r2', 'out2', 'ModuleB', target_attr='in2', target_handler='h1')
    
    io_tmpl.add_request_templates([req1, req2])
    
    assert ('ModuleA', 'r1') in io_tmpl.request_templates['input_enquire']['in1']
    assert ('ModuleB', 'r2') in io_tmpl.request_templates['output_notify']['out2']

def test_add_handler_templates():
    io_tmpl = IOTemplate()
    h1 = HandlerTemplate('h1', 'in1', dummy_handler, from_module_type='ModuleA', accepted_info_type='float')
    io_tmpl.add_handler_templates([h1])
    
    assert ('ModuleA', 'h1') in io_tmpl.handler_templates['in1']