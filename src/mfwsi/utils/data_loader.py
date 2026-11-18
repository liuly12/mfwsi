
# -*- coding: utf-8 -*-
"""DataLoader: resolve YAML '_data_source' specs into {datetime: float} dicts.

A spec is the dict nested under a ``_data_source`` marker inside a node's
business variable region (timeseries_data / constant_data). The marker itself
is consumed by ``mfwsi.utils.config_resolver``; DataLoader only ever sees the
bare ``<spec>`` and turns it into a ``{key: value}`` mapping. It is a pure leaf
reader: it does not know about the config tree and owns no cross-variable state
(the ``existing`` map is always passed in by the caller).

Supported spec fields
---------------------
type : str                   # 'csv' (extensible registry, add readers via _readers)

Wide-format CSV (time as index):
    index_column : str | int             # use this column as index (parse_dates=True)
    value_column : str = 'value'         # column to read values from

Long-format CSV (time / variable / value columns):
    time_column  : str = 'time'
    value_column : str = 'value'
    variable     : str | None            # filter rows where 'variable' == this
    time_format  : str | None            # strptime format if pandas inference fails

Transformations:
    scale        : float = 1.0           # multiply values by this factor

Missing-file policy:
    on_missing:
        strategy        : 'error' | 'constant'   # default 'error'
        value           : float                  # required for 'constant'
        time_axis_from  : str                    # borrow this variable's time axis
"""
import logging
import os
from datetime import datetime
from typing import Dict, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class DataLoader:
    """Resolve a single data-source spec into {datetime: float}.

    Stateless with respect to the config tree: it never walks anything and it
    never holds cross-variable state. ``existing`` (the map of already-loaded
    variables, used only for ``on_missing.time_axis_from``) is supplied per
    call by config_resolver.
    """

    _readers = {'csv': '_read_csv'}

    def load(
        self,
        spec: dict,
        existing: Optional[Dict[str, Dict[datetime, float]]] = None,
    ) -> Dict[datetime, float]:
        if not isinstance(spec, dict):
            raise ValueError(
                f"data source spec must be a mapping under '_data_source', "
                f"got {type(spec).__name__}."
            )
        spec = dict(spec)  # don't mutate caller
        kind = spec.pop('type', 'csv')
        if kind not in self._readers:
            raise ValueError(
                f"Unsupported data source type '{kind}'. "
                f"Available: {sorted(self._readers)}"
            )
        method = getattr(self, self._readers[kind])
        return method(spec, existing or {})

    # -----------------------------------------------------------------
    # Readers
    # -----------------------------------------------------------------
    def _read_csv(
        self,
        spec: dict,
        existing: Dict[str, Dict[datetime, float]],
    ) -> Dict[datetime, float]:
        path = spec.pop('path')

        # Missing-file handling BEFORE hitting disk
        on_missing = spec.pop('on_missing', {'strategy': 'error'})
        if not os.path.exists(path):
            strategy = on_missing.get('strategy', 'error')
            if strategy == 'error':
                raise FileNotFoundError(f"Data source file not found: {path}")
            if strategy == 'constant':
                return self._constant_fill(path, on_missing, existing)
            raise ValueError(f"Unknown on_missing.strategy '{strategy}' for '{path}'.")

        # Column layout
        index_column = spec.pop('index_column', None)
        time_column = spec.pop('time_column', 'time')
        value_column = spec.pop('value_column', 'value')
        variable = spec.pop('variable', None)
        time_format = spec.pop('time_format', None)
        scale = float(spec.pop('scale', 1.0))

        if spec:
            logger.warning(
                f"Ignoring unknown data source fields for '{path}': {sorted(spec)}"
            )

        # Read
        if index_column is not None:
            df = pd.read_csv(path, index_col=index_column, parse_dates=True)
        else:
            df = pd.read_csv(path)
            if time_format:
                df[time_column] = pd.to_datetime(df[time_column], format=time_format)
            else:
                df[time_column] = pd.to_datetime(df[time_column])
            df = df.set_index(time_column)

        if variable is not None:
            if 'variable' not in df.columns:
                raise ValueError(
                    f"Data source '{path}' declares variable='{variable}' "
                    f"but CSV has no 'variable' column. Columns: {list(df.columns)}"
                )
            df = df[df['variable'] == variable]
            if df.empty:
                raise ValueError(
                    f"Data source '{path}' has no rows with variable='{variable}'."
                )

        if value_column not in df.columns:
            raise ValueError(
                f"Data source '{path}' value_column='{value_column}' "
                f"not in columns {list(df.columns)}."
            )

        series = df[value_column]
        if scale != 1.0:
            series = series * scale
        return series.to_dict()

    # -----------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------
    @staticmethod
    def _constant_fill(
        path: str,
        on_missing: dict,
        existing: Dict[str, Dict[datetime, float]],
    ) -> Dict[datetime, float]:
        value = float(on_missing.get('value', 0.0))
        ref_key = on_missing.get('time_axis_from')
        if ref_key is None:
            raise ValueError(
                f"File '{path}' is missing and on_missing.strategy='constant' "
                f"requires 'time_axis_from' pointing to another data source."
            )
        if ref_key not in existing:
            raise KeyError(
                f"on_missing.time_axis_from='{ref_key}' not yet loaded. "
                f"Declare '{ref_key}' BEFORE this data source in the config."
            )
        logger.warning(
            f"File '{path}' not found; filling with constant {value} "
            f"on '{ref_key}' time axis ({len(existing[ref_key])} points)."
        )
        return {t: value for t in existing[ref_key]}