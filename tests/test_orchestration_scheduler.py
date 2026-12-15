# -*- coding: utf-8 -*-
import pytest
from mfwsi.orchestration.scheduler import Scheduler

class MockNode:
    def __init__(self, name, delta_t):
        self.name = name
        self.delta_t = delta_t

# ==========================================
# Tests for calculate_hybrid_time_step
# ==========================================

def test_calculate_hybrid_time_step():
    """Test LCM/divisibility calculation of timesteps."""
    nodes = {
        "A": MockNode("A", 3600),
        "B": MockNode("B", 1800),
        "C": MockNode("C", 7200)
    }
    hybrid = Scheduler.calculate_hybrid_time_step(nodes)
    assert hybrid == 7200
    
    # Should raise error for non-divisible timesteps
    nodes_bad = {"A": MockNode("A", 3600), "B": MockNode("B", 5000)}
    with pytest.raises(ValueError, match="Incompatible timesteps"):
        Scheduler.calculate_hybrid_time_step(nodes_bad)

def test_calculate_hybrid_time_step_empty_nodes():
    """Verify returns 0.0 when no nodes are provided."""
    assert Scheduler.calculate_hybrid_time_step({}) == 0.0

def test_calculate_hybrid_time_step_zero_delta_t():
    """Verify zero delta_t is handled without ZeroDivisionError."""
    nodes = {
        "A": MockNode("A", 3600),
        "B": MockNode("B", 0)
    }
    # Should not raise, and return max of valid timesteps
    hybrid = Scheduler.calculate_hybrid_time_step(nodes)
    assert hybrid == 3600

def test_calculate_hybrid_time_step_float_tolerance():
    """Verify floating point tolerance (1e-10) works correctly for slightly smaller divisors."""
    # Within tolerance (slightly smaller divisor): should NOT raise
    # Note: Using slightly smaller ensures the modulo remainder is near 0, not near the divisor.
    nodes_ok = {
        "A": MockNode("A", 3600.0),
        "B": MockNode("B", 1800.0 - 1e-11)  
    }
    assert Scheduler.calculate_hybrid_time_step(nodes_ok) == 3600.0

    # Beyond tolerance: SHOULD raise
    nodes_bad = {
        "A": MockNode("A", 3600.0),
        "B": MockNode("B", 1800.0 - 1e-9)   
    }
    with pytest.raises(ValueError, match="Incompatible timesteps"):
        Scheduler.calculate_hybrid_time_step(nodes_bad)

# ==========================================
# Tests for validate_run_counts
# ==========================================

def test_validate_run_counts():
    """Test run count validation based on the hybrid timestep."""
    nodes = {
        "A": MockNode("A", 3600),
        "B": MockNode("B", 1800)
    }
    hybrid = 3600
    running_order = ["A", "B", "B"] # A runs 1 time, B runs 2 times
    
    counts = Scheduler.validate_run_counts(nodes, running_order, hybrid)
    
    # Improved assertion: verify the exact returned dictionary structure
    assert counts == {"A": 1, "B": 2}
    
    # Should raise error if missing runs
    with pytest.raises(ValueError, match="requires 2 runs"):
        Scheduler.validate_run_counts(nodes, ["A", "B"], hybrid)

def test_validate_run_counts_excess_runs():
    """Verify error is raised when a node runs MORE times than required."""
    nodes = {
        "A": MockNode("A", 3600),
        "B": MockNode("B", 1800)
    }
    hybrid = 3600
    # B requires 2 runs, but scheduled 3 times
    with pytest.raises(ValueError, match="requires 2 runs"):
        Scheduler.validate_run_counts(nodes, ["A", "B", "B", "B"], hybrid)