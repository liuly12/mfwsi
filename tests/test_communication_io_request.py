# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.io.request import (
    Request, InputEnquireTemplate, OutputNotifyTemplate
)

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
    # Valid
    tmpl = InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=('out1', 'out2'))
    assert tmpl.request_type == 'input_enquire'
    assert tmpl.enquire_attrs == ('out1', 'out2')
    
    # Invalid enquire_attrs
    with pytest.raises(ValueError, match="enquire_attrs must be a tuple of strings"):
        InputEnquireTemplate('req1', 'in1', 'ModuleA', enquire_attrs=['not_a_tuple'])

def test_input_enquire_preprocessor():
    """Test default preprocessor for enquire."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a', 'b'))
    processed = tmpl.preprocessor(tmpl.enquire_attrs)
    assert processed == {'a': None, 'b': None}

def test_input_enquire_postprocessor():
    """Test default postprocessor for enquire."""
    tmpl = InputEnquireTemplate('r1', 'in1', 'ModuleA', enquire_attrs=('a',))
    records = {('arc1', 't1'): {'a': 10}, ('arc2', 't2'): {'a': 20}}
    assert tmpl.postprocessor(records) == 10

def test_output_notify_template_validation():
    """Test strict validation for OutputNotifyTemplate."""
    tmpl = OutputNotifyTemplate('req2', 'out1', 'ModuleB', target_attr='in2', target_handler='handler1')
    assert tmpl.request_type == 'output_notify'
    assert tmpl.target_attr == 'in2'
    assert tmpl.target_handler == 'handler1'

def test_output_notify_preprocessor():
    """Test default preprocessor for notify (scaling by arc ratio)."""
    tmpl = OutputNotifyTemplate('r2', 'out1', 'ModuleB', target_attr='in2', target_handler='h1')
    assert tmpl.preprocessor(100, {}, 0.5) == 50.0

def test_output_notify_postprocessor():
    """Test default postprocessor for notify."""
    records = {('arc1', 't1'): 10, ('arc2', 't2'): 20}
    
    # Sequential (take latest)
    tmpl_seq = OutputNotifyTemplate('r2', 'out1', 'M', 'in2', 'h1', distribute_mode='sequential')
    assert tmpl_seq.postprocessor(records) == 20
    
    # Parallel (sum)
    tmpl_par = OutputNotifyTemplate('r3', 'out1', 'M', 'in2', 'h1', distribute_mode='parallel')
    assert tmpl_par.postprocessor(records) == 30