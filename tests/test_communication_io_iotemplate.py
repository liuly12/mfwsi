# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.io.io_template import IOTemplate
from mfwsi.communication.io.request import InputEnquireTemplate, OutputNotifyTemplate
from mfwsi.communication.io.handler import HandlerTemplate
from mfwsi.communication.io.dynamic_function import DynamicFunction

dummy_handler = DynamicFunction("result = bound_attr")


def test_initial_structure():
    """IOTemplate starts with exactly two request_types and empty handlers."""
    io_tmpl = IOTemplate()
    assert set(io_tmpl.request_templates.keys()) == {'input_enquire', 'output_notify'}
    assert io_tmpl.request_templates['input_enquire'] == {}
    assert io_tmpl.request_templates['output_notify'] == {}
    assert io_tmpl.handler_templates == {}


def test_add_request_templates():
    io_tmpl = IOTemplate()
    req1 = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('out1',))
    req2 = OutputNotifyTemplate('r2', 'out2', 'ModuleB', target_attr='in2', target_handler='h1')

    io_tmpl.add_request_templates([req1, req2])

    assert ('ModuleA', 'r1') in io_tmpl.request_templates['input_enquire']['in1']
    assert ('ModuleB', 'r2') in io_tmpl.request_templates['output_notify']['out2']


def test_add_handler_templates():
    io_tmpl = IOTemplate()
    h1 = HandlerTemplate('h1', 'in1', dummy_handler,
                         from_module_type='ModuleA', accepted_info_type='float')
    io_tmpl.add_handler_templates([h1])

    assert ('ModuleA', 'h1') in io_tmpl.handler_templates['in1']


def test_add_empty_lists_is_safe():
    """Passing empty lists must not mutate the template."""
    io_tmpl = IOTemplate()
    io_tmpl.add_request_templates([])
    io_tmpl.add_handler_templates([])
    assert io_tmpl.request_templates['input_enquire'] == {}
    assert io_tmpl.request_templates['output_notify'] == {}
    assert io_tmpl.handler_templates == {}


def test_multiple_calls_same_self_attr_accumulate():
    """setdefault ensures repeated calls for the same self_attr append, not overwrite."""
    io_tmpl = IOTemplate()
    req_a = InputEnquireTemplate('ra', 'in1', 'ModA', enquire_attrs=('x',))
    req_b = InputEnquireTemplate('rb', 'in1', 'ModB', enquire_attrs=('y',))

    # Two separate calls with the same self_attr='in1'
    io_tmpl.add_request_templates([req_a])
    io_tmpl.add_request_templates([req_b])

    inner = io_tmpl.request_templates['input_enquire']['in1']
    assert ('ModA', 'ra') in inner
    assert ('ModB', 'rb') in inner
    assert len(inner) == 2


def test_duplicate_key_overwrites():
    """Adding the same (module_type, name) + self_attr twice overwrites the previous entry."""
    io_tmpl = IOTemplate()
    req_v1 = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('old',))
    req_v2 = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('new',))

    io_tmpl.add_request_templates([req_v1])
    io_tmpl.add_request_templates([req_v2])

    stored = io_tmpl.request_templates['input_enquire']['in1'][('ModuleA', 'r1')]
    # The second addition should have replaced the first
    assert stored is req_v2
    assert stored.enquire_attrs == ('new',)


def test_multiple_handlers_same_self_attr():
    """Multiple handlers under the same self_attr coexist in the inner dict."""
    io_tmpl = IOTemplate()
    h1 = HandlerTemplate('h1', 'in1', dummy_handler,
                         from_module_type='ModuleA', accepted_info_type='float')
    h2 = HandlerTemplate('h2', 'in1', dummy_handler,
                         from_module_type='ModuleB', accepted_info_type='str')

    io_tmpl.add_handler_templates([h1, h2])

    inner = io_tmpl.handler_templates['in1']
    assert ('ModuleA', 'h1') in inner
    assert ('ModuleB', 'h2') in inner
    assert len(inner) == 2