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
## pyswmm node 
# state config

config = {'name': 'pyswmm_module',
          't': 0,
          'delta_t' : 300,
          'inp_file_path' : r'D:\Huawei\Independent\WatSysInt\5.0\crankbrook_pyswmm\model_1.inp',
          'routing_step': 5,
          }

# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def transform_rainfall(attr_records, auxiliary_attrs):
    # 暴雨设计分布
    hours = np.arange(24)
    coeffs = np.exp(-0.5 * ((hours - 4) / 4.0) ** 2)
    # 归一化：总和 = 24，保证日总量守恒
    coeffs = coeffs / coeffs.sum()
    hour = auxiliary_attrs['t'].hour
    coeff = coeffs[hour]
    
    rainfall = {}
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    for gage_id in gage_ids:
        rainfall[gage_id] = list(attr_records.values())[-1]['rainfall'] * coeff # [mm/day -> mm/h]
    return rainfall
request_template = RequestTemplate(
                request_name = 'enquire_rainfall',
                request_type = 'input_enquire',
                self_attr = 'rainfall',
                to_node_type = 'DataStorage',
                to_node_spec = ('rainfall',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = transform_rainfall, # records -> IO_attr
                auxiliary_attrs = ['_valid_gage_ids', 't'],
                dependencies = [('np', 'numpy')]
                )
requests.append(request_template)
requests.append(RequestTemplate(
                request_name = 'send_sewage_discharge',
                request_type = 'output_order',
                self_attr = 'total_outflow_volume',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', 'handle_pyswmm_total_outflow_volume_LPS'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))

iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/pyswmm_module/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/pyswmm_module/iomanager_template.yaml')
# build node
PySWMMNode = nodebuilder.build_class_from_folder('lib/nodes/pyswmm_module')
# RuralHydroNode = nodebuilder._generate_node_class(ruralhydro, iotemplate)
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{('total_outflow_volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
pyswmm_module = PySWMMNode(init_config)
# %%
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
iotemplate.save_to_yaml('lib/nodes/datastorage/iomanager_template.yaml')
# build node
DataStorageNode = nodebuilder.build_class_from_folder('lib/nodes/datastorage')
# DataStorageNode = nodebuilder._generate_node_class(DataStorage, iotemplate)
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
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')]
                                    )

handlers.append(handler_template)
def handle_pyswmm_total_outflow(input_attr, request, auxiliary_attrs):
    input_attr.volume += request.info / constants.M3_TO_L # [m3] 不考虑capacity
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_pyswmm_total_outflow_volume_LPS',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'PySWMM_Module',
                                    accepted_info_type = 'float',
                                    handler = handle_pyswmm_total_outflow,
                                    auxiliary_attrs = [],
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/routingtank/iomanager_template.yaml') #!!! 会直接覆盖掉？？？
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/routingtank')
# RiverNode = nodebuilder._generate_node_class(RoutingTank, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{('outflow', 'volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc2 = Arc(from_node = pyswmm_module, to_node = datastorage)
arc3 = Arc(from_node = pyswmm_module, to_node = river)

# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([pyswmm_module, datastorage, river])
model.add_arcs([arc2, 
                arc3])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-03 00:00:00', '2000-01-04 00:00:00')
# model.set_running_time_range('2000-01-01 00:00:00', '2000-01-02 00:00:00')
model.set_nodes_running_order(['datastorage'] + ['pyswmm_module'] * 288 + ['river'], draw_gantt_chart=False)

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 1)
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

result = results.groupby('node').get_group('river')['value'] / 86400
result.plot(ax = ax, c = 'r')

result = results.groupby('node').get_group('pyswmm_module')['value'] / 86400
result.plot(ax = ax, c = 'pink')

