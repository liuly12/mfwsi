# -*- coding: utf-8 -*-
"""End-to-end orchestration test for mfwsi.orchestration.model.Model."""
import warnings
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
import yaml

from mfwsi.orchestration.model import Model
from mfwsi.orchestration.node import Node
from mfwsi.structure.module import Module


class MockModule(Module):
    def __init__(self, name="MockMod", delta_t=86400, t=None, **kwargs):
        super().__init__(name=name)
        self.delta_t = delta_t
        self.t = t
        self.flow = 0.0
        # Accept any extra kwargs from YAML business variable region
        for k, v in kwargs.items():
            setattr(self, k, v)


# =====================================================================
# Programmatic API Tests (existing, fixed)
# =====================================================================
def test_model_orchestration_run(monkeypatch, tmp_path):
    """Test the end-to-end run of the Model via programmatic API."""
    monkeypatch.chdir(tmp_path)

    model = Model(name="TestSim")

    mod_a = MockModule("A", 3600)
    mod_b = MockModule("B", 1800)

    mock_io_a = MagicMock()
    mock_io_a.connected_arcs = {'sending': {}, 'receiving': {}}
    mock_io_b = MagicMock()
    mock_io_b.connected_arcs = {'sending': {}, 'receiving': {}}

    node_a = Node(mod_a, mock_io_a)
    node_b = Node(mod_b, mock_io_b)
    model.add_nodes([node_a, node_b])

    mock_arc = MagicMock()
    mock_arc.name = "A-to-B"
    mock_arc.from_node = node_a
    mock_arc.to_node = node_b
    model.arcs["A-to-B"] = mock_arc

    model.connect_arcs(draw_topology_graph=False)

    assert "A-to-B" in node_a.io_manager.connected_arcs["sending"]
    assert "A-to-B" in node_b.io_manager.connected_arcs["receiving"]

    model.set_time_range(datetime(2024, 1, 1), datetime(2024, 1, 1, 1, 0, 0))
    model.set_running_order(["A", "B", "B"], draw_gantt_chart=False)

    assert model.hybrid_time_step == 3600
    assert model.node_run_counts["A"] == 1
    assert model.node_run_counts["B"] == 2

    with patch("mfwsi.orchestration.model.ResultsSaver") as mock_saver:
        model.run()
        # ✅ FIX: ResultsSaver takes 3 args (name, nodes, output_dir)
        mock_saver.assert_called_once_with("TestSim", model.nodes, "")
        mock_saver.return_value.save_final_results.assert_called_once()

    assert model.nodes["A"].module.t == datetime(2024, 1, 1, 1, 0, 0)


def test_incomplete_run_raises():
    """run() must refuse to execute without a full time/order configuration."""
    model = Model(name="Empty")
    with pytest.raises(ValueError, match="Simulation configuration is incomplete"):
        model.run()


# =====================================================================
# YAML Composition Layer Tests (NEW)
# =====================================================================
@pytest.fixture
def valid_config_yaml(tmp_path):
    """Create a minimal valid config.yaml for build_nodes_arcs_from_yaml."""
    config = {
        "name": "YAMLSim",
        "output_dir": str(tmp_path / "output"),
        "t_start": "2024-01-01 00:00:00",
        "t_end": "2024-01-02 00:00:00",
        "running_order": ["node_a"],
        "nodes": {
            "node_a": {
                "_module_type": "MockModule",
                "delta_t": 3600,
                "layout": {"x": 1.0, "y": 2.0},
                "_save_config": {
                    "flow": {
                        "start": "2024-01-01 00:00:00",
                        "end": "2024-01-02 00:00:00",
                        "every": 3600
                    }
                },
                "custom_param": 42,
            }
        },
        "arcs": [],
    }
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.dump(config))
    return cfg_path


@patch("mfwsi.orchestration.model.find_class_in_modulelib", return_value=MockModule)
def test_build_from_yaml(mock_find_cls, valid_config_yaml, tmp_path):
    """YAML one-shot: build_nodes_arcs_from_yaml + initialize."""
    model = Model()
    model.build_nodes_arcs_from_yaml(str(valid_config_yaml))

    assert model.name == "YAMLSim"
    assert model.output_dir == str(tmp_path / "output")
    assert "node_a" in model.nodes
    assert model.t_start == datetime(2024, 1, 1)
    assert model.t_end == datetime(2024, 1, 2)
    assert model.running_order == ["node_a"]

    # Verify business variable was forwarded to module
    assert model.nodes["node_a"].module.custom_param == 42

    # Initialize should not raise
    model.initialize(draw_topology_graph=False, draw_gantt_chart=False)
    assert model.hybrid_time_step is not None


@patch("mfwsi.orchestration.model.find_class_in_modulelib", return_value=MockModule)
def test_yaml_missing_module_type_raises(mock_find_cls, tmp_path):
    """Node without _module_type should raise ValueError."""
    config = {
        "t_start": "2024-01-01", "t_end": "2024-01-02",
        "nodes": {"bad_node": {"delta_t": 3600}},
    }
    cfg_path = tmp_path / "bad_config.yaml"
    cfg_path.write_text(yaml.dump(config))

    model = Model()
    with pytest.raises(ValueError, match="missing '_module_type'"):
        model.build_nodes_arcs_from_yaml(str(cfg_path))


@patch("mfwsi.orchestration.model.find_class_in_modulelib", return_value=MockModule)
def test_yaml_arc_unknown_node_raises(mock_find_cls, tmp_path):
    """Arc referencing unknown node should raise KeyError."""
    config = {
        "t_start": "2024-01-01", "t_end": "2024-01-02",
        "nodes": {"a": {"_module_type": "MockModule"}},
        "arcs": [{"from_node": "a", "to_node": "nonexistent"}],
    }
    cfg_path = tmp_path / "bad_arc.yaml"
    cfg_path.write_text(yaml.dump(config))

    model = Model()
    with pytest.raises(KeyError, match="unknown node 'nonexistent'"):
        model.build_nodes_arcs_from_yaml(str(cfg_path))


def test_parse_save_config_dict_and_list():
    """_parse_save_config handles both dict and list formats."""
    result = Model._parse_save_config({
        "attr_dict": {"start": "2024-01-01", "end": "2024-01-02", "every": 3600},
        "attr_list": ["2024-01-01", "2024-01-02", 7200],
    })
    assert result["attr_dict"] == (datetime(2024, 1, 1), datetime(2024, 1, 2), 3600)
    assert result["attr_list"] == (datetime(2024, 1, 1), datetime(2024, 1, 2), 7200)


def test_deprecated_connect_nodes_arcs_warns():
    """connect_nodes_arcs() should emit DeprecationWarning."""
    model = Model()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        # Will fail due to no nodes, but warning should fire first
        try:
            model.connect_nodes_arcs(draw_topology_graph=False)
        except Exception:
            pass
        deprecation_warnings = [x for x in w if issubclass(x.category, DeprecationWarning)]
        assert len(deprecation_warnings) >= 1
        assert "deprecated" in str(deprecation_warnings[0].message).lower()