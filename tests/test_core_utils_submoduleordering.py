# -*- coding: utf-8 -*-
"""
Unit tests for core.utils.submodule_ordering module.
Validates dependency graph construction, topological sorting, and cycle detection.
"""
import pytest
from core.utils.deferred_expression import DeferredExpr
from core.utils.submodule_ordering import (
    build_variable_graph,
    sort_submodules,
    find_cycle
)


# =========================================================================
# Tests for build_variable_graph
# =========================================================================

def test_build_variable_graph_empty():
    """Test building a graph from an empty configuration."""
    assert build_variable_graph({}) == {}


def test_build_variable_graph_no_dependencies():
    """Test that modules without DeferredExpr dependencies have empty sets."""
    configs = {
        "mod_A": {"init_config": {"a": 1, "b": 2}},
        "mod_B": {"init_config": {"c": 3}}
    }
    graph = build_variable_graph(configs)
    assert graph == {"mod_A": set(), "mod_B": set()}


def test_build_variable_graph_with_dependencies():
    """Test extracting dependencies from DeferredExpr."""
    configs = {
        "mod_A": {
            "init_config": {
                "val1": DeferredExpr("{mod_B.x} + {mod_C.y}", variables={"mod_B.x", "mod_C.y"}),
                "val2": DeferredExpr("{self.z} * 2", variables={"self.z"}),
                "val3": "constant_value"
            }
        },
        "mod_B": {"init_config": {}}
    }
    graph = build_variable_graph(configs)
    
    # mod_A depends on mod_B and mod_C (self.z is ignored)
    assert graph["mod_A"] == {"mod_B", "mod_C"}
    # mod_B has no dependencies
    assert graph["mod_B"] == set()


# =========================================================================
# Tests for sort_submodules
# =========================================================================

def test_sort_submodules_empty():
    """Test topological sort on an empty graph."""
    assert sort_submodules({}) == []


def test_sort_submodules_no_deps():
    """Test sorting independent modules (should fall back to alphabetical)."""
    graph = {
        "C": set(),
        "A": set(),
        "B": set()
    }
    # The implementation uses sorted(ready), so it should be A, B, C
    assert sort_submodules(graph) == ["A", "B", "C"]


def test_sort_submodules_linear():
    """Test sorting a strict linear dependency chain: A -> B -> C."""
    graph = {
        "A": {"B"},
        "B": {"C"},
        "C": set()
    }
    # C must be first, then B, then A
    assert sort_submodules(graph) == ["C", "B", "A"]


def test_sort_submodules_complex():
    """Test sorting a complex branching dependency graph."""
    # A depends on B and C
    # B depends on D
    graph = {
        "A": {"B", "C"},
        "B": {"D"},
        "C": set(),
        "D": set()
    }
    order = sort_submodules(graph)
    
    # C and D have no deps, so they are resolved first (C, D alphabetically).
    # Then B can be resolved (since D is resolved).
    # Finally A can be resolved.
    assert order == ["C", "D", "B", "A"]


def test_sort_submodules_with_external_deps():
    """Test that dependencies outside the graph are safely ignored."""
    # A depends on B, but B is not in the graph (assumed already resolved)
    graph = {"A": {"B"}}
    assert sort_submodules(graph) == ["A"]


def test_sort_submodules_cycle():
    """Test that a circular dependency raises a ValueError."""
    graph = {
        "A": {"B"},
        "B": {"C"},
        "C": {"A"}
    }
    with pytest.raises(ValueError, match="Circular reference detected"):
        sort_submodules(graph)


# =========================================================================
# Tests for find_cycle
# =========================================================================

def test_find_cycle_direct():
    """Test that find_cycle successfully identifies a multi-node cycle."""
    graph = {
        "A": {"B"},
        "B": {"C"},
        "C": {"A"}
    }
    remaining = set(graph.keys())
    cycle_path = find_cycle(graph, remaining)
    
    # Depending on the iteration order, it could start at A, B, or C
    assert "A → B → C → A" in cycle_path or \
           "B → C → A → B" in cycle_path or \
           "C → A → B → C" in cycle_path


def test_find_cycle_self_loop():
    """Test that find_cycle identifies a self-referencing loop."""
    graph = {"A": {"A"}}
    cycle_path = find_cycle(graph, {"A"})
    assert cycle_path == "A → A"