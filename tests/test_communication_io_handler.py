# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.io.handler import HandlerTemplate
from mfwsi.communication.io.request import Request
from mfwsi.communication.io.dynamic_function import DynamicFunction

# Define a dummy DynamicFunction for testing
dummy_code = """
request.feedback = "processed"
result = request.info
"""
dummy_handler = DynamicFunction(dummy_code)

def test_handler_requires_dynamic_function():
    """Test Fail-fast: must provide a DynamicFunction, not a raw callable."""
    with pytest.raises(ValueError, match="must be a DynamicFunction"):
        # Passing a lambda should now fail
        HandlerTemplate('h1', 'attr', lambda x, y, z, w: (x, y), from_module_type='M', accepted_info_type='int')

def test_handler_requires_types():
    with pytest.raises(ValueError, match="requires both 'from_module_type' and 'accepted_info_type'"):
        HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='ModuleA')

def test_handler_wildcard_module():
    h = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='*', accepted_info_type='int')
    assert h.handler_name == 'h1'
    assert h.from_module_type == '*'

def test_handler_check_type():
    h_int = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='M', accepted_info_type='int')
    h_int.check_type(42) 
    
    with pytest.raises(TypeError, match="expects int, but got float"):
        h_int.check_type(3.14)
        
    h_none = HandlerTemplate('h2', 'attr', dummy_handler, from_module_type='M', accepted_info_type='NoneType')
    h_none.check_type(None) 

def test_custom_handler_execution():
    h = HandlerTemplate('h', 'attr', dummy_handler, from_module_type='M', accepted_info_type='NoneType')
    req = Request('output_notify', 'source_attr', ('target_attr', 'h'), None, info=100)
    
    # Unified 4 args -> returns (result, request)
    new_val, updated_req = h.handler(None, req, {}, None)
    
    assert new_val == 100
    assert updated_req.feedback == "processed"