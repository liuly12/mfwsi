# -*- coding: utf-8 -*-
"""
Tutorial: Creating a DataStorage Module using the new Design architecture.
"""
from datetime import datetime
from typing import List

# Import the newly refactored design components
from mfwsi.design import ModuleTemplate, ModuleBuilder

# =========================================================================
# 1. Define the Module Template
# =========================================================================
# Note: Base class is now 'Module' instead of 'State'
template = ModuleTemplate(class_name='DataStorage', base_class='Module')

# Add parameters (they will be instantiated with defaults)
template.add_attr(
    attr_name='timeseries_data', 
    attr_type='parameters', 
    attr_value={}, 
    attr_unit='-', 
    attr_doc='Time-varying data'
)
template.add_attr(
    attr_name='constant_data', 
    attr_type='parameters', 
    attr_value={}, 
    attr_unit='-', 
    attr_doc='Constant data'
)

# =========================================================================
# 2. Define Behaviours
# =========================================================================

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

def transform_fmt(self):
    """Initialisation behaviour: Convert string keys in timeseries_data to datetime."""
    for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
        time_trans = self.to_datetime(list(timeseries_data_values.keys()))
        self.timeseries_data[timeseries_data_name] = dict(zip(time_trans, timeseries_data_values.values()))

def update_data(self):
    """Running behaviour: Update state attributes based on current simulation time."""
    for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
        if self.t in timeseries_data_values:
            setattr(self, timeseries_data_name, timeseries_data_values.get(self.t))
        else:
            raise KeyError(f"Data '{timeseries_data_name}' does not contain value for time {self.t}.")

# =========================================================================
# 3. Register Behaviours and Dependencies
# =========================================================================

template.add_behaviours(behaviour_type='initialisation_behaviours', behaviours=[initialise_data_attrs, transform_fmt])
template.add_behaviours(behaviour_type='running_behaviours', behaviours=[update_data])
template.add_behaviours(behaviour_type='auxiliary_behaviours', behaviours=[to_datetime])

# Register the datetime dependency (generates: from datetime import datetime as datetime)
template.dep_manager.register('datetime', 'datetime', 'datetime')

# =========================================================================
# 4. Build the Module
# =========================================================================
# This will automatically generate modulelib/datastorage/module.py and load it
print("Building DataStorage module...")
DataStorage = ModuleBuilder.build(template, is_temp=False)

# =========================================================================
# 5. Instantiate and Test
# =========================================================================
config = {
    'name': 'datastorage',
    # New rule: 't' must be a datetime object. We start at 00:00:00.
    't': datetime(2024, 5, 20, 0, 0, 0),
    'delta_t': 1, # Timestep in seconds
    'timeseries_data': {
        'temperature': {
            '2024-05-20 00:00:00': 20, 
            '2024-05-20 00:00:01': 21,
            '2024-05-20 00:00:02': 22,
            '2024-05-20 00:00:03': 23, 
            '2024-05-20 00:00:04': 24,
            '2024-05-20 00:00:05': 25,
        }
    },
    'constant_data': {
        'latitude': 51,
    }
}

# Instantiate
datastorage = DataStorage(**config)

# IMPORTANT: Since initialisation_behaviours are not automatically executed in __init__,
# we must call them manually here to set up the dynamic attributes and transform time formats.
datastorage.initialise_data_attrs()
datastorage.transform_fmt()

# Test the 'update_data' running behaviour
# We manually advance the time to the 4th second
target_time = datetime(2024, 5, 20, 0, 0, 4)
datastorage.t = target_time

# Run the behaviour
datastorage.update_data()

# Print results
print("\n--- Test Results ---")
print(f"Time: {datastorage.t}")
print(f"Temperature (should be 24): {datastorage.temperature}")
print(f"Latitude (constant, should be 51): {datastorage.latitude}")
print(f"State Vars: {datastorage._attr_types['state_vars']}")

# Expected output:
# Temperature (should be 24): 24
# Latitude (constant, should be 51): 51