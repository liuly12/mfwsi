# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.io.dynamic_function import DynamicFunction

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

def test_dynamic_function_dependency_injection():
    """Test that external dependencies are available in the code context."""
    code = "result = np.sqrt(bound_attr)"
    # Assume numpy is installed in the test env
    func = DynamicFunction(code, dependencies=[('np', 'numpy')])
    result, req = func(bound_attr=16.0, request=None, aux_attrs=None, attr_records=None)
    assert result == 4.0

def test_dynamic_function_error_catching():
    """Test that runtime errors inside the user code raise a clear RuntimeError."""
    code = "result = bound_attr / 0"
    func = DynamicFunction(code)
    with pytest.raises(RuntimeError, match="Error in dynamic function execution"):
        func(bound_attr=10.0, request=None, aux_attrs=None, attr_records=None)