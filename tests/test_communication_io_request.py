# -*- coding: utf-8 -*-
import pytest
import numpy as np
from datetime import datetime
from mfwsi.communication.io.request import (
    Request, BaseRequestTemplate, InputEnquireTemplate, OutputNotifyTemplate
)
from mfwsi.communication.io.records import RecordHistory
from mfwsi.communication.io.dynamic_function import DynamicFunction


def test_request_dataclass():
    """Test the basic Request payload dataclass."""
    req = Request(
        _type='input_enquire', self_attr='inflow',
        target_attr_handler=('outflow',),
        valid_until=None, info={'outflow': None}
    )
    assert req._type == 'input_enquire'
    assert req.self_attr == 'inflow'
    assert req.feedback is None


def test_input_enquire_template_validation():
    """Test strict validation for InputEnquireTemplate."""
    tmpl = InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=('out1', 'out2'))
    assert tmpl.request_type == 'input_enquire'
    assert tmpl.enquire_attrs == ('out1', 'out2')

    # Non-tuple must fail
    with pytest.raises(ValueError, match="enquire_attrs must be a tuple of strings"):
        InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=['not_a_tuple'])

    # Tuple containing a non-string must also fail
    with pytest.raises(ValueError, match="enquire_attrs must be a tuple of strings"):
        InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=('good', 123))


def test_invalid_distribute_mode():
    """Base template must reject an unknown distribute_mode."""
    with pytest.raises(ValueError, match="Invalid distribute_mode"):
        OutputNotifyTemplate('r', 'out1', 'M', target_attr='in2', target_handler='h',
                             distribute_mode='broadcast')


def test_non_dynamic_function_callable_rejected():
    """preprocessor/postprocessor must be DynamicFunction, not a raw callable."""
    with pytest.raises(TypeError, match="must be a DynamicFunction"):
        OutputNotifyTemplate('r', 'out1', 'M', target_attr='in2', target_handler='h',
                             preprocessor=lambda *a: (None, None))


def test_base_template_defaults_raise_not_implemented():
    """The abstract default processors must raise NotImplementedError."""
    tmpl = BaseRequestTemplate('r', 'attr', 'M')
    req = Request('input_enquire', 'attr', None, datetime.now(), info=None)
    with pytest.raises(NotImplementedError):
        tmpl.preprocessor(None, req, {}, None)
    with pytest.raises(NotImplementedError):
        tmpl.postprocessor(None, req, {}, None)


def test_input_enquire_preprocessor():
    """Default preprocessor populates request.info correctly."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a', 'b'))
    req = Request('input_enquire', 'in1', None, datetime.now(), info=None)

    res, updated_req = tmpl.preprocessor(tmpl.enquire_attrs, req, {}, None)
    assert res is None
    assert updated_req.info == {'a': None, 'b': None}


def test_input_enquire_postprocessor_single_attr():
    """Single enquire_attr extracts the value inside the latest dict."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a',))
    records = RecordHistory({('arc1', 't1'): {'a': 10}, ('arc2', 't2'): {'a': 20}})
    req = Request('input_enquire', 'in1', None, datetime.now(), info=None)

    res, _ = tmpl.postprocessor(None, req, {}, records)
    assert res == 20


def test_input_enquire_postprocessor_multi_attr():
    """Multi enquire_attr returns the whole latest dict."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a', 'b'))
    records = RecordHistory({('arc1', 't1'): {'a': 10, 'b': 100}})
    req = Request('input_enquire', 'in1', None, datetime.now(), info=None)

    res, _ = tmpl.postprocessor(None, req, {}, records)
    assert res == {'a': 10, 'b': 100}


def test_input_enquire_postprocessor_empty_records():
    """Empty / None records short-circuit to None."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a',))
    req = Request('input_enquire', 'in1', None, datetime.now(), info=None)

    res_none, _ = tmpl.postprocessor(None, req, {}, None)
    assert res_none is None

    res_empty, _ = tmpl.postprocessor(None, req, {}, RecordHistory())
    assert res_empty is None


def test_output_notify_template_validation():
    """Test strict validation for OutputNotifyTemplate."""
    tmpl = OutputNotifyTemplate('req2', 'out1', 'ModuleB',
                                target_attr='in2', target_handler='handler1')
    assert tmpl.request_type == 'output_notify'
    assert tmpl.target_attr == 'in2'
    assert tmpl.target_handler == 'handler1'
    # default distribute_mode is sequential
    assert tmpl.distribute_mode == 'sequential'


def test_output_notify_preprocessor_no_ratio_passthrough():
    """When _arc_ratio is absent, payload passes through unchanged."""
    tmpl = OutputNotifyTemplate('r2', 'out1', 'B', target_attr='in2', target_handler='h1')
    req = Request('output_notify', 'out1', ('in2', 'h1'), datetime.now(), info=None)

    res, updated_req = tmpl.preprocessor(100, req, {}, None)
    assert res is None
    assert updated_req.info == 100


def test_output_notify_preprocessor_scaling():
    """A numeric arc_ratio scales int/float payloads."""
    tmpl = OutputNotifyTemplate('r2', 'out1', 'B', target_attr='in2', target_handler='h1')
    req = Request('output_notify', 'out1', ('in2', 'h1'), datetime.now(), info=None)

    res, updated_req = tmpl.preprocessor(100, req, {'_arc_ratio': 0.5}, None)
    assert res is None
    assert updated_req.info == 50.0


def test_output_notify_preprocessor_ndarray_scaling():
    """ndarray payloads are scaled elementwise."""
    tmpl = OutputNotifyTemplate('r2', 'out1', 'B', target_attr='in2', target_handler='h1')
    req = Request('output_notify', 'out1', ('in2', 'h1'), datetime.now(), info=None)

    payload = np.array([10.0, 20.0, 30.0])
    _, updated_req = tmpl.preprocessor(payload, req, {'_arc_ratio': 0.5}, None)
    assert np.allclose(updated_req.info, np.array([5.0, 10.0, 15.0]))


def test_output_notify_preprocessor_non_scalable_fail_fast():
    """A non-scalable payload WITH a numeric ratio must fail fast."""
    tmpl = OutputNotifyTemplate('r2', 'out1', 'B', target_attr='in2', target_handler='h1')
    req = Request('output_notify', 'out1', ('in2', 'h1'), datetime.now(), info=None)

    with pytest.raises(TypeError, match="cannot scale payload"):
        tmpl.preprocessor({'dict_payload': 1}, req, {'_arc_ratio': 0.5}, None)


def test_output_notify_postprocessor():
    """Sequential takes latest; parallel sums valid values."""
    records = RecordHistory({('arc1', 't1'): 10, ('arc2', 't2'): 20})
    req = Request('output_notify', 'out1', None, datetime.now(), info=None)

    tmpl_seq = OutputNotifyTemplate('r2', 'out1', 'M', 'in2', 'h1', distribute_mode='sequential')
    res_seq, _ = tmpl_seq.postprocessor(None, req, {}, records)
    assert res_seq == 20

    tmpl_par = OutputNotifyTemplate('r3', 'out1', 'M', 'in2', 'h1', distribute_mode='parallel')
    res_par, _ = tmpl_par.postprocessor(None, req, {}, records)
    assert res_par == 30


def test_output_notify_postprocessor_none_records():
    """None records short-circuit to None in both modes."""
    req = Request('output_notify', 'out1', None, datetime.now(), info=None)
    for mode in ('sequential', 'parallel'):
        tmpl = OutputNotifyTemplate('r', 'out1', 'M', 'in2', 'h1', distribute_mode=mode)
        res, _ = tmpl.postprocessor(None, req, {}, None)
        assert res is None


def test_output_notify_postprocessor_parallel_filters_none():
    """Parallel mode must ignore None entries before summing."""
    records = RecordHistory({('a', 't1'): 10, ('b', 't2'): None, ('c', 't3'): 5})
    req = Request('output_notify', 'out1', None, datetime.now(), info=None)
    tmpl = OutputNotifyTemplate('r', 'out1', 'M', 'in2', 'h1', distribute_mode='parallel')

    res, _ = tmpl.postprocessor(None, req, {}, records)
    assert res == 15