# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.io.handler import HandlerTemplate
from mfwsi.communication.io.request import Request

# Dummy function for testing
def dummy_handler(current_val, request, aux_attrs=None):
    request.feedback = "processed"
    return request.info, request

def test_handler_requires_callable():
    """Test Fail-fast: must provide a callable function."""
    with pytest.raises(ValueError, match="must provide a callable function"):
        HandlerTemplate('h1', 'attr', None, from_module_type='ModuleA', accepted_info_type='int')

def test_handler_requires_types():
    """Test that from_module_type and accepted_info_type are mandatory."""
    with pytest.raises(ValueError, match="requires both 'from_module_type' and 'accepted_info_type'"):
        HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='ModuleA')

def test_handler_wildcard_module():
    """Test that wildcard module type is allowed for general enquires."""
    h = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='*', accepted_info_type='int')
    # Should preserve the specific name, not force to '*'
    assert h.handler_name == 'h1'
    assert h.from_module_type == '*'

def test_handler_check_type():
    """Test the runtime type checker."""
    h_int = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='M', accepted_info_type='int')
    
    # Valid type
    h_int.check_type(42) 
    
    # Invalid type
    with pytest.raises(TypeError, match="expects int, got float"):
        h_int.check_type(3.14)
        
    # Bypass check
    h_none = HandlerTemplate('h2', 'attr', dummy_handler, from_module_type='M', accepted_info_type='NoneType')
    h_none.check_type(None) 

def test_custom_handler_execution():
    """Test that a custom handler is executed correctly."""
    h = HandlerTemplate('h', 'attr', dummy_handler, from_module_type='M', accepted_info_type='NoneType')
    
    req = Request('output_notify', 'source_attr', ('target_attr', 'h'), None, info=100)
    new_val, updated_req = h.handler(None, req, {})
    
    assert new_val == 100
    assert updated_req.feedback == "processed"