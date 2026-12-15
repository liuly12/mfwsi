# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.utils.submodule_ordering module.
Validates dependency graph construction, topological sorting, and cycle detection.
"""
import pytest
from mfwsi.utils.deferred_expression import DeferredExpr
from mfwsi.structure.submodule_ordering import (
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


def test_build_variable_graph_missing_init_config():
    """Test that missing init_config key defaults to empty dict and is handled gracefully."""
    configs = {
        "mod_A": {},  # no init_config key → defaults to {} via .get()
    }
    graph = build_variable_graph(configs)
    assert graph == {"mod_A": set()}


def test_build_variable_graph_none_init_config_raises():
    """Test that explicit None init_config raises AttributeError (current contract)."""
    configs = {
        "mod_B": {"init_config": None}
    }
    with pytest.raises(AttributeError, match="'NoneType' object has no attribute 'values'"):
        build_variable_graph(configs)


def test_build_variable_graph_with_dependencies():
    """Test extracting dependencies from DeferredExpr."""
    configs = {
        "mod_A": {
            "init_config": {
                "val1": DeferredExpr("{mod_B.x} + {mod_C.y}", variables={"mod_B.x", "mod_C.y"}),
                "val2": DeferredExpr("{self.mod_D.attr} * 2", variables={"self.mod_D.attr"}),
                "val3": "constant_value",
                "val4": DeferredExpr("literal", variables=set())  # empty variables
            }
        },
        "mod_B": {"init_config": {}},
        "mod_D": {"init_config": {}}
    }
    graph = build_variable_graph(configs)
    
    # mod_A depends on mod_B (external ref), mod_C (not in all_configs but still added),
    # and mod_D (via self.mod_D.attr with len>=3 and mod_D in all_configs)
    assert graph["mod_A"] == {"mod_B", "mod_C", "mod_D"}
    assert graph["mod_B"] == set()
    assert graph["mod_D"] == set()


def test_build_variable_graph_self_ref_short_path_ignored():
    """Test that self.x (only two parts) is ignored as dependency."""
    configs = {
        "mod_A": {
            "init_config": {
                "val": DeferredExpr("{self.x}", variables={"self.x"})
            }
        }
    }
    graph = build_variable_graph(configs)
    assert graph["mod_A"] == set()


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
    assert sort_submodules(graph) == ["A", "B", "C"]


def test_sort_submodules_linear():
    """Test sorting a strict linear dependency chain: A -> B -> C."""
    graph = {
        "A": {"B"},
        "B": {"C"},
        "C": set()
    }
    assert sort_submodules(graph) == ["C", "B", "A"]


def test_sort_submodules_complex():
    """Test sorting a complex branching dependency graph."""
    graph = {
        "A": {"B", "C"},
        "B": {"D"},
        "C": set(),
        "D": set()
    }
    order = sort_submodules(graph)
    assert order == ["C", "D", "B", "A"]


def test_sort_submodules_with_external_deps():
    """Test that dependencies outside the graph are safely ignored."""
    graph = {"A": {"B"}}
    assert sort_submodules(graph) == ["A"]


def test_sort_submodules_mixed_internal_external_deps():
    """Test graph with both internal and external dependencies."""
    # A depends on B (internal) and X (external)
    # B depends on Y (external)
    graph = {
        "A": {"B", "X"},
        "B": {"Y"}
    }
    order = sort_submodules(graph)
    # B has no internal deps (Y is external), so resolved first; then A
    assert order == ["B", "A"]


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
    
    # Validate it's a valid cycle string containing all nodes and returning to start
    assert "→" in cycle_path
    parts = cycle_path.split(" → ")
    assert len(parts) >= 2
    assert parts[0] == parts[-1]  # must be a cycle
    assert set(parts[:-1]) == {"A", "B", "C"}


def test_find_cycle_self_loop():
    """Test that find_cycle identifies a self-referencing loop."""
    graph = {"A": {"A"}}
    cycle_path = find_cycle(graph, {"A"})
    assert cycle_path == "A → A"


def test_find_cycle_returns_fallback_when_no_cycle():
    """Test that find_cycle returns fallback string when no cycle exists in remaining."""
    graph = {
        "A": {"B"},
        "B": set()
    }
    result = find_cycle(graph, {"A", "B"})
    assert result == "Unknown cycle"