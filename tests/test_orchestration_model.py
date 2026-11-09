# -*- coding: utf-8 -*-
import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch
from mfwsi.orchestration.model import Model
from mfwsi.orchestration.node import Node
from mfwsi.structure.module import Module

class MockModule(Module):
    def __init__(self, name, delta_t):
        super().__init__(name=name)
        self.delta_t = delta_t
        self.t = None
        self.flow = 0.0

def test_model_orchestration_run(monkeypatch, tmp_path):
    """Test the end-to-end run of the Model."""
    monkeypatch.chdir(tmp_path) # Redirect result files to tmp_path
    
    model = Model(name="TestSim")
    
    # 1. Setup modules and nodes
    mod_a = MockModule("A", 3600)
    mod_b = MockModule("B", 1800)
    
    mock_io_a = MagicMock()
    mock_io_a.connected_arcs = {'sending': {}, 'receiving': {}}
    mock_io_b = MagicMock()
    mock_io_b.connected_arcs = {'sending': {}, 'receiving': {}}
    
    node_a = Node(mod_a, mock_io_a)
    node_b = Node(mod_b, mock_io_b)
    
    model.add_nodes([node_a, node_b])
    
    # 2. Setup Arc
    mock_arc = MagicMock()
    mock_arc.name = "A-to-B"
    mock_arc.from_node = node_a
    mock_arc.to_node = node_b
    model.arcs["A-to-B"] = mock_arc
    
    # 3. Connect
    model.connect_nodes_arcs(draw_topology_graph=False)
    
    # Assert IOManagers received the arc
    assert "A-to-B" in node_a.io_manager.connected_arcs["sending"]
    assert "A-to-B" in node_b.io_manager.connected_arcs["receiving"]
    
    # 4. Set Time and Running Order
    model.set_time_range(datetime(2024, 1, 1), datetime(2024, 1, 1, 1, 0, 0)) # 1 hour
    model.set_running_order(["A", "B", "B"], draw_gantt_chart=False)
    
    # 5. Verify hybrid timestep and counts
    assert model.hybrid_time_step == 3600
    assert model.node_run_counts["A"] == 1
    assert model.node_run_counts["B"] == 2
    
    # 6. Run Simulation
    with patch("mfwsi.orchestration.model.ResultsSaver") as mock_saver:
        model.run()
        
        # Verify ResultsSaver was called
        mock_saver.assert_called_once_with("TestSim", model.nodes)
        mock_saver.return_value.save_final_results.assert_called_once()
        
    # Verify time advanced correctly
    assert model.nodes["A"].t == datetime(2024, 1, 1, 1, 0, 0)