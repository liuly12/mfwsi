# -*- coding: utf-8 -*-
import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock

from mfwsi.orchestration.node import Node
from mfwsi.structure.module import Module


class MockModule(Module):
    """Mock Module for testing purposes."""
    def __init__(self):
        super().__init__(name="TestModule")
        self.t = datetime(2024, 1, 1)
        self.delta_t = 3600  # 1 hour
        self.flow = 42.0
        self.temperature = 25.0


class TestNodeLifecycle:
    """Tests for the core lifecycle and basic functionality of Node."""

    def test_run_one_timestep_basic(self):
        """Basic test: verify single lifecycle (Prepare -> Run -> Finalize -> Save)."""
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)

        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        node.add_save_target("flow", start, end, 1)

        # Run one timestep
        node.run_one_timestep()

        # Verify IOManager calls
        io_manager.prepare_step.assert_called_once()
        io_manager.finalize_step.assert_called_once()
        io_manager.reset_timestep.assert_called_once()

        # Verify time advancement (accessed via __getattr__ delegation to module.t)
        assert node.t == datetime(2024, 1, 1) + timedelta(seconds=3600)

        # Verify result recording (recorded when t == start)
        assert len(node._results["flow"]) == 1
        assert node._results["flow"][datetime(2024, 1, 1)] == 42.0


class TestNodeSaveLogic:
    """Tests for various boundary and configuration scenarios of _save_results."""

    def test_save_interval(self):
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)
    
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        node.add_save_target("flow", start, end, 2)
    
        # Step 0 (t=start): 0 % (3600*2) == 0, saves initial state
        node.run_one_timestep()
        assert len(node._results["flow"]) == 1
        assert node._results["flow"][datetime(2024, 1, 1)] == 42.0
    
        # Step 1 (t=start+3600): 3600 % 7200 != 0, no save
        node.run_one_timestep()
        assert len(node._results["flow"]) == 1
    
        # Step 2 (t=start+7200): 7200 % 7200 == 0, saves
        node.run_one_timestep()
        assert len(node._results["flow"]) == 2
        expected_time = datetime(2024, 1, 1) + timedelta(seconds=7200)
        assert node._results["flow"][expected_time] == 42.0

    def test_save_out_of_time_window(self):
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)
    
        start = datetime(2024, 1, 1) + timedelta(seconds=7200)   # 02:00
        end = datetime(2024, 1, 1) + timedelta(seconds=10800)     # 03:00
        node.add_save_target("flow", start, end, 1)
    
        # t_check=00:00 -> advance to 01:00 (before window)
        node.run_one_timestep()
        assert len(node._results["flow"]) == 0
    
        # t_check=01:00 -> advance to 02:00 (before window)
        node.run_one_timestep()
        assert len(node._results["flow"]) == 0
    
        # t_check=02:00 == start -> save, then advance to 03:00
        node.run_one_timestep()
        assert len(node._results["flow"]) == 1
        assert node._results["flow"][start] == 42.0
    
        # t_check=03:00 == end -> save, then advance to 04:00
        node.run_one_timestep()
        assert len(node._results["flow"]) == 2
        assert node._results["flow"][end] == 42.0
    
        # t_check=04:00 > end -> no save
        node.run_one_timestep()
        assert len(node._results["flow"]) == 2

    def test_save_nonexistent_attribute(self):
        """Verify that saving a non-existent attribute raises no error and records nothing."""
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)

        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
        node.add_save_target("nonexistent_attr", start, end, 1)

        # Execution should not raise any exception
        node.run_one_timestep()

        # Result dict exists but contains no recorded values
        assert len(node._results["nonexistent_attr"]) == 0

    def test_multiple_save_targets(self):
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)
    
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 2)
    
        node.add_save_target("flow", start, end, 1)
        node.add_save_target("temperature", start, end, 2)
    
        # Both save at t=start (0 % anything == 0)
        node.run_one_timestep()
        assert len(node._results["flow"]) == 1
        assert len(node._results["temperature"]) == 1  # ✅ Fixed: initial save occurs
    
        # flow saves again; temperature does not (3600 % 7200 != 0)
        node.run_one_timestep()
        assert len(node._results["flow"]) == 2
        assert len(node._results["temperature"]) == 1

class TestNodeGetattr:
    """Tests for __getattr__ delegation mechanism and recursion guard."""

    def test_getattr_delegation(self):
        """Verify that physical attributes are correctly delegated to module."""
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)

        assert node.flow == 42.0
        assert node.delta_t == 3600
        assert node.t == datetime(2024, 1, 1)

    def test_getattr_guard(self):
        module = MockModule()
        io_manager = MagicMock()
        node = Node(module, io_manager)
    
        # Use a name that won't be mangled but still starts with '__'
        # Actually, any dunder in class body gets mangled. 
        # Test via object.__getattribute__ bypass or use a non-mangled pattern.
        # Simplest: directly test the guard condition with a crafted attribute name
        with pytest.raises(AttributeError, match="has no attribute '__nonexistent'"):
            # Bypass Python's name mangling by using getattr() explicitly
            getattr(node, '__nonexistent')
    
        # Also verify that normal missing attributes delegate and raise from module
        with pytest.raises(AttributeError, match="'MockModule' object has no attribute 'totally_fake'"):
            _ = node.totally_fake