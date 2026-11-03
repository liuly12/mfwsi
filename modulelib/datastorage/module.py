# -*- coding: utf-8 -*-
from __future__ import annotations
# Auto-generated module code for: DataStorage

from mfwsi.utils.config_tools import deep_merge_configs
from mfwsi.utils.deferred_expression import DeferredExpr
import mfwsi.utils.constants as constants
from mfwsi.structure.module import Module as Module
from datetime import datetime as datetime

class DataStorage(Module):
    """Auto-generated module: DataStorage"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # --- PARAMETERS ---
        self.timeseries_data = kwargs.get('timeseries_data', {})
        self.constant_data = kwargs.get('constant_data', {})
        self._attr_types['parameters'].extend(['timeseries_data', 'constant_data'])

        # --- Register Behaviours ---
        for name in ['initialise_data_attrs', 'transform_fmt']:
            if name not in self._behaviours['initialisation_behaviours']:
                self._behaviours['initialisation_behaviours'].append(name)
        for name in ['update_data']:
            if name not in self._behaviours['running_behaviours']:
                self._behaviours['running_behaviours'].append(name)
        for name in ['to_datetime']:
            if name not in self._behaviours['auxiliary_behaviours']:
                self._behaviours['auxiliary_behaviours'].append(name)

        if hasattr(self, '_auto_resolve'):
            self._auto_resolve()

    # --- INITIALISATION_BEHAVIOURS ---
    def initialise_data_attrs(self):
        """Dynamically create attributes from the data dictionary names."""
        for data_type in ['timeseries_data', 'constant_data']:
            data_storage = getattr(self, data_type)
            for data_name, data in data_storage.items():
                if data_type == 'timeseries_data':
                    # Initialize time series data to None, to be updated later
                    setattr(self, data_name, None)
                else:
                    # Initialize constant data to its value
                    setattr(self, data_name, data)
                # Note: The base Module class uses 'state_vars' instead of 'states'
                self._attr_types['state_vars'].append(data_name)

    def transform_fmt(self):
        """Initialisation behaviour: Convert string keys in timeseries_data to datetime."""
        for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
            time_trans = self.to_datetime(list(timeseries_data_values.keys()))
            self.timeseries_data[timeseries_data_name] = dict(zip(time_trans, timeseries_data_values.values()))

    # --- RUNNING_BEHAVIOURS ---
    def update_data(self):
        """Running behaviour: Update state attributes based on current simulation time."""
        for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
            if self.t in timeseries_data_values:
                setattr(self, timeseries_data_name, timeseries_data_values.get(self.t))
            else:
                raise KeyError(f"Data '{timeseries_data_name}' does not contain value for time {self.t}.")

    # --- AUXILIARY_BEHAVIOURS ---
    def to_datetime(self, time_vals: List):
        """Auxiliary behaviour: Convert various time formats to datetime objects."""
        time_trans = []
        for time_val in time_vals:
            if isinstance(time_val, datetime):
                time_trans.append(time_val)
            elif isinstance(time_val, str):
                SUCCEEDED_TRANS = False
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d"):
                    try:
                        time_trans.append(datetime.strptime(time_val, fmt))
                        SUCCEEDED_TRANS = True
                        break
                    except ValueError:
                        continue
                if not SUCCEEDED_TRANS:
                    raise ValueError(f"Unrecognized string time format: {time_val}")
            elif isinstance(time_val, (int, float)):
                time_trans.append(datetime.fromtimestamp(time_val))
            else:
                raise TypeError(f"Unrecognized time format type: {type(time_val)}")
        return time_trans
