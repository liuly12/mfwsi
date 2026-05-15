# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

def print_instance_attributes(obj):
    """打印实例所有属性和值"""
    for attr in dir(obj):
        # 过滤魔术方法
        if not attr.startswith('__'):  
            value = getattr(obj, attr)
            print(f"{attr}: {value}")
# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate
from lib.states.datastorage import DataStorage
from lib.states.perviousland import PerviousLand
from lib.states.rivermuskingum import RiverMuskingum

# %%
####################################
# Node
####################################
from core.nodebuilder import NodeBuilder
nodebuilder = NodeBuilder()
## perviousland node 
# state config
config = {'name': 'perviousland',
          't': 0,
          'delta_t' : 86400,
          'soil_water': {'depth': 1,
                         'area': 35000000,
                         'field_capacity': .23,
                         'wilting_point': .12,
                         'storage': {'volume': .35 * 35000000}},
          'subsurface_runoff_routing_tank': {'residence_time': 40},
          'surface_runoff_coefficient': 0.6,
          'percolation_coefficient': 0
          }
perviousland = PerviousLand(**config)
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def generate_rainfall_waterparcel(attr_records, auxiliary_attrs):
    rainfall = auxiliary_attrs['soil_water'].storage
    rainfall.empty()
    rainfall.volume = list(attr_records.values())[-1]['rainfall'] / 1e3 * auxiliary_attrs['soil_water'].depth * auxiliary_attrs['soil_water'].area
    return rainfall
requests.append(RequestTemplate(
                request_name = 'enquire_rainfall',
                request_type = 'input_enquire',
                self_attr = 'rainfall',
                to_node_type = 'DataStorage',
                to_node_spec = ('rainfall',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = generate_rainfall_waterparcel, # records -> IO_attr
                auxiliary_attrs = ['soil_water']
                ))
def generate_reference_et_waterparcel(attr_records, auxiliary_attrs):
    reference_et = auxiliary_attrs['soil_water'].storage
    reference_et.empty()
    reference_et.volume = list(attr_records.values())[-1]['reference_et'] / 1e3 * auxiliary_attrs['soil_water'].depth * auxiliary_attrs['soil_water'].area
    return reference_et
requests.append(RequestTemplate(
                request_name = 'enquire_reference_et',
                request_type = 'input_enquire',
                self_attr = 'reference_et',
                to_node_type = 'DataStorage',
                to_node_spec = ('reference_et',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = generate_reference_et_waterparcel, # records -> IO_attr
                auxiliary_attrs = ['soil_water']
                ))
requests.append(RequestTemplate(
                request_name = 'send_surface_runoffs',
                request_type = 'output_order',
                self_attr = 'surface_runoff',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_subsurface_runoffs',
                request_type = 'output_order',
                self_attr = 'subsurface_runoff',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
# build node
PerviousLandNode = nodebuilder._generate_node_class(PerviousLand, iotemplate)
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{('surface_runoff', 'volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              ('subsurface_runoff', 'volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
perviousland = PerviousLandNode(init_config)

## datastorage node 
# read input data
import pandas as pd
df = pd.read_csv('1822-land-inputs.csv.gz')
df.value = df.value * 1e3
df.time = pd.to_datetime(df.time)
rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
reference_et = df.groupby('variable').get_group('et0').set_index('time')['value']
reference_et *= 0.8
reference_et = reference_et.to_dict()

config = {'name': 'datastorage',
          't': 0,
          'delta_t' : 86400,
          'timeseries_data': {'rainfall': rainfall,
                              'reference_et': reference_et
                              },
          }
# iomanager
iotemplate = IOTemplate()
# build node
DataStorageNode = nodebuilder._generate_node_class(DataStorage, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{}}
datastorage = DataStorageNode(init_config)

## river node
config = {'name': 'river',
          't': 0,
          'delta_t' : 86400,
          'length' : 20000 # [m]
          }
# iomanager
iotemplate = IOTemplate()
handlers = []
def general_handler(input_attr, request, auxiliary_attrs=None):
    input_attr.mix(request.info)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'general_handler',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = general_handler,
                                    module_dependencies = {'WaterParcel': {'module_path': 'lib.states.waterparcel',
                                                                            'module_class': 'WaterParcel',
                                                                            'init_params': {}}}
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
# build node
RiverNode = nodebuilder._generate_node_class(RiverMuskingum, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{('outflow', 'volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc = Arc(from_node = perviousland, to_node = datastorage)
arc1 = Arc(from_node = perviousland, to_node = river)

# %%
####################################### model
from core.model import Model

model = Model(name = 'rivermuskingum')
model.add_nodes([perviousland, datastorage, river])
model.add_arcs([arc, arc1])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['datastorage', 'perviousland', 'river'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
fig, axs = plt.subplots(2, 1)
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

result = results.groupby('node').get_group('river')['value'] / 86400
result.plot(ax = axs[0], c = 'r')
# result = results.groupby('node').get_group('perviousland').groupby('variable').get_group('surface_runoff.volume')['value'] / 86400
# result.plot(ax = axs[0])
# result = results.groupby('node').get_group('perviousland').groupby('variable').get_group('subsurface_runoff.volume')['value'] / 86400
# result.plot(ax = axs[0])

# df.groupby('variable').get_group('precipitation').set_index('time')['value'].plot(ax = axs[1])
# df.groupby('variable').get_group('et0').set_index('time')['value'].plot(ax = axs[1])

df = pd.read_parquet('validation_flows.gzip', engine='fastparquet')
df = df.groupby('nrfa-id').get_group('38026')[['time', 'obs_flow']]
df.plot.scatter(x = 'time', y = 'obs_flow', ax = axs[0], zorder = 0)
