# -*- coding: utf-8 -*-
from datetime import datetime, timedelta
from mfwsi.orchestration.node import Node
from mfwsi.structure.module import Module
from unittest.mock import MagicMock

class MockModule(Module):
    def __init__(self):
        super().__init__(name="TestModule")
        self.t = datetime(2024, 1, 1)
        self.delta_t = 3600
        self.flow = 42.0

def test_node_run_one_timestep():
    """Test the lifecycle of a Node (Prepare -> Run -> Finalize -> Save)."""
    module = MockModule()
    io_manager = MagicMock()
    
    node = Node(module, io_manager)
    
    # Register a save target
    start = datetime(2024, 1, 1)
    end = datetime(2024, 1, 2)
    node.add_save_target("flow", start, end, 1)
    
    # Run one timestep
    node.run_one_timestep()
    
    # Verify IOManager called
    io_manager.prepare_step.assert_called_once()
    io_manager.finalize_step.assert_called_once()
    io_manager.reset_timestep.assert_called_once()
    
    # Verify time advanced
    assert node.t == datetime(2024, 1, 1) + timedelta(seconds=3600)
    
    # Verify results were recorded
    assert len(node._results["flow"]) == 1
    assert node._results["flow"][datetime(2024, 1, 1)] == 42.0