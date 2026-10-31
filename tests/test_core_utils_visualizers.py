# -*- coding: utf-8 -*-
"""
Unit tests for utils.visualise module.
Validates pure data logic and ensures visualisation runs without errors.
"""
import pytest
import matplotlib
# Force 'Agg' backend to avoid GUI issues during tests (especially in CI/CD)
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from core.utils.visualizers import TopologyVisualiser, RunningOrderVisualiser


# =========================================================================
# Mock Classes & Fixtures
# =========================================================================

class MockNode:
    def __init__(self, name, x, y):
        self.name = name
        self.x = x
        self.y = y

class MockArc:
    def __init__(self, from_node, to_node):
        self.from_node = from_node
        self.to_node = to_node

@pytest.fixture
def mock_plt_show(monkeypatch):
    """Mock plt.show() to prevent blocking during tests."""
    monkeypatch.setattr(plt, 'show', lambda: None)


# =========================================================================
# Tests for TopologyVisualiser (Pure Logic)
# =========================================================================

def test_get_node_name():
    """Test the static helper method _get_node_name."""
    node = MockNode("test", 0, 0)
    assert TopologyVisualiser._get_node_name(node) == "test"
    assert TopologyVisualiser._get_node_name("string_node") == "string_node"
    assert TopologyVisualiser._get_node_name(None) is None
    assert TopologyVisualiser._get_node_name(123) == "123"


def test_analyze_arc_connections():
    """Test that arcs are grouped correctly by node pairs."""
    nodes = {
        "A": MockNode("A", 0, 0),
        "B": MockNode("B", 1, 1)
    }
    arcs = {
        "arc1": MockArc(nodes["A"], nodes["B"]),
        "arc2": MockArc(nodes["A"], nodes["B"]),
        "arc3": MockArc(nodes["B"], nodes["A"])
    }
    
    vis = TopologyVisualiser(nodes, arcs)
    vis._analyze_arc_connections()
    
    # A -> B should have 2 arcs
    assert len(vis._arc_pairs[("A", "B")]) == 2
    # B -> A should have 1 arc
    assert len(vis._arc_pairs[("B", "A")]) == 1


# =========================================================================
# Tests for TopologyVisualiser (Smoke Tests)
# =========================================================================

def test_draw_topology_graph_normal(mock_plt_show):
    """Smoke test: Ensure the graph draws without errors with valid data."""
    nodes = {
        "A": MockNode("A", 0, 0),
        "B": MockNode("B", 5, 5)
    }
    arcs = {"arc1": MockArc(nodes["A"], nodes["B"])}
    
    vis = TopologyVisualiser(nodes, arcs)
    # If this runs without raising an exception, the test passes
    vis.draw_topology_graph()


def test_draw_topology_graph_empty(mock_plt_show):
    """Smoke test: Ensure it handles empty data gracefully."""
    vis = TopologyVisualiser({}, {})
    vis.draw_topology_graph()


def test_draw_topology_graph_missing_coords(mock_plt_show, capsys):
    """Smoke test: Ensure it defaults to (0,0) and prints a warning if coords are missing."""
    class BadNode:
        pass
    
    nodes = {"bad": BadNode()}
    vis = TopologyVisualiser(nodes, {})
    vis.draw_topology_graph()
    
    # Verify the warning was printed
    captured = capsys.readouterr()
    assert "Warning: Node 'bad' lacks x or y coordinates" in captured.out


# =========================================================================
# Tests for RunningOrderVisualiser (Smoke Tests)
# =========================================================================

def test_draw_gantt_chart_normal(mock_plt_show):
    """Smoke test: Ensure the Gantt chart draws without errors."""
    order = ["A", "B", "A", "C", "A", "B"]
    timesteps = {"A": 10, "B": 5, "C": 20}
    
    # If this runs without raising an exception, the test passes
    RunningOrderVisualiser.draw_gantt_chart(order, timesteps)


def test_draw_gantt_chart_empty(mock_plt_show):
    """Smoke test: Ensure empty order returns early gracefully."""
    RunningOrderVisualiser.draw_gantt_chart([], {})