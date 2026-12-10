# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.io.dynamic_function import DynamicFunction

# =========================================================================
# Tests for Basic Execution & Context Injection
# =========================================================================

def test_dynamic_function_default_result():
    """Test that if 'result' is not modified, it defaults to bound_attr."""
    func = DynamicFunction("pass")
    result, req = func(bound_attr=100.0, request=None, aux_attrs=None, attr_records=None)
    assert result == 100.0
    assert req is None

def test_dynamic_function_custom_result():
    """Test that modifying 'result' returns the new value."""
    code = "result = bound_attr * 2"
    func = DynamicFunction(code)
    result, req = func(bound_attr=50.0, request=None, aux_attrs=None, attr_records=None)
    assert result == 100.0

def test_dynamic_function_context_injection():
    """Test that aux_attrs and attr_records are properly injected."""
    code = """
if attr_records and aux_attrs:
    result = aux_attrs['factor'] * attr_records.latest
"""
    func = DynamicFunction(code)
    
    # Mocking a RecordHistory-like object
    class MockRecords:
        latest = 10.0
        
    result, req = func(bound_attr=None, request=None, aux_attrs={'factor': 5}, attr_records=MockRecords())
    assert result == 50.0

def test_dynamic_function_modify_request():
    """Test that modifying the request object in the code block is returned correctly."""
    code = """
if request is not None:
    request['status'] = 'processed'
    result = bound_attr + 1
"""
    func = DynamicFunction(code)
    req = {'status': 'pending'}
    result, updated_req = func(bound_attr=10.0, request=req)
    
    assert result == 11.0
    assert updated_req['status'] == 'processed'

# =========================================================================
# Tests for Dependency Injection
# =========================================================================

def test_dynamic_function_dependency_injection():
    """Test that external dependencies are available in the code context."""
    code = "result = math.sqrt(bound_attr)"
    # Use built-in math module to avoid relying on third-party packages like numpy in test env
    func = DynamicFunction(code, dependencies=[('math', 'math')])
    result, req = func(bound_attr=16.0, request=None, aux_attrs=None, attr_records=None)
    assert result == 4.0

# =========================================================================
# Tests for Error Handling & Edge Cases
# =========================================================================

def test_dynamic_function_syntax_error():
    """Test that syntax errors in the code block raise SyntaxError during initialization."""
    code = "result = bound_attr *"
    with pytest.raises(SyntaxError):
        DynamicFunction(code)

def test_dynamic_function_runtime_error():
    """Test that runtime errors inside the user code raise a clear RuntimeError."""
    code = "result = bound_attr / 0"
    func = DynamicFunction(code)
    with pytest.raises(RuntimeError, match="Error in dynamic function execution"):
        func(bound_attr=10.0, request=None, aux_attrs=None, attr_records=None)

def test_dynamic_function_name_error():
    """Test that accessing undefined variables raises a RuntimeError wrapping NameError."""
    code = "result = undefined_var * 2"
    func = DynamicFunction(code)
    with pytest.raises(RuntimeError, match="Error in dynamic function execution"):
        func(bound_attr=10.0)

def test_dynamic_function_bound_attr_none():
    """Test default result when bound_attr is None and not modified."""
    func = DynamicFunction("pass")
    result, req = func(bound_attr=None, request=None)
    assert result is None
    assert req is None