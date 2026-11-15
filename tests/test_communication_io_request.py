# -*- coding: utf-8 -*-
import pytest
from datetime import datetime
from mfwsi.communication.io.request import (
    Request, InputEnquireTemplate, OutputNotifyTemplate
)
from mfwsi.communication.io.records import RecordHistory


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
    # Valid configuration
    tmpl = InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=('out1', 'out2'))
    assert tmpl.request_type == 'input_enquire'
    assert tmpl.enquire_attrs == ('out1', 'out2')
    
    # Invalid enquire_attrs type
    with pytest.raises(ValueError, match="enquire_attrs must be a tuple of strings"):
        InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=['not_a_tuple'])


def test_input_enquire_preprocessor():
    """Test default preprocessor populates request.info correctly."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a', 'b'))
    
    # Must pass a real Request instance (skeleton)
    req = Request('input_enquire', 'in1', None, datetime.now(), info=None)
    
    # Unified 4 args -> returns (result, request)
    res, updated_req = tmpl.preprocessor(tmpl.enquire_attrs, req, {}, None)
    
    assert res is None
    # Verify that the preprocessor successfully populated 'info'
    assert updated_req.info == {'a': None, 'b': None}


def test_input_enquire_postprocessor():
    """Test default postprocessor extracts the latest record."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a',))
    records = RecordHistory({('arc1', 't1'): {'a': 10}, ('arc2', 't2'): {'a': 20}})
    
    req = Request('input_enquire', 'in1', None, datetime.now(), info=None)
    
    # Unified 4 args -> returns (result, request)
    res, updated_req = tmpl.postprocessor(None, req, {}, records)
    
    # The new architecture uses the '.latest' property, so it should return the most recent value (20)
    assert res == 20


def test_output_notify_template_validation():
    """Test strict validation for OutputNotifyTemplate."""
    tmpl = OutputNotifyTemplate('req2', 'out1', 'ModuleB', target_attr='in2', target_handler='handler1')
    assert tmpl.request_type == 'output_notify'
    assert tmpl.target_attr == 'in2'
    assert tmpl.target_handler == 'handler1'


def test_output_notify_preprocessor():
    """Test default preprocessor applies arc_ratio scaling."""
    tmpl = OutputNotifyTemplate('r2', 'out1', 'ModuleB', target_attr='in2', target_handler='h1')
    req = Request('output_notify', 'out1', ('in2', 'h1'), datetime.now(), info=None)
    
    # _arc_ratio is expected inside aux_attrs
    res, updated_req = tmpl.preprocessor(100, req, {'_arc_ratio': 0.5}, None)
    
    assert res is None
    # Verify that the scaling was successfully applied to 'info'
    assert updated_req.info == 50.0


def test_output_notify_postprocessor():
    """Test default postprocessor for both sequential and parallel modes."""
    records = RecordHistory({('arc1', 't1'): 10, ('arc2', 't2'): 20})
    req = Request('output_notify', 'out1', None, datetime.now(), info=None)
    
    # Sequential mode (take latest)
    tmpl_seq = OutputNotifyTemplate('r2', 'out1', 'M', 'in2', 'h1', distribute_mode='sequential')
    res_seq, _ = tmpl_seq.postprocessor(None, req, {}, records)
    assert res_seq == 20
    
    # Parallel mode (sum)
    tmpl_par = OutputNotifyTemplate('r3', 'out1', 'M', 'in2', 'h1', distribute_mode='parallel')
    res_par, _ = tmpl_par.postprocessor(None, req, {}, records)
    assert res_par == 30