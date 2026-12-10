# -*- coding: utf-8 -*-
import logging
import pytest
from datetime import datetime
from mfwsi.structure.module import Module
from mfwsi.communication.io.manager import IOManager
from mfwsi.communication.io.io_template import IOTemplate
from mfwsi.communication.io.request import Request, OutputNotifyTemplate
from mfwsi.communication.io.handler import HandlerTemplate
from mfwsi.communication.io.dynamic_function import DynamicFunction


class MockModule(Module):
    def __init__(self, name="TestMod"):
        super().__init__(name=name)
        if not hasattr(self, '_attr_types'):
            self._attr_types = {}
        self._attr_types['inputs'] = ['inflow']
        self._attr_types['outputs'] = ['outflow']
        self.inflow = 0.0
        self.outflow = 0.0
        self.t = datetime(2024, 1, 1)
        self.delta_t = 3600


@pytest.fixture
def mock_io_template():
    io_tmpl = IOTemplate()
    req = OutputNotifyTemplate(
        'req_out', 'outflow', 'TargetModule',
        target_attr='inflow', target_handler='default_h',
    )
    io_tmpl.add_request_templates([req])

    default_h = DynamicFunction("result = request.info")
    h = HandlerTemplate('default_h', 'inflow', default_h, 'SourceModule', 'float')
    io_tmpl.add_handler_templates([h])
    return io_tmpl


# ---------------------------------------------------------------------------
# Original (valid) tests
# ---------------------------------------------------------------------------

def test_io_manager_missing_handler_fail_fast(mock_io_template):
    """No matching handler -> must fail fast with explicit error."""
    mod = MockModule("Receiver")
    io_mgr = IOManager(mod, mock_io_template)

    req = Request('output_notify', 'sender_attr', ('inflow', 'missing_handler'), None, info=10)
    with pytest.raises(ValueError, match="No valid handler found"):
        io_mgr.handle_request('arc1', 'UnknownSource', req)


def test_io_manager_wildcard_matching():
    """A wildcard from_module_type ('*') should match any sender."""
    mod = MockModule("Receiver")
    io_tmpl = IOTemplate()
    io_mgr = IOManager(mod, io_tmpl)

    wild_func = DynamicFunction("result = request.info")
    h_wild = HandlerTemplate('wild_h', 'inflow', wild_func, '*', 'int')
    io_mgr.handler_templates['inflow'] = {('*', 'wild_h'): h_wild}

    req = Request('output_notify', 'src_attr', ('inflow', 'wild_h'), None, info=42)
    response = io_mgr.handle_request('arc1', 'AnyUnknownModule', req)

    assert response.info == 42
    assert io_mgr.inputs['inflow'] == 42


def test_io_manager_prepare_finalize(mock_io_template):
    """finalize_step must push module outputs into the manager snapshot."""
    mod = MockModule()
    io_mgr = IOManager(mod, mock_io_template)

    mod.outflow = 100.0
    io_mgr.finalize_step()
    assert io_mgr.outputs['outflow'] == 100.0


# ---------------------------------------------------------------------------
# Supplement: handle_request input_enquire branch (_general_enquire)
# ---------------------------------------------------------------------------

def test_handle_request_input_enquire_feedback():
    """input_enquire requests are answered from inputs/outputs without a handler."""
    mod = MockModule()
    io_mgr = IOManager(mod, IOTemplate())
    io_mgr.inputs['inflow'] = 7.5
    io_mgr.outputs['outflow'] = 8.5

    # info carries the list of attribute names to enquire
    req = Request('input_enquire', 'src_attr', (None, None), None, info=['inflow', 'outflow'])
    response = io_mgr.handle_request('arc1', 'SomeModule', req)  # depends on IORecords

    assert response.feedback == {'inflow': 7.5, 'outflow': 8.5}


def test_handle_request_exact_over_wildcard():
    """When both an exact (from_type, name) and a ('*', name) handler exist,
    the exact match must win."""
    mod = MockModule("Receiver")
    io_mgr = IOManager(mod, IOTemplate())

    exact_fn = DynamicFunction("result = request.info * 100")
    wild_fn = DynamicFunction("result = request.info")
    io_mgr.handler_templates['inflow'] = {
        ('SenderX', 'h'): HandlerTemplate('h', 'inflow', exact_fn, 'SenderX', 'int'),
        ('*', 'h'): HandlerTemplate('h', 'inflow', wild_fn, '*', 'int'),
    }

    req = Request('output_notify', 'src', ('inflow', 'h'), None, info=2)
    io_mgr.handle_request('arc1', 'SenderX', req)

    # exact handler applies *100
    assert io_mgr.inputs['inflow'] == 200


# ---------------------------------------------------------------------------
# Supplement: prepare_step syncs inputs back to module
# ---------------------------------------------------------------------------

def test_prepare_step_writes_inputs_to_module(mock_io_template):
    """prepare_step must copy manager inputs onto the module attributes."""
    mod = MockModule()
    io_mgr = IOManager(mod, mock_io_template)
    io_mgr.inputs['inflow'] = 5.5

    io_mgr.prepare_step()
    assert mod.inflow == 5.5


# ---------------------------------------------------------------------------
# Supplement: __init__ default snapshot
# ---------------------------------------------------------------------------

def test_init_snapshots_defaults():
    """inputs_default / outputs_default capture the attribute values at init."""
    mod = MockModule()
    mod.inflow = 3.0
    mod.outflow = 4.0
    io_mgr = IOManager(mod, IOTemplate())

    assert io_mgr.inputs_default['inflow'] == 3.0
    assert io_mgr.outputs_default['outflow'] == 4.0
    assert set(io_mgr.inputs.keys()) == {'inflow'}
    assert set(io_mgr.outputs.keys()) == {'outflow'}


# ---------------------------------------------------------------------------
# Supplement: extend_lib
# ---------------------------------------------------------------------------

def test_extend_lib_rejects_non_template():
    with pytest.raises(TypeError, match="expects an IOTemplate"):
        IOManager(MockModule(), IOTemplate()).extend_lib({"not": "a template"})


def test_extend_lib_merges_new_handler():
    base = IOManager(MockModule(), IOTemplate())
    h_fn = DynamicFunction("result = request.info")
    extra = IOTemplate()
    extra.add_handler_templates(
        [HandlerTemplate('h_new', 'inflow', h_fn, 'Src', 'int')]
    )

    base.extend_lib(extra)
    assert ('Src', 'h_new') in base._handler_lib.get('inflow', {})


# ---------------------------------------------------------------------------
# Supplement: remove_handler_from_lib / remove_request_from_lib
# ---------------------------------------------------------------------------

def test_remove_handler_from_lib_normal_and_prune():
    io_mgr = IOManager(MockModule(), IOTemplate())
    h_fn = DynamicFunction("result = request.info")
    io_mgr._handler_lib['inflow'] = {
        ('Src', 'h'): HandlerTemplate('h', 'inflow', h_fn, 'Src', 'int')
    }

    removed = io_mgr.remove_handler_from_lib('inflow', 'Src', 'h')
    assert removed is not None
    # empty intermediate dict must be pruned
    assert 'inflow' not in io_mgr._handler_lib


def test_remove_handler_from_lib_noop(caplog):
    io_mgr = IOManager(MockModule(), IOTemplate())
    with caplog.at_level(logging.WARNING):
        result = io_mgr.remove_handler_from_lib('inflow', 'NoSrc', 'no_h')
    assert result is None
    assert 'nothing removed' in caplog.text


def test_remove_request_from_lib_normal_and_prune():
    io_mgr = IOManager(MockModule(), IOTemplate())
    tmpl = OutputNotifyTemplate(
        'r1', 'outflow', 'Target', target_attr='inflow', target_handler='h')
    io_mgr._request_lib['output_notify'] = {'outflow': {('Target', 'r1'): tmpl}}

    removed = io_mgr.remove_request_from_lib('output_notify', 'outflow', 'Target', 'r1')
    assert removed is tmpl
    assert 'outflow' not in io_mgr._request_lib['output_notify']


def test_remove_request_from_lib_noop(caplog):
    io_mgr = IOManager(MockModule(), IOTemplate())
    with caplog.at_level(logging.WARNING):
        result = io_mgr.remove_request_from_lib('output_notify', 'x', 'Y', 'no_r')
    assert result is None
    assert 'nothing removed' in caplog.text


# ---------------------------------------------------------------------------
# Supplement: record_request_feedback
# ---------------------------------------------------------------------------
def test_record_request_feedback_writes_to_records(mock_io_template):
    """Sender-side feedback must be stored under (arc_name, valid_until)."""
    mod = MockModule("Sender")
    io_mgr = IOManager(mod, mock_io_template)

    req = Request('output_notify', 'outflow', ('inflow', 'h'), None, info=1)
    req.feedback = "ok"
    io_mgr.record_request_feedback('arc1', 'outflow', req)

    out_records = io_mgr.records.output_records['outflow']

    assert ('arc1', req.valid_until) in out_records
    assert out_records[('arc1', req.valid_until)] == "ok"