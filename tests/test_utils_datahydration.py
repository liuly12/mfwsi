
# -*- coding: utf-8 -*-
"""Unit tests for mfwsi.utils.config_resolver (the data-hydration layer).

Note on module naming: this layer was discussed under the name
``data_hydration.hydrate_node_config`` but is delivered as
``config_resolver.resolve_node_config``. If you adopt the rename, change the
import below -- everything else is unchanged.

SerializationTools.deserialize_value is stubbed to the identity for these tests:
what config_resolver *uniquely* owns is the recursive tree walk, whole-marker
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
    # business scalars survive untouched, reserved keys stay in place
    assert out["constant_data"]["soil_porosity"] == 0.45
    assert out["constant_data"]["initial_head"] == 10.0
    assert out["_module_type"] == "DataStorage"


def test_input_config_is_not_mutated():
    cfg = {"timeseries_data": {"gw_boundary_fluxes": {DATA_SOURCE_KEY: {
        "type": "csv", "path": "/nope"}}}}
    try:
        resolve_node_config(cfg)  # missing file -> FileNotFoundError
    except Exception:
        pass
    # deep-copy protects the caller's dict even when hydration raises
    assert cfg["timeseries_data"]["gw_boundary_fluxes"][DATA_SOURCE_KEY]["path"] == "/nope"


def test_data_source_marker_hydrated_in_place(tmp_path):
    csv = _write(tmp_path, "rain.csv", "value\n2024-01-01,5.0\n2024-01-02,7.0\n")
    cfg = {"timeseries_data": {"rainfall": {DATA_SOURCE_KEY: {
        "type": "csv", "path": csv, "index_column": 0, "value_column": "value"}}}}
    out = resolve_node_config(cfg)
    rain = out["timeseries_data"]["rainfall"]
    # the whole {_data_source: spec} container is replaced by loaded data
    assert DATA_SOURCE_KEY not in rain
    assert rain == {datetime(2024, 1, 1): 5.0, datetime(2024, 1, 2): 7.0}


def test_ordering_and_cross_variable_time_axis_borrow(tmp_path):
    """Missing gw_boundary_fluxes borrows rainfall's axis -> constant 0 fill."""
    rain = _write(tmp_path, "rain.csv", "value\n2024-01-01,1.0\n2024-01-02,2.0\n")
    missing = str(tmp_path / "missing_bc.csv")
    cfg = {"timeseries_data": {
        # rainfall declared FIRST so it is registered in `existing`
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
    assert heads[1] == {"_class": "Foo"}  # plain dict without marker is untouched


def test_scalar_passthrough_never_loaded():
    # a business value that is NOT a dict carrying the marker is kept verbatim
    cfg = {"timeseries_data": {"gw_demand": 0.0}}
    out = resolve_node_config(cfg)
    assert out["timeseries_data"]["gw_demand"] == 0.0