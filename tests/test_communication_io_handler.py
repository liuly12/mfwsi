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
    """Fail-fast: must provide a DynamicFunction, not a raw callable."""
    with pytest.raises(ValueError, match="must be a DynamicFunction"):
        HandlerTemplate('h1', 'attr', lambda x, y, z, w: (x, y),
                        from_module_type='M', accepted_info_type='int')


def test_handler_requires_types():
    """Missing accepted_info_type must raise during validate()."""
    with pytest.raises(ValueError, match="requires both 'from_module_type' and 'accepted_info_type'"):
        HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='ModuleA')


def test_handler_validate_runs_before_isinstance_check():
    """validate() runs first: even with a non-DynamicFunction handler,
    the missing-type error must win over the DynamicFunction error."""
    with pytest.raises(ValueError, match="requires both"):
        # raw callable AND missing accepted_info_type -> validate() error first
        HandlerTemplate('h1', 'attr', lambda x, y, z, w: (x, y),
                        from_module_type='ModuleA')


def test_handler_wildcard_module():
    h = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='*', accepted_info_type='int')
    assert h.handler_name == 'h1'
    assert h.from_module_type == '*'
    # auxiliary_attrs should default to an empty list
    assert h.auxiliary_attrs == []


def test_handler_check_type_string_builtin():
    """String type name resolved via builtins."""
    h_int = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='M', accepted_info_type='int')
    h_int.check_type(42)

    with pytest.raises(TypeError, match="expects int, but got float"):
        h_int.check_type(3.14)


def test_handler_check_type_type_object():
    """Passing an actual type object should be accepted directly."""
    h = HandlerTemplate('h1', 'attr', dummy_handler, from_module_type='M', accepted_info_type=str)
    h.check_type("hello")
    with pytest.raises(TypeError, match="expects str, but got int"):
        h.check_type(123)


def test_handler_check_type_none_variants():
    """NoneType string and type(None) should all short-circuit."""
    for accepted in ('NoneType', type(None)):
        h = HandlerTemplate('h2', 'attr', dummy_handler, from_module_type='M',
                            accepted_info_type=accepted)
        # Any payload is allowed when NoneType is expected
        h.check_type(None)
        h.check_type(123)


def test_handler_check_type_from_handler_dependency():
    """Type resolved from the handler's loaded dependencies."""
    try:
        import numpy as np
    except ImportError:
        pytest.skip("numpy not available in this environment")

    dep_handler = DynamicFunction("pass", dependencies=[('np', 'numpy')])
    dep_handler._loaded_deps = {'ndarray': np.ndarray}

    h = HandlerTemplate('h3', 'attr', dep_handler, from_module_type='M',
                        accepted_info_type='ndarray')

    h.check_type(np.array([1, 2, 3]))
    with pytest.raises(TypeError):
        h.check_type("not an array")


def test_handler_check_type_unknown_type_name():
    """Unknown string type not in builtins or deps raises ValueError."""
    h = HandlerTemplate('h4', 'attr', dummy_handler, from_module_type='M',
                        accepted_info_type='TotallyUnknownType')
    with pytest.raises(ValueError, match="not found in builtins or executor dependencies"):
        h.check_type(123)


def test_custom_handler_execution():
    h = HandlerTemplate('h', 'attr', dummy_handler, from_module_type='M', accepted_info_type='NoneType')
    req = Request('output_notify', 'source_attr', ('target_attr', 'h'), None, info=100)

    # Unified 4 args -> returns (result, request)
    new_val, updated_req = h.handler(None, req, {}, None)

    assert new_val == 100
    assert updated_req.feedback == "processed"