# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate

####################################
# Node
####################################
from core.factory.nodebuilder import NodeBuilder
nodebuilder = NodeBuilder()
## perviousland node 
# state config
config = {'name': 'gw1',
          't': 0,
          'delta_t' : 86400,
          'head' : 10,
          'area' : 100,
          'z_surface' : 20,
          's' : 0.3,
          'external_conductance' : {'gw2': 0.1,
                                    'river' : 0.1}
          }
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def collect_gw_heads(attr_records, auxiliary_attrs):
    name = list(attr_records.values())[-1]['_name']
    head = list(attr_records.values())[-1]['head']
    auxiliary_attrs['external_heads']['gw'][name] = head
    return auxiliary_attrs['external_heads']
requests.append(RequestTemplate(
                request_name = 'enquire_gw_head',
                request_type = 'input_enquire',
                self_attr = 'external_heads', # 需要默认添加至auxiliary_attrs
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('_name', 'head'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = collect_gw_heads, # records -> IO_attr
                auxiliary_attrs = ['external_heads']
                ))
def collect_river_heads(attr_records, auxiliary_attrs):
    name = list(attr_records.values())[-1]['_name']
    depth = list(attr_records.values())[-1]['depth']
    datum = list(attr_records.values())[-1]['datum']
    auxiliary_attrs['external_heads']['other'][name] = depth + datum
    return auxiliary_attrs['external_heads']
requests.append(RequestTemplate(
                request_name = 'enquire_river_head',
                request_type = 'input_enquire',
                self_attr = 'external_heads', # 需要默认添加至auxiliary_attrs
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('_name', 'depth', 'datum'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = collect_river_heads, # records -> IO_attr
                auxiliary_attrs = ['external_heads']
                ))
requests.append(RequestTemplate(
                request_name = 'send_river_seepage_demands',
                request_type = 'output_order',
                self_attr = 'external_inflow_demands',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('attempted_seepage', 'handle_gwtank_seepage_demand'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_river_baseflow',
                request_type = 'output_order',
                self_attr = 'external_outflows',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_gwtank_baseflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'external_outflows': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_gw_external_flows',
                request_type = 'output_order',
                self_attr = 'external_outflows',
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('external_inflows', 'handle_lateral_flow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = add_self_name, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
iotemplate.add_request_templates(requests)
handlers = []
def handle_lateral_flow(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    input_attr[request.info['name']] = request.info['external_outflows'][self_name]
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_lateral_flow',
                                    handler_type = 'input_reception',
                                    self_attr = 'external_inflows',
                                    from_node_type = 'GroundwaterTank',
                                    accepted_info_type = 'dict',
                                    handler = handle_lateral_flow,
                                    auxiliary_attrs = ['_name']
                                    )
handlers.append(handler_template)
def handle_river_leakage(input_attr, request, auxiliary_attrs):
    input_attr[request.info['name']] = request.info['seepage_loss']
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_seepage',
                                    handler_type = 'input_reception',
                                    self_attr = 'external_inflows',
                                    from_node_type = 'RiverMuskingum',
                                    accepted_info_type = 'dict',
                                    handler = handle_river_leakage,
                                    auxiliary_attrs = ['_name']
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/groundwatertank/iomanager_template.yaml')
# build node
GroundwaterTankNode = nodebuilder.build_class_from_folder('lib/nodes/groundwatertank')
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'external_inflows["gw2"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'external_outflows["gw2"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'external_outflows["river"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'head': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
gw1 = GroundwaterTankNode(init_config)

config = {'name': 'gw2',
          't': 0,
          'delta_t' : 86400,
          'head' : 5,
          'area' : 100,
          'z_surface' : 20,
          's' : 0.3,
          'external_conductance' : {'gw1': 0.1}
          }
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'external_inflows["gw1"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'external_outflows["gw1"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'head': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
gw2 = GroundwaterTankNode(init_config)


# ## datastorage node 
# # read input data
# import pandas as pd
# df = pd.read_csv('1822-land-inputs.csv.gz')
# df.value = df.value * 1e3
# df.time = pd.to_datetime(df.time)
# rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
# reference_et = df.groupby('variable').get_group('et0').set_index('time')['value']
# reference_et *= 0.8
# reference_et = reference_et.to_dict()

# config = {'name': 'datastorage',
#           't': 0,
#           'delta_t' : 86400,
#           'timeseries_data': {'rainfall': rainfall,
#                               'reference_et': reference_et
#                               },
#           }
# # iomanager
# iotemplate = IOTemplate()
# # build node
# DataStorageNode = nodebuilder._generate_node_class(DataStorage, iotemplate)
# init_config = {'node_init_config': {'x': 2, 'y': 2}, 
#                'state_init_config': config,
#                'save_config':{}}
# datastorage = DataStorageNode(init_config)

## river node
config = {'name': 'river',
          't': 0,
          'delta_t' : 86400,
          'length' : 100, # [m]
          'datum' : 5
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
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                    )
def handle_gwtank_baseflow(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    baseflow = request.info[self_name]
    input_attr.mix(baseflow)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_gwtank_baseflow',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'GroundwaterTank',
                                    accepted_info_type = 'dict',
                                    handler = handle_gwtank_baseflow,
                                    auxiliary_attrs = ['_name'],
                                    )
handlers.append(handler_template)
def handle_gwtank_seepage_demand(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    attempted_seepage = auxiliary_attrs['storage'].generate_blank_waterparcel()
    attempted_seepage.volume = request.info[self_name]
    input_attr = attempted_seepage
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_gwtank_seepage_demand',
                                    handler_type = 'input_reception',
                                    self_attr = 'attempted_seepage',
                                    from_node_type = 'GroundwaterTank',
                                    accepted_info_type = 'dict',
                                    handler = handle_gwtank_seepage_demand,
                                    auxiliary_attrs = ['_name', 'storage'],
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
requests = []
def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'seepage_loss': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_river_seepage',
                request_type = 'output_order',
                self_attr = 'seepage_loss',
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('external_inflows', 'handle_seepage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = add_self_name, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name'],
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/rivermuskingum/iomanager_template.yaml')
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/rivermuskingum')
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
river = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc1 = Arc(from_node = gw1, to_node = gw2)
arc2 = Arc(from_node = gw2, to_node = gw1)
arc3 = Arc(from_node = gw1, to_node = river)
arc4 = Arc(from_node = river, to_node = gw1)

# %%
####################################### model
from core.model import Model

model = Model(name = 'gwtests')
model.add_nodes([gw1, gw2, river])
model.add_arcs([arc1, arc2, arc3, arc4])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['gw1', 'gw2', 'river'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
import pandas as pd
fig, axs = plt.subplots(2, 1)
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

result = results.groupby('node').get_group('gw1').groupby('variable').get_group('head')['value']
result.plot(ax = axs[0], c = 'r', label = 'gw1')
result = results.groupby('node').get_group('gw2').groupby('variable').get_group('head')['value']
result.plot(ax = axs[0], c = 'b', label = 'gw2')
axs[0].legend()

result1 = results.groupby('node').get_group('gw1').groupby('variable').get_group('external_outflows["gw2"].volume')['value']
result1.plot(ax = axs[1], c = 'r', label = 'gw1-2')
result1 = results.groupby('node').get_group('gw1').groupby('variable').get_group('external_outflows["river"].volume')['value']
result1.plot(ax = axs[1], c = 'b', label = 'gw1-river')
result2 = results.groupby('node').get_group('gw2').groupby('variable').get_group('external_outflows["gw1"].volume')['value']
result2.plot(ax = axs[1], c = 'r', label = 'gw2-1')
axs[1].legend()
# (result1.iloc[1:] - result2.iloc[:-1]).plot()

# result1 = results.groupby('node').get_group('gw1').groupby('variable').get_group('external_outflows["gw2"].volume')['value']
# result1.plot(ax = axs[2], c = 'r')
# result2 = results.groupby('node').get_group('gw2').groupby('variable').get_group('external_inflows["gw1"].volume')['value']
# result2.plot(ax = axs[2], c = 'b')

