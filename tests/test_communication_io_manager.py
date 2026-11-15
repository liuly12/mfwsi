# -*- coding: utf-8 -*-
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
        self._attr_types['inputs'] = ['inflow']
        self._attr_types['outputs'] = ['outflow']
        self.inflow = 0.0
        self.outflow = 0.0
        self.t = datetime(2024, 1, 1)
        self.delta_t = 3600

@pytest.fixture
def mock_io_template():
    io_tmpl = IOTemplate()
    req = OutputNotifyTemplate('req_out', 'outflow', 'TargetModule', target_attr='inflow', target_handler='default_h')
    io_tmpl.add_request_templates([req])
    
    # Use DynamicFunction instead of lambda
    default_h = DynamicFunction("result = request.info")
    h = HandlerTemplate('default_h', 'inflow', default_h, 'SourceModule', 'float')
    io_tmpl.add_handler_templates([h])
    return io_tmpl

def test_io_manager_missing_handler_fail_fast(mock_io_template):
    mod = MockModule("Receiver")
    io_mgr = IOManager(mod, mock_io_template)
    
    req = Request('output_notify', 'sender_attr', ('inflow', 'missing_handler'), None, info=10)
    with pytest.raises(ValueError, match="No valid handler found"):
        io_mgr.handle_request('arc1', 'UnknownSource', req)

def test_io_manager_wildcard_matching():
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
    mod = MockModule()
    io_mgr = IOManager(mod, mock_io_template)
    
    mod.outflow = 100.0
    io_mgr.finalize_step()
    assert io_mgr.outputs['outflow'] == 100.0