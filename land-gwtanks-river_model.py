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
## ruralhydro node 
# state config
percolation_coefficient = 0.6
lu_config1 = {'_class': 'PerviousLand',
              'name': 'beet',
              'area': 997224.690102286,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 199444.93802045722},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (60, 90), 'development': (91, 135), 'mature': (136, 227), 'havest': (228, 244)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.05, 'mature': 0.95},
               'et_depletion_factor': 0.5,
               'rooting_depth': 0.8
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config2 = {'_class': 'PerviousLand',
              'name': 'field_beans',
              'area': 2000817.4555156038,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 300122.6183273406},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (121, 135), 'development': (136, 161), 'mature': (162, 206), 'havest': (207, 222)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.15, 'mature': 1.1},
               'et_depletion_factor': 0.5,
               'rooting_depth': 0.6
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config3 = {'_class': 'PerviousLand',
              'name': 'oilseed_rape',
              'area': 2131657.175664785,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 666142.8673952452},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (258, 305), 'development': (306, 60), 'mature': (61, 166), 'havest': (167, 227)},
               'max_crop_factors_per_stage': {'initial': 0.35, 'development': 1.075, 'mature': 0.35},
               'et_depletion_factor': 0.6,
               'rooting_depth': 1.25
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config4 = {'_class': 'PerviousLand',
              'name': 'peas',
              'area': 1235758.8036161815,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 247151.7607232363},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (121, 135), 'development': (136, 161), 'mature': (162, 196), 'havest': (197, 213)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.15, 'mature': 1.1},
               'et_depletion_factor': 0.35,
               'rooting_depth': 0.8
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config5 = {'_class': 'PerviousLand',
              'name': 'potatoes',
              'area': 692727.8163578887,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 86590.9770447361},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (91, 121), 'development': (122, 152), 'mature': (153, 201), 'havest': (202, 232)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.15, 'mature': 0.75},
               'et_depletion_factor': 0.35,
               'rooting_depth': 0.5
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config6 = {'_class': 'PerviousLand',
              'name': 'spring_barley',
              'area': 622246.6269348635,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 194452.07091714485},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (32, 79), 'development': (80, 105), 'mature': (106, 166), 'havest': (167, 244)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.25},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config7 = {'_class': 'PerviousLand',
              'name': 'spring_barley',
              'area': 336080.4968304998,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 105025.15525953118},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (74, 121), 'development': (122, 166), 'mature': (167, 196), 'havest': (197, 274)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.325},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config8 = {'_class': 'PerviousLand',
              'name': 'winter_barley',
              'area': 1876428.0940235157,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 586383.7793823486},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (258, 309), 'development': (310, 36), 'mature': (37, 105), 'havest': (106, 152)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.25},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config9 = {'_class': 'PerviousLand',
              'name': 'winter_oats',
              'area': 1073397.798854192,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 335436.812141935},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (244, 288), 'development': (289, 15), 'mature': (16, 74), 'havest': (75, 152)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.25},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config10 = {'_class': 'PerviousLand',
              'name': 'winter_wheat',
              'area': 20138552.271684416,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 8307152.812069821},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (274, 335), 'development': (336, 74), 'mature': (75, 182), 'havest': (183, 244)},
               'max_crop_factors_per_stage': {'initial': 0.7, 'development': 1.15, 'mature': 0.325},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.65
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config11 = {'_class': 'PerviousLand',
              'name': 'other_crops',
              'area': 799690.5121086964,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 217058.85328664587},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (91, 121), 'development': (122, 152), 'mature': (153, 201), 'havest': (202, 232)},
               'max_crop_factors_per_stage': {'initial': 0.464, 'development': 1.095, 'mature': 0.573},
               'et_depletion_factor': 0.51,
               'rooting_depth': 1.0857142857142843
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config12 = {'_class': 'PerviousLand',
              'name': 'grassland',
              'area': 13941059.69083388,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 2499481.605820379},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (1, 2), 'development': (3, 5), 'mature': (6, 363), 'havest': (364, 366)},
               'max_crop_factors_per_stage': {'initial': 0.9, 'development': 0.95, 'mature': 0.95},
               'et_depletion_factor': 0.4,
               'rooting_depth': 0.75
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }
lu_config13 = {'_class': 'PerviousLand',
              'name': 'woodland',
              'area': 4974253.930652777,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 2176236.09466059},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (1, 4), 'development': (5, 135), 'mature': (136, 288), 'havest': (289, 366)},
               'max_crop_factors_per_stage': {'initial': 0.15, 'development': 0.9, 'mature': 0.15},
               'et_depletion_factor': 0.75,
               'rooting_depth': 1.75
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }

config = {'name': 'ruralhydro',
          't': 0,
          'delta_t' : 86400,
          'landunits': [lu_config1, lu_config2, lu_config3, lu_config4, lu_config5, lu_config6, lu_config7, lu_config8, lu_config9, lu_config10, lu_config11, lu_config12, lu_config13],
          'surface_runoff_routing_tank': {'residence_time': 2},
          'subsurface_runoff_routing_tank': {'residence_time': 20},
          }
# from lib.nodes.ruralhydro.ruralhydro import RuralHydro
# ruralhydro = RuralHydro(**config)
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
                auxiliary_attrs = []
                ))
requests.append(RequestTemplate(
                request_name = 'enquire_reference_et',
                request_type = 'input_enquire',
                self_attr = 'reference_et',
                to_node_type = 'DataStorage',
                to_node_spec = ('reference_et',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = []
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
def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'recharge': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_percolation',
                request_type = 'output_order',
                self_attr = 'percolation',
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('recharge', 'handle_recharge'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = add_self_name, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# build node
RuralHydroNode = nodebuilder.build_class_from_folder('lib/nodes/ruralhydro')
# RuralHydroNode = nodebuilder._generate_node_class(ruralhydro, iotemplate)
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'surface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'subsurface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'percolation.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
ruralhydro = RuralHydroNode(init_config)
## gwtank node 
# state config
config = {'name': 'gw1',
          't': 0,
          'delta_t' : 86400,
          'head' : 10,
          'area' : 21000000,
          'z_surface' : 20,
          's' : 0.3,
          'external_conductance' : {'gw2': 0.1 * 2000,
                                    'river' : 0.1 * 2000}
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
def handle_recharge(input_attr, request, auxiliary_attrs):
    input_attr[request.info['name']] = request.info['recharge']
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_recharge',
                                    handler_type = 'input_reception',
                                    self_attr = 'recharge',
                                    from_node_type = 'RuralHydro',
                                    accepted_info_type = 'dict',
                                    handler = handle_recharge,
                                    )
handlers.append(handler_template)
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
          'area' : 21000000,
          'z_surface' : 20,
          's' : 0.3,
          'external_conductance' : {'gw1': 0.1 * 2000}
          }
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'external_inflows["gw1"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'external_outflows["gw1"].volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'head': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
gw2 = GroundwaterTankNode(init_config)


## datastorage node 
# read input data
import pandas as pd
df = pd.read_csv('1822-land-inputs.csv.gz')
df.value = df.value * 1e3
df.time = pd.to_datetime(df.time)
rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
reference_et = df.groupby('variable').get_group('et0').set_index('time')['value']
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
init_config = {'node_init_config': {'x': 2, 'y': 3}, 
               'state_init_config': config,
               'save_config':{}}
datastorage = DataStorageNode(init_config)

## river node
config = {'name': 'river',
          't': 0,
          'delta_t' : 86400,
          'length' : 4500, # [m]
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
handlers.append(handler_template)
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
arc0 = Arc(from_node = ruralhydro, to_node = gw1)
arc1 = Arc(from_node = gw1, to_node = gw2)
arc2 = Arc(from_node = gw2, to_node = gw1)
arc3 = Arc(from_node = gw1, to_node = river)
arc4 = Arc(from_node = river, to_node = gw1)
arc5 = Arc(from_node = ruralhydro, to_node = river)
arc6 = Arc(from_node = ruralhydro, to_node = datastorage)

# %%
####################################### model
from core.model import Model

model = Model(name = 'gwtests')
model.add_nodes([datastorage, ruralhydro, gw1, gw2, river])
model.add_arcs([arc0, arc1, arc2, arc3, arc4, arc5, arc6])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['datastorage', 'ruralhydro', 'gw1', 'gw2', 'river'])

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

fig, ax = plt.subplots(1, 1)
result = results.groupby('node').get_group('river').groupby('variable').get_group('outflow.volume')['value']
result.plot(ax = ax, c = 'r', label = 'outflow')
result1 = results.groupby('node').get_group('gw1').groupby('variable').get_group('external_outflows["river"].volume')['value']
result1.plot(ax = ax, c = 'b', label = 'baseflow')
ax.legend()
ax.set_ylim([0, 4000])

