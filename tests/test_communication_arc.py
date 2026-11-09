# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.arc import Arc
from mfwsi.communication.io.request import Request

class MockIONode:
    def __init__(self, name, module_type):
        self.name = name
        self._type = module_type
        self.io_manager = MockIOManager()

class MockIOManager:
    def __init__(self):
        self.outputs = {'outflow': 0.0}
        self.recorded_requests = []

    def handle_request(self, arc_name, from_module_type, request):
        request.feedback = "processed"
        return request

    def record_request_feedback(self, arc_name, self_attr, request):
        self.recorded_requests.append(request)

def test_arc_initialization():
    node_a = MockIONode("A", "ModuleType")
    node_b = MockIONode("B", "ModuleType")
    
    arc = Arc(node_a, node_b, ratios={'outflow': 0.5})
    assert arc.name == "A-to-B"
    
def test_arc_self_connection_error():
    node_a = MockIONode("A", "ModuleType")
    with pytest.raises(ValueError, match="cannot connect a node to itself"):
        Arc(node_a, node_a)

def test_arc_invalid_ratios():
    node_a = MockIONode("A", "TypeA")
    node_b = MockIONode("B", "TypeB")
    
    with pytest.raises(TypeError, match="must be numeric"):
        Arc(node_a, node_b, ratios={'outflow': "0.5"})
        
    with pytest.raises(ValueError, match="is not a valid output"):
        Arc(node_a, node_b, ratios={'bad_attr': 0.5})

def test_arc_deliver_request():
    node_a = MockIONode("A", "TypeA")
    node_b = MockIONode("B", "TypeB")
    arc = Arc(node_a, node_b, exclude_requests_self_attr=['excluded_attr'])
    
    # 1. Excluded attribute skip
    req_excluded = Request('output_notify', 'excluded_attr', ('target', 'h'), None, info=10)
    arc.deliver_request(req_excluded)
    assert len(node_a.io_manager.recorded_requests) == 0
    
    # 2. Normal delivery
    req_normal = Request('output_notify', 'normal_attr', ('target', 'h'), None, info=10)
    arc.deliver_request(req_normal)

    assert len(node_b.io_manager.recorded_requests) == 0
    assert len(node_a.io_manager.recorded_requests) == 1

    assert node_a.io_manager.recorded_requests[0].feedback == "processed"