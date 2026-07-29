# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate
# from lib.nodes.datastorage import DataStorage
# from lib.nodes.perviousland import PerviousLand
# from lib.states.routingtank import RoutingTank

# %%
####################################
# Node
####################################
from core.factory import NodeBuilder
nodebuilder = NodeBuilder()
## ruralhydro node 
# state config
lu_config1 = {'_class': 'PerviousLand',
              'name': 'beet',
              'area': 997224.690102286,
           'soil': {'total_porosity': 0.4,
                    'field_capacity': 0.23,
                    'wilting_point': 0.12,
                    'storage': {'volume': 199444.93802045722},
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (60, 90), 'development': (91, 135), 'mature': (136, 227), 'harvest': (228, 244)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.05, 'mature': 0.95},
               'et_depletion_factor': 0.5,
               'rooting_depth': 0.8
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (121, 135), 'development': (136, 161), 'mature': (162, 206), 'harvest': (207, 222)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.15, 'mature': 1.1},
               'et_depletion_factor': 0.5,
               'rooting_depth': 0.6
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (258, 305), 'development': (306, 60), 'mature': (61, 166), 'harvest': (167, 227)},
               'max_crop_factors_per_stage': {'initial': 0.35, 'development': 1.075, 'mature': 0.35},
               'et_depletion_factor': 0.6,
               'rooting_depth': 1.25
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (121, 135), 'development': (136, 161), 'mature': (162, 196), 'harvest': (197, 213)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.15, 'mature': 1.1},
               'et_depletion_factor': 0.35,
               'rooting_depth': 0.8
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (91, 121), 'development': (122, 152), 'mature': (153, 201), 'harvest': (202, 232)},
               'max_crop_factors_per_stage': {'initial': 0.5, 'development': 1.15, 'mature': 0.75},
               'et_depletion_factor': 0.35,
               'rooting_depth': 0.5
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (32, 79), 'development': (80, 105), 'mature': (106, 166), 'harvest': (167, 244)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.25},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (74, 121), 'development': (122, 166), 'mature': (167, 196), 'harvest': (197, 274)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.325},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (258, 309), 'development': (310, 36), 'mature': (37, 105), 'harvest': (106, 152)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.25},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (244, 288), 'development': (289, 15), 'mature': (16, 74), 'harvest': (75, 152)},
               'max_crop_factors_per_stage': {'initial': 0.3, 'development': 1.15, 'mature': 0.25},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.25
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (274, 335), 'development': (336, 74), 'mature': (75, 182), 'harvest': (183, 244)},
               'max_crop_factors_per_stage': {'initial': 0.7, 'development': 1.15, 'mature': 0.325},
               'et_depletion_factor': 0.55,
               'rooting_depth': 1.65
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (91, 121), 'development': (122, 152), 'mature': (153, 201), 'harvest': (202, 232)},
               'max_crop_factors_per_stage': {'initial': 0.464, 'development': 1.095, 'mature': 0.573},
               'et_depletion_factor': 0.51,
               'rooting_depth': 1.0857142857142843
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (1, 2), 'development': (3, 5), 'mature': (6, 363), 'harvest': (364, 366)},
               'max_crop_factors_per_stage': {'initial': 0.9, 'development': 0.95, 'mature': 0.95},
               'et_depletion_factor': 0.4,
               'rooting_depth': 0.75
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
               'crop_stage_days': {'initial': (1, 4), 'development': (5, 135), 'mature': (136, 288), 'harvest': (289, 366)},
               'max_crop_factors_per_stage': {'initial': 0.15, 'development': 0.9, 'mature': 0.15},
               'et_depletion_factor': 0.75,
               'rooting_depth': 1.75
               },
           'surface_runoff_coefficient': 0.6,
           'percolation_coefficient': 0.0,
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
iotemplate.save_to_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# build node
RuralHydroNode = nodebuilder.build_class_from_folder('lib/nodes/ruralhydro')
# RuralHydroNode = nodebuilder._generate_node_class(ruralhydro, iotemplate)
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{('surface_runoff.volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              ('subsurface_runoff.volume'): ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
ruralhydro = RuralHydroNode(init_config)
# %%
config = {'name': 'urbanhydro',
          't': 0,
          'delta_t' : 86400,
          'combined_fraction': 1,
          'imperviousland': {'area': 2473801.6460062247, 'depression_storage_depth': 0.001},
          'households': {
              'population': 50000,  # 服务人口
          },
          # ===== Combined Sewer =====
          'combined_sewer': {
              'total_storage_capacity': 5000,  # m³
              'max_outflow_rate': 43200,  # m³/day
          },
          # ===== Storm Sewer（分流制雨水管）=====
          'storm_sewer': {
              'total_storage_capacity': 3000,  # m³
              'max_outflow_rate': 86400,  # m³/day（雨水管排放能力大）
          },
          # ===== Sanitary Sewer（分流制污水管）=====
          'sanitary_sewer': {
              'total_storage_capacity': 1000,  # m³（仅污水，容量小）
              'max_outflow_rate': 43200,  # m³/day（受 WWTP 限制）
          },
          }
# from lib.nodes.urbanhydro.urbanhydro import UrbanHydro
# urbanhydro = UrbanHydro(**config)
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
                request_name = 'send_storm_discharge',
                request_type = 'output_order',
                self_attr = 'storm_discharge',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_cso_overflow',
                request_type = 'output_order',
                self_attr = 'cso_overflow',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_sewage_to_wwtp',
                request_type = 'output_order',
                self_attr = 'sewage_to_wwtp',
                to_node_type = 'WWTP',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/urbanhydro/iomanager_template.yaml')
# build node
UrbanHydroNode = nodebuilder.build_class_from_folder('lib/nodes/urbanhydro')
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'sewage_to_wwtp.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'storm_discharge.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'cso_overflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
urbanhydro = UrbanHydroNode(init_config)

config = {'name': 'wwtp',
          't': 0,
          'delta_t' : 86400,
          # ===== WWTP =====
          'treatment_capacity': 43200,  # m³/day
          'storm_tank_capacity': 10000,  # m³ 调节池
          }
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'send_treated_effluent',
                request_type = 'output_order',
                self_attr = 'treated_effluent',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_bypass',
                request_type = 'output_order',
                self_attr = 'bypass',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def general_handler(input_attr, request, auxiliary_attrs):
    input_attr.mix(request.info)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'general_handler',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = general_handler,
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')]
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/wwtp/iomanager_template.yaml')
# build node
WWTPNode = nodebuilder.build_class_from_folder('lib/nodes/wwtp')
# RiverNode = nodebuilder._generate_node_class(RoutingTank, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'treated_effluent.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'bypass.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
wwtp = WWTPNode(init_config)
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
# handler_template.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/routingtank/iomanager_template.yaml')
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/routingtank')
# RiverNode = nodebuilder._generate_node_class(RoutingTank, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc = Arc(from_node = ruralhydro, to_node = datastorage)
arc1 = Arc(from_node = ruralhydro, to_node = river)
arc2 = Arc(from_node = urbanhydro, to_node = datastorage)
arc3 = Arc(from_node = urbanhydro, to_node = river)
arc4 = Arc(from_node = urbanhydro, to_node = wwtp)
arc5 = Arc(from_node = wwtp, to_node = river)
# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([ruralhydro, urbanhydro, datastorage, river, wwtp])
model.add_arcs([arc, arc1, arc2, arc3, arc4, arc5])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['datastorage', 'ruralhydro', 'urbanhydro', 'wwtp', 'river'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 1)
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

result = results.groupby('node').get_group('river')['value'] / 86400
result.plot(ax = ax, c = 'r')

df = pd.read_parquet('validation_flows.gzip', engine='fastparquet')
df = df.groupby('nrfa-id').get_group('38026')[['time', 'obs_flow']]
df.plot.scatter(x = 'time', y = 'obs_flow', ax = ax, zorder = 0)
# 计算NSE
merged = pd.DataFrame({
    'obs': df.set_index('time')['obs_flow'],
    'sim': result
}).dropna()

obs, sim = merged['obs'], merged['sim']
nse = 1 - ((obs - sim)**2).sum() / ((obs - obs.mean())**2).sum()
print(f"NSE = {nse:.4f}")


fig, ax = plt.subplots(1, 1)
result = results.groupby('node').get_group('urbanhydro').groupby('variable').get_group('sewage_to_wwtp.volume')['value'] / 86400
result.plot(label = 'sewage_to_wwtp')
result = results.groupby('node').get_group('urbanhydro').groupby('variable').get_group('storm_discharge.volume')['value'] / 86400
result.plot(label = 'storm_discharge')
result = results.groupby('node').get_group('urbanhydro').groupby('variable').get_group('cso_overflow.volume')['value'] / 86400
result.plot(label = 'cso_overflow')
plt.legend()

fig, ax = plt.subplots(1, 1)
# result = results.groupby('node').get_group('wwtp').groupby('variable').get_group('inflow.volume')['value'] / 86400
# result.plot(label = 'inflow')
result = results.groupby('node').get_group('wwtp').groupby('variable').get_group('treated_effluent.volume')['value'] / 86400
result.plot(label = 'treated_effluent')
result = results.groupby('node').get_group('wwtp').groupby('variable').get_group('bypass.volume')['value'] / 86400
result.plot(label = 'bypass')
plt.legend()