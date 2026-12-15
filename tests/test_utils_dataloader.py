# -*- coding: utf-8 -*-
"""Unit tests for mfwsi.utils.data_loader.DataLoader (leaf spec reader).

Each test writes a throw-away CSV under tmp_path and asserts the exact
{datetime: float} mapping the reader returns. on_missing behaviour is exercised
against an explicitly supplied ``existing`` map (as config_resolver would).
"""
from datetime import datetime

import pytest

from mfwsi.utils.data_loader import DataLoader


@pytest.fixture
def loader():
    return DataLoader()


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


# ----------------------------- argument validation ---------------------------
def test_load_rejects_non_mapping(loader):
    with pytest.raises(ValueError, match="mapping"):
        loader.load(["not", "a", "spec"])


def test_load_rejects_unknown_type(loader, tmp_path):
    spec = {"type": "xlsx", "path": _write(tmp_path, "x.csv", "time,value\n")}
    with pytest.raises(ValueError, match="Unsupported data source type"):
        loader.load(spec)


def test_load_does_not_mutate_caller_spec(loader, tmp_path):
    path = _write(tmp_path, "w.csv", "time,value\n2024-01-01,1.0\n")
    spec = {"type": "csv", "path": path, "index_column": 0, "value_column": "value"}
    snapshot = dict(spec)
    loader.load(spec)
    assert spec == snapshot  # loader made its own copy; caller's dict untouched


# -------------------------------- wide-format csv ----------------------------
def test_read_wide_format_default_value_column(loader, tmp_path):
    path = _write(tmp_path, "wide.csv", "value\n2024-01-01,2.5\n2024-01-02,3.5\n")
    out = loader.load({"type": "csv", "path": path, "index_column": 0})
    assert out == {datetime(2024, 1, 1): 2.5, datetime(2024, 1, 2): 3.5}
    # Reinforcement: ensure keys are datetime, not str (pandas parse_dates behavior varies)
    assert all(isinstance(k, datetime) for k in out)


def test_read_named_value_column_negative(loader, tmp_path):
    path = _write(tmp_path, "bc.csv", "time,flow\n2024-01-01,-4.0\n2024-01-02,-1.5\n")
    out = loader.load({"type": "csv", "path": path,
                       "index_column": 0, "value_column": "flow"})
    assert out[datetime(2024, 1, 1)] == -4.0
    assert out[datetime(2024, 1, 2)] == -1.5


def test_read_scale_applied(loader, tmp_path):
    path = _write(tmp_path, "rain.csv", "value\n2024-01-01,2.0\n")
    out = loader.load({"type": "csv", "path": path,
                       "index_column": 0, "scale": 1e3})
    assert out[datetime(2024, 1, 1)] == 2000.0


# -------------------------------- long-format csv ----------------------------
def test_read_long_format_variable_filter(loader, tmp_path):
    csv = ("time,variable,value\n"
           "2024-01-01,precipitation,10.0\n"
           "2024-01-01,et0,2.0\n"
           "2024-01-02,precipitation,20.0\n"
           "2024-01-02,et0,3.0\n")
    path = _write(tmp_path, "long.csv", csv)
    out = loader.load({"type": "csv", "path": path,
                       "time_column": "time", "variable": "precipitation"})
    assert out == {datetime(2024, 1, 1): 10.0, datetime(2024, 1, 2): 20.0}


def test_read_long_format_no_matching_variable(loader, tmp_path):
    path = _write(tmp_path, "long2.csv",
                  "time,variable,value\n2024-01-01,precipitation,10.0\n")
    with pytest.raises(ValueError, match="no rows with variable"):
        loader.load({"type": "csv", "path": path, "variable": "snow"})


def test_read_long_format_missing_variable_column(loader, tmp_path):
    """Declares variable= but CSV lacks 'variable' column -> ValueError."""
    path = _write(tmp_path, "no_var_col.csv", "time,value\n2024-01-01,1.0\n")
    with pytest.raises(ValueError, match="has no 'variable' column"):
        loader.load({"type": "csv", "path": path, "variable": "precipitation"})


def test_read_long_format_custom_time_format(loader, tmp_path):
    """Non-standard time format that pandas cannot infer; requires explicit time_format."""
    csv = ("time,value\n"
           "01Jan2024,5.0\n"
           "02Jan2024,6.0\n")
    path = _write(tmp_path, "custom_fmt.csv", csv)
    out = loader.load({
        "type": "csv", "path": path,
        "time_column": "time",
        "time_format": "%d%b%Y",
    })
    assert out == {datetime(2024, 1, 1): 5.0, datetime(2024, 1, 2): 6.0}


def test_read_missing_value_column(loader, tmp_path):
    path = _write(tmp_path, "nv.csv", "time,val\n2024-01-01,1.0\n")
    with pytest.raises(ValueError, match="value_column='value'"):
        loader.load({"type": "csv", "path": path})  # default 'value' not present


# ----------------------------- missing-file policy ---------------------------
def test_missing_file_default_raises(loader, tmp_path):
    path = str(tmp_path / "nope.csv")
    with pytest.raises(FileNotFoundError):
        loader.load({"type": "csv", "path": path})


def test_missing_constant_fill_borrows_axis(loader, tmp_path):
    path = str(tmp_path / "missing_bc.csv")
    existing = {"rainfall": {datetime(2024, 1, 1): 1.0, datetime(2024, 1, 2): 2.0}}
    spec = {"type": "csv", "path": path,
            "on_missing": {"strategy": "constant", "value": 0.0,
                           "time_axis_from": "rainfall"}}
    out = loader.load(spec, existing=existing)
    assert out == {datetime(2024, 1, 1): 0.0, datetime(2024, 1, 2): 0.0}


def test_missing_constant_without_axis_errors(loader):
    spec = {"type": "csv", "path": "/does/not/exist.csv",
            "on_missing": {"strategy": "constant", "value": 0.0}}
    with pytest.raises(ValueError, match="time_axis_from"):
        loader.load(spec, existing={})


def test_missing_constant_unknown_axis_key_errors(loader):
    spec = {"type": "csv", "path": "/does/not/exist.csv",
            "on_missing": {"strategy": "constant", "value": 0.0,
                           "time_axis_from": "rainfall"}}
    with pytest.raises(KeyError, match="not yet loaded"):
        loader.load(spec, existing={})


def test_missing_constant_defaults_value_to_zero(loader):
    """When on_missing.strategy='constant' omits value, silently falls back to 0.0 (source uses .get('value', 0.0))."""
    path = str("/does/not/exist.csv")
    existing = {"ref": {datetime(2024, 1, 1): 1.0}}
    spec = {"type": "csv", "path": path,
            "on_missing": {"strategy": "constant",
                           "time_axis_from": "ref"}}
    out = loader.load(spec, existing=existing)
    assert out == {datetime(2024, 1, 1): 0.0}


def test_missing_unknown_strategy_errors(loader):
    spec = {"type": "csv", "path": "/does/not/exist.csv",
            "on_missing": {"strategy": "interpolate"}}
    with pytest.raises(ValueError, match="Unknown on_missing.strategy"):
        loader.load(spec, existing={})