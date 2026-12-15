# -*- coding: utf-8 -*-
"""Unit tests for mfwsi.utils.data_hydration (the data-hydration layer).

SerializationTools.deserialize_value is stubbed to the identity for these tests:
what data_hydration *uniquely* owns is the recursive tree walk, whole-marker
replacement, ordering, and the ``existing`` map used for cross-variable time-axis
borrowing. Object restoration itself is SerializationTools' own unit-tested job.
"""
from datetime import datetime

import pytest

from mfwsi.core.serialization_tools import SerializationTools
from mfwsi.utils.data_hydration import resolve_node_config, DATA_SOURCE_KEY


@pytest.fixture(autouse=True)
def identity_deserialize(monkeypatch):
    monkeypatch.setattr(
        SerializationTools, "deserialize_value", staticmethod(lambda v: v)
    )


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def test_passthrough_scalars_and_plain_containers():
    cfg = {
        "_module_type": "DataStorage",
        "delta_t": 86400,
        "constant_data": {"soil_porosity": 0.45, "initial_head": 10.0},
    }
    out = resolve_node_config(cfg)
    assert out["constant_data"]["soil_porosity"] == 0.45
    assert out["constant_data"]["initial_head"] == 10.0
    assert out["_module_type"] == "DataStorage"


def test_empty_containers_passthrough():
    cfg = {"empty_dict": {}, "empty_list": [], "empty_tuple": ()}
    out = resolve_node_config(cfg)
    assert out["empty_dict"] == {}
    assert out["empty_list"] == []
    assert out["empty_tuple"] == ()


def test_input_config_is_not_mutated_on_success(tmp_path):
    csv = _write(tmp_path, "ok.csv", "value\n2024-01-01,1.0\n")
    cfg = {"data": {DATA_SOURCE_KEY: {"type": "csv", "path": csv, "index_column": 0, "value_column": "value"}}}
    original_spec = cfg["data"][DATA_SOURCE_KEY].copy()

    resolve_node_config(cfg)

    assert cfg["data"][DATA_SOURCE_KEY] == original_spec


def test_input_config_is_not_mutated_on_error():
    cfg = {"timeseries_data": {"gw_boundary_fluxes": {DATA_SOURCE_KEY: {
        "type": "csv", "path": "/nope"}}}}
    try:
        resolve_node_config(cfg)
    except Exception:
        pass
    assert cfg["timeseries_data"]["gw_boundary_fluxes"][DATA_SOURCE_KEY]["path"] == "/nope"


def test_data_source_marker_hydrated_in_place(tmp_path):
    csv = _write(tmp_path, "rain.csv", "value\n2024-01-01,5.0\n2024-01-02,7.0\n")
    cfg = {"timeseries_data": {"rainfall": {DATA_SOURCE_KEY: {
        "type": "csv", "path": csv, "index_column": 0, "value_column": "value"}}}}
    out = resolve_node_config(cfg)
    rain = out["timeseries_data"]["rainfall"]
    assert DATA_SOURCE_KEY not in rain
    assert rain == {datetime(2024, 1, 1): 5.0, datetime(2024, 1, 2): 7.0}


def test_ordering_and_cross_variable_time_axis_borrow(tmp_path):
    rain = _write(tmp_path, "rain.csv", "value\n2024-01-01,1.0\n2024-01-02,2.0\n")
    missing = str(tmp_path / "missing_bc.csv")
    cfg = {"timeseries_data": {
        "rainfall": {DATA_SOURCE_KEY: {
            "type": "csv", "path": rain, "index_column": 0, "value_column": "value"}},
        "gw_boundary_fluxes": {DATA_SOURCE_KEY: {
            "type": "csv", "path": missing, "value_column": "flow",
            "on_missing": {"strategy": "constant", "value": 0.0,
                           "time_axis_from": "rainfall"}}},
    }}
    out = resolve_node_config(cfg)
    assert out["timeseries_data"]["gw_boundary_fluxes"] == {
        datetime(2024, 1, 1): 0.0, datetime(2024, 1, 2): 0.0}


def test_list_of_specs_hydrated(tmp_path):
    csv = _write(tmp_path, "a.csv", "value\n2024-01-01,3.0\n")
    cfg = {"constant_data": {"heads": [{DATA_SOURCE_KEY: {
        "type": "csv", "path": csv, "index_column": 0, "value_column": "value"}},
        {"_class": "Foo"}]}}
    out = resolve_node_config(cfg)
    heads = out["constant_data"]["heads"]
    assert heads[0] == {datetime(2024, 1, 1): 3.0}
    assert heads[1] == {"_class": "Foo"}


def test_tuple_recursive_resolution(tmp_path):
    csv = _write(tmp_path, "t.csv", "value\n2024-01-01,9.0\n")
    cfg = {"data_tuple": ({DATA_SOURCE_KEY: {
        "type": "csv", "path": csv, "index_column": 0, "value_column": "value"}}, "plain")}
    out = resolve_node_config(cfg)
    result = out["data_tuple"]
    assert isinstance(result, tuple)
    assert result[0] == {datetime(2024, 1, 1): 9.0}
    assert result[1] == "plain"


def test_scalar_passthrough_never_loaded():
    cfg = {"timeseries_data": {"gw_demand": 0.0}}
    out = resolve_node_config(cfg)
    assert out["timeseries_data"]["gw_demand"] == 0.0


def test_existing_only_registers_direct_data_source_keys(tmp_path):
    """Keys whose values are plain dicts (not _data_source markers) must NOT be added to existing."""
    rain = _write(tmp_path, "rain.csv", "value\n2024-01-01,1.0\n")
    cfg = {
        "rainfall": {DATA_SOURCE_KEY: {"type": "csv", "path": rain, "index_column": 0, "value_column": "value"}},
        "metadata": {"source": "manual", "version": 2}
    }
    out = resolve_node_config(cfg)
    assert out["metadata"] == {"source": "manual", "version": 2}
    assert out["rainfall"] == {datetime(2024, 1, 1): 1.0}


def test_nested_data_source_in_list_does_not_register_parent_key(tmp_path):
    """A _data_source inside a list should hydrate but NOT register the parent key in existing."""
    csv = _write(tmp_path, "nested.csv", "value\n2024-01-01,4.0\n")
    
    ref_csv = _write(tmp_path, "ref.csv", "value\n2024-01-01,1.0\n2024-01-02,2.0\n")
    
    cfg = {
        "reference_series": {DATA_SOURCE_KEY: {
            "type": "csv", "path": ref_csv, "index_column": 0, "value_column": "value"}},
        "series_list": [{DATA_SOURCE_KEY: {
            "type": "csv", "path": csv, "index_column": 0, "value_column": "value"}}],
        "dependent": {DATA_SOURCE_KEY: {
            "type": "csv", 
            "path": str(tmp_path / "missing.csv"), 
            "value_column": "v",
            "on_missing": {
                "strategy": "constant", 
                "value": -1.0, 
                "time_axis_from": "reference_series"
            }
        }}
    }
    
    out = resolve_node_config(cfg)

    assert out["series_list"][0] == {datetime(2024, 1, 1): 4.0}

    assert out["dependent"] == {
        datetime(2024, 1, 1): -1.0, 
        datetime(2024, 1, 2): -1.0
    }
