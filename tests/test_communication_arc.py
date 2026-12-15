# -*- coding: utf-8 -*-
import pytest
from mfwsi.communication.arc import Arc
from mfwsi.communication.io.request import Request


class MockIONode:
    """Mock node that mimics the interface expected by Arc."""

    def __init__(self, name, module_type):
        self.name = name
        self._type = module_type
        self.io_manager = MockIOManager()


class MockIOManager:
    """Mock IO manager that tracks both handle_request and record_request_feedback calls."""

    def __init__(self):
        self.outputs = {'outflow': 0.0}
        self.recorded_requests = []
        self.handled_requests = []

    def handle_request(self, arc_name, from_module_type, request):
        """Simulate request handling and record the call for verification."""
        request.feedback = "processed"
        self.handled_requests.append((arc_name, from_module_type, request))
        return request

    def record_request_feedback(self, arc_name, self_attr, request):
        """Record feedback requests for later assertion."""
        self.recorded_requests.append(request)


def test_arc_initialization():
    """Verify Arc is created with correct name and valid ratios."""
    node_a = MockIONode("A", "ModuleType")
    node_b = MockIONode("B", "ModuleType")

    arc = Arc(node_a, node_b, ratios={'outflow': 0.5})
    assert arc.name == "A-to-B"


def test_arc_self_connection_error():
    """Verify that connecting a node to itself raises ValueError."""
    node_a = MockIONode("A", "ModuleType")
    with pytest.raises(ValueError, match="cannot connect a node to itself"):
        Arc(node_a, node_a)


def test_arc_invalid_ratios():
    """Verify that non-numeric ratios and invalid output attributes raise errors."""
    node_a = MockIONode("A", "TypeA")
    node_b = MockIONode("B", "TypeB")

    with pytest.raises(TypeError, match="must be numeric"):
        Arc(node_a, node_b, ratios={'outflow': "0.5"})

    with pytest.raises(ValueError, match="is not a valid output"):
        Arc(node_a, node_b, ratios={'bad_attr': 0.5})


def test_arc_deliver_request_excluded():
    """Verify that requests with excluded self_attr are silently skipped."""
    node_a = MockIONode("A", "TypeA")
    node_b = MockIONode("B", "TypeB")
    arc = Arc(node_a, node_b, exclude_requests_self_attr=['excluded_attr'])

    req_excluded = Request('output_notify', 'excluded_attr', ('target', 'h'), None, info=10)
    arc.deliver_request(req_excluded)

    # Neither handle_request nor record_request_feedback should be called
    assert len(node_b.io_manager.handled_requests) == 0
    assert len(node_a.io_manager.recorded_requests) == 0


def test_arc_deliver_request_normal():
    """Verify normal request delivery invokes handle_request on to_node and records feedback on from_node."""
    node_a = MockIONode("A", "TypeA")
    node_b = MockIONode("B", "TypeB")
    arc = Arc(node_a, node_b, exclude_requests_self_attr=['excluded_attr'])

    req_normal = Request('output_notify', 'normal_attr', ('target', 'h'), None, info=10)
    arc.deliver_request(req_normal)

    # Verify to_node.handle_request was called exactly once with correct arguments
    assert len(node_b.io_manager.handled_requests) == 1
    handled_arc_name, handled_from_type, handled_request = node_b.io_manager.handled_requests[0]
    assert handled_arc_name == "A-to-B"
    assert handled_from_type == "TypeA"
    assert handled_request.self_attr == 'normal_attr'
    assert handled_request.feedback == "processed"

    # Verify from_node.record_request_feedback was called exactly once
    assert len(node_a.io_manager.recorded_requests) == 1
    assert node_a.io_manager.recorded_requests[0].feedback == "processed"