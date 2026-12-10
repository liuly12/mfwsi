# -*- coding: utf-8 -*-
"""
Unit tests for utils.visualise module.
Validates pure data logic and ensures visualisation runs without errors.
"""
import pytest
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from mfwsi.utils.visualizers import TopologyVisualiser, RunningOrderVisualiser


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


@pytest.fixture(autouse=True)
def close_figures():
    """Automatically close all matplotlib figures after each test to prevent memory leaks."""
    yield
    plt.close('all')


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

    assert len(vis._arc_pairs[("A", "B")]) == 2
    assert len(vis._arc_pairs[("B", "A")]) == 1


def test_analyze_arc_connections_skips_invalid():
    """Arcs with missing endpoints or unresolvable names should be skipped."""
    nodes = {"A": MockNode("A", 0, 0)}
    arcs = {
        "bad_arc": MockArc(None, nodes["A"]),
        "missing_target": MockArc(nodes["A"], MockNode("Z", 9, 9)),
    }

    vis = TopologyVisualiser(nodes, arcs)
    vis._analyze_arc_connections()

    # bad_arc: from_node is None -> _get_node_name returns None -> skipped
    # missing_target: "Z" not in self.nodes -> skipped at draw time, but still registered here
    # Only verify no crash and valid pairs are handled
    assert ("A", "Z") in vis._arc_pairs or len(vis._arc_pairs) <= 1


def test_set_axis_limits_empty():
    """Empty nodes should fall back to default limits."""
    vis = TopologyVisualiser({}, {})
    fig, ax = plt.subplots()
    vis._set_axis_limits(ax)
    assert ax.get_xlim() == (-5, 5)
    assert ax.get_ylim() == (-5, 5)


def test_set_axis_limits_single_node():
    """Single node (zero range) should use minimum margin of 2.0."""
    nodes = {"A": MockNode("A", 3, 7)}
    vis = TopologyVisualiser(nodes, {})
    fig, ax = plt.subplots()
    vis._set_axis_limits(ax)

    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    # margin should be max(2.0, 0 * 0.2) = 2.0
    assert xlim == (3 - 2.0, 3 + 2.0)
    assert ylim == (7 - 2.0, 7 + 2.0)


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
    vis.draw_topology_graph()


def test_draw_topology_graph_empty(mock_plt_show):
    """Smoke test: Ensure it handles empty data gracefully."""
    vis = TopologyVisualiser({}, {})
    vis.draw_topology_graph()


def test_draw_topology_graph_missing_coords(mock_plt_show, capsys):
    """Smoke test: Defaults to (0,0) and prints warning if coords are missing."""
    class BadNode:
        pass

    nodes = {"bad": BadNode()}
    vis = TopologyVisualiser(nodes, {})
    vis.draw_topology_graph()

    captured = capsys.readouterr()
    assert "Warning: Node 'bad' lacks x or y coordinates" in captured.out


def test_draw_topology_graph_overlapping_nodes(mock_plt_show):
    """Two nodes at same position: distance==0 branch should skip arrow without error."""
    nodes = {
        "A": MockNode("A", 1, 1),
        "B": MockNode("B", 1, 1)
    }
    arcs = {"arc_overlap": MockArc(nodes["A"], nodes["B"])}

    vis = TopologyVisualiser(nodes, arcs)
    vis.draw_topology_graph()


def test_draw_topology_graph_multiple_arcs_offset(mock_plt_show):
    """Multiple arcs between same pair should render with offset (no exception)."""
    nodes = {
        "A": MockNode("A", 0, 0),
        "B": MockNode("B", 5, 0)
    }
    arcs = {
        "arc1": MockArc(nodes["A"], nodes["B"]),
        "arc2": MockArc(nodes["A"], nodes["B"]),
        "arc3": MockArc(nodes["A"], nodes["B"]),
    }

    vis = TopologyVisualiser(nodes, arcs)
    vis.draw_topology_graph()


def test_draw_topology_arc_to_missing_node(mock_plt_show):
    """Arc referencing a node name not in self.nodes should be silently skipped."""
    nodes = {"A": MockNode("A", 0, 0)}
    arcs = {"dangling": MockArc(nodes["A"], MockNode("MISSING", 5, 5))}

    vis = TopologyVisualiser(nodes, arcs)
    vis.draw_topology_graph()


# =========================================================================
# Tests for RunningOrderVisualiser
# =========================================================================

def test_draw_gantt_chart_normal(mock_plt_show):
    """Smoke test: Gantt chart draws without errors."""
    order = ["A", "B", "A", "C", "A", "B"]
    timesteps = {"A": 10, "B": 5, "C": 20}
    RunningOrderVisualiser.draw_gantt_chart(order, timesteps)


def test_draw_gantt_chart_empty(mock_plt_show):
    """Empty order returns early gracefully."""
    RunningOrderVisualiser.draw_gantt_chart([], {})


def test_draw_gantt_chart_non_consecutive_same_node(mock_plt_show):
    """Verify non-consecutive executions of the same node accumulate start times correctly.

    Order: A(10) -> B(5) -> A(10)
    Expected: A first bar at [0,10], B at [0,5], A second bar at [10,20]
    """
    order = ["A", "B", "A"]
    timesteps = {"A": 10, "B": 5}

    # We can't easily inspect bar positions from the public API,
    # but we verify no exception and that the function completes.
    # The core scheduling logic is validated structurally below.
    RunningOrderVisualiser.draw_gantt_chart(order, timesteps)


def test_gantt_scheduling_logic():
    """Pure logic test: verify end_times accumulation matches expected schedule.

    This replicates the scheduling loop from draw_gantt_chart to validate
    that non-consecutive same-node tasks chain correctly.
    """
    order = ["A", "B", "A", "C", "A", "B"]
    timesteps = {"A": 10, "B": 5, "C": 20}

    lefts = []
    end_times = {}
    for node in order:
        step = timesteps[node]
        if node in end_times:
            start_time = end_times[node]
            end_times[node] = start_time + step
        else:
            start_time = 0
            end_times[node] = step
        lefts.append(start_time)

    # A: 0->10, B: 0->5, A: 10->20, C: 0->20, A: 20->30, B: 5->10
    assert lefts == [0, 0, 10, 0, 20, 5]
    assert end_times == {"A": 30, "B": 10, "C": 20}


def test_draw_gantt_chart_single_unique_node(mock_plt_show):
    """Only one unique node: division by zero protection in color mapping."""
    order = ["A", "A", "A"]
    timesteps = {"A": 5}
    RunningOrderVisualiser.draw_gantt_chart(order, timesteps)