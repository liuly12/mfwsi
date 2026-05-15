# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate
# %%
####################################
# Node
####################################
from core.factory import NodeBuilder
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
          'subsurface_runoff_routing_tank': {'residence_time': 20},
          'surface_runoff_coefficient': 0.6,
          'percolation_coefficient': 0
          }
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
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_subsurface_runoffs',
                request_type = 'output_order',
                self_attr = 'subsurface_runoff',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/perviousland/iomanager_template.yaml')

# build node
PerviousLandNode = nodebuilder.build_class_from_folder('lib/nodes/perviousland')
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

df = pd.read_parquet('validation_flows.gzip', engine='fastparquet')
flow = df.groupby('nrfa-id').get_group('38026')[['time', 'obs_flow']].set_index('time')['obs_flow']
# 生成从现有最早时间到 2020-01-01 的完整时间索引
new_index = pd.date_range(start=flow.index.min(), end='2020-12-31', freq='D')
flow = flow.reindex(new_index)
flow = flow.astype(object).where(pd.notna(flow), None).to_dict()

config = {'name': 'datastorage',
          't': 0,
          'delta_t' : 86400,
          'timeseries_data': {'rainfall': rainfall,
                              'reference_et': reference_et,
                              'flow': flow
                              },
          }
# iomanager
iotemplate = IOTemplate()
iotemplate.save_to_yaml('lib/nodes/datastorage/iomanager_template.yaml')
# build node
DataStorageNode = nodebuilder.build_class_from_folder('lib/nodes/datastorage')
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{}}
datastorage = DataStorageNode(init_config)

## river node
config = {'name': 'river',
          't': 0,
          'delta_t' : 86400,
          }
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'lstm_correct_flow',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'ResidualLSTM',
                to_node_spec = ('flow_sim', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def general_handler(input_attr, request, auxiliary_attrs):
    receive_volume_capacity = max(0, auxiliary_attrs['capacity'] - auxiliary_attrs['storage'].volume - input_attr.volume)
    to_be_received = min(request.info.volume, receive_volume_capacity)
    to_be_received = request.info.remove_proportion(to_be_received)
    input_attr.mix(to_be_received)
    request.feedback = request.info
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'general_handler',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = general_handler,
                                    auxiliary_attrs = ['storage', 'capacity'],
                                    )
handler_template.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/routingtank/iomanager_template.yaml')
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/routingtank')
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{('outflow', 'volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river = RiverNode(init_config)

## lstm node
from core.factory import NodeBuilder
from lib.nodes.residuallstm import ResidualLSTM
config = {'name': 'lstm',
          't': 0,
          'delta_t' : 86400,
          'var_config' : {
                          'flow_sim': {'type': 'simulated', 'default': 0.0},
                          'flow_obs': {'type': 'observed',  'default': None},
                          'rainfall': {'type': 'auxiliary', 'default': 0.0},
          }
          }
# lstm = ResidualLSTM(**config)
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
requests.append(RequestTemplate(
                request_name = 'enquire_rainfall',
                request_type = 'input_enquire',
                self_attr = 'rainfall',
                to_node_type = 'DataStorage',
                to_node_spec = ('rainfall',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'enquire_flow_obs',
                request_type = 'input_enquire',
                self_attr = 'flow_obs',
                to_node_type = 'DataStorage',
                to_node_spec = ('flow',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def handler_waterparcel(input_attr, request, auxiliary_attrs):
    input_attr = request.info.volume / constants.D_TO_S
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handler_waterparcel',
                                    handler_type = 'input_reception',
                                    self_attr = 'flow_sim',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = handler_waterparcel
                                    )
handler_template.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
# iotemplate.save_to_yaml('lib/nodes/residuallstm/iomanager_template.yaml')
# build node
# ResidualLSTMNode = nodebuilder.build_class_from_folder('lib/nodes/routingtank')
LSTMNode = NodeBuilder._generate_node_class(ResidualLSTM, iotemplate)
init_config = {'node_init_config': {'x': 3, 'y': 1}, 
               'state_init_config': config,
               'save_config':{('flow_corrected', ): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
lstm = LSTMNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc = Arc(from_node = perviousland, to_node = datastorage)
arc1 = Arc(from_node = perviousland, to_node = river)
arc2 = Arc(from_node = river, to_node = lstm)
arc3 = Arc(from_node = lstm, to_node = datastorage)
# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([perviousland, datastorage, river, lstm])
model.add_arcs([arc, arc1, arc2, arc3])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['datastorage', 'perviousland', 'river', 'lstm'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
fig, ax = plt.subplots()
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

result = results.groupby('node').get_group('river')['value'] / 86400
result.plot(ax = ax, c = 'r')
result = results.groupby('node').get_group('lstm')['value']
result.plot(ax = ax, c = 'green')

df = pd.read_parquet('validation_flows.gzip', engine='fastparquet')
df = df.groupby('nrfa-id').get_group('38026')[['time', 'obs_flow']]
df.plot.scatter(x = 'time', y = 'obs_flow', ax = ax, zorder = 0)
