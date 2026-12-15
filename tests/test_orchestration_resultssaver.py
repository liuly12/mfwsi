# -*- coding: utf-8 -*-
import json
import pytest
import numpy as np
import pandas as pd
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

from mfwsi.orchestration.results_saver import ResultsSaver


class MockNode:
    """Mock Node containing _results for ResultsSaver testing."""
    def __init__(self, results: dict):
        self._results = results


@pytest.fixture
def output_dir(tmp_path):
    """Provide a temporary output directory for each test."""
    return tmp_path / "test_output"


class TestResultsSaverScalar:
    """Tests for scalar value serialization to Parquet."""

    def test_save_scalar_to_parquet(self, output_dir):
        """Verify scalar results are correctly saved to Parquet format."""
        t1 = datetime(2024, 1, 1, 0, 0)
        t2 = datetime(2024, 1, 1, 1, 0)
        nodes = {
            "node_a": MockNode({
                "flow": {t1: 10.5, t2: 20.3},
                "temperature": {t1: 25.0}
            })
        }
        saver = ResultsSaver("test_model", nodes, str(output_dir))
        saver.save_final_results()

        parquet_path = output_dir / "results_test_model.parquet"
        assert parquet_path.exists()

        df = pd.read_parquet(parquet_path)
        assert len(df) == 3
        assert set(df.columns) == {"node", "variable", "time", "value"}

        flow_rows = df[(df["node"] == "node_a") & (df["variable"] == "flow")]
        assert len(flow_rows) == 2
        assert sorted(flow_rows["value"].tolist()) == [10.5, 20.3]

    def test_no_parquet_when_empty(self, output_dir):
        """Verify no Parquet file is created when there are no scalar results."""
        nodes = {"node_a": MockNode({"flow": {}})}
        saver = ResultsSaver("empty_model", nodes, str(output_dir))
        saver.save_final_results()

        assert not (output_dir / "results_empty_model.parquet").exists()


class TestResultsSaverComplex:
    """Tests for complex type (ndarray, dict, list) serialization to JSON."""

    def test_save_ndarray_to_json(self, output_dir):
        """Verify numpy arrays are converted to lists and saved to JSON."""
        t1 = datetime(2024, 1, 1)
        arr = np.array([1.0, 2.0, 3.0])
        nodes = {
            "node_b": MockNode({
                "velocity_profile": {t1: arr}
            })
        }
        saver = ResultsSaver("json_model", nodes, str(output_dir))
        saver.save_final_results()

        json_path = output_dir / "results_json_model.json"
        assert json_path.exists()

        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert "node_b" in data
        assert "velocity_profile" in data["node_b"]
        key = t1.isoformat()
        assert data["node_b"]["velocity_profile"][key] == [1.0, 2.0, 3.0]

    def test_save_dict_and_list_to_json(self, output_dir):
        """Verify dict and list values are saved as-is to JSON."""
        t1 = datetime(2024, 1, 1)
        nodes = {
            "node_c": MockNode({
                "metadata": {t1: {"key": "value"}},
                "tags": {t1: ["a", "b"]}
            })
        }
        saver = ResultsSaver("complex_model", nodes, str(output_dir))
        saver.save_final_results()

        json_path = output_dir / "results_complex_model.json"
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert data["node_c"]["metadata"][t1.isoformat()] == {"key": "value"}
        assert data["node_c"]["tags"][t1.isoformat()] == ["a", "b"]


class TestResultsSaverMemoryCleanup:
    """Tests for post-save memory cleanup behavior."""

    def test_results_cleared_after_save(self, output_dir):
        """Verify node._results is cleared after saving to free memory."""
        t1 = datetime(2024, 1, 1)
        node = MockNode({"flow": {t1: 42.0}})
        nodes = {"node_a": node}

        saver = ResultsSaver("cleanup_model", nodes, str(output_dir))
        saver.save_final_results()

        assert len(node._results) == 0
        assert node._results == {}


class TestResultsSaverMixed:
    """Tests for mixed scalar and complex types across multiple nodes."""

    def test_mixed_types_split_correctly(self, output_dir):
        """Verify scalars go to Parquet and complex types go to JSON simultaneously."""
        t1 = datetime(2024, 1, 1)
        nodes = {
            "scalar_node": MockNode({"pressure": {t1: 100.0}}),
            "complex_node": MockNode({"spectrum": {t1: np.array([0.1, 0.2])}}),
            "empty_node": MockNode({"unused": {}})
        }
        saver = ResultsSaver("mixed_model", nodes, str(output_dir))
        saver.save_final_results()

        # Both files should exist
        assert (output_dir / "results_mixed_model.parquet").exists()
        assert (output_dir / "results_mixed_model.json").exists()

        # Parquet only contains scalar data
        df = pd.read_parquet(output_dir / "results_mixed_model.parquet")
        assert len(df) == 1
        assert df.iloc[0]["variable"] == "pressure"

        # JSON only contains complex data
        with open(output_dir / "results_mixed_model.json", 'r', encoding='utf-8') as f:
            data = json.load(f)
        assert "complex_node" in data
        assert "scalar_node" not in data