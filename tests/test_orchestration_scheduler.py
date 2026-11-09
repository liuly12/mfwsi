# -*- coding: utf-8 -*-
import pytest
from mfwsi.orchestration.scheduler import Scheduler

class MockNode:
    def __init__(self, name, delta_t):
        self.name = name
        self.delta_t = delta_t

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

def test_validate_run_counts():
    """Test run count validation based on the hybrid timestep."""
    nodes = {
        "A": MockNode("A", 3600),
        "B": MockNode("B", 1800)
    }
    hybrid = 3600
    running_order = ["A", "B", "B"] # A runs 1 time, B runs 2 times
    
    counts = Scheduler.validate_run_counts(nodes, running_order, hybrid)
    assert counts["A"] == 1
    assert counts["B"] == 2
    
    # Should raise error if missing runs
    with pytest.raises(ValueError, match="requires 2 runs"):
        Scheduler.validate_run_counts(nodes, ["A", "B"], hybrid)