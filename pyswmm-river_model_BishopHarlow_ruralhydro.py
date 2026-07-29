# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""
start_time = '2000-01-03 00:00:00'
end_time = '2000-01-04 00:00:00'

# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate
####################################
# Node
####################################
from core.factory import NodeBuilder
nodebuilder = NodeBuilder()

D_TO_H = 24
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (60, 90), 'development': (91, 135), 'mature': (136, 227), 'harvest': (228, 244)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (121, 135), 'development': (136, 161), 'mature': (162, 206), 'harvest': (207, 222)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (258, 305), 'development': (306, 60), 'mature': (61, 166), 'harvest': (167, 227)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (121, 135), 'development': (136, 161), 'mature': (162, 196), 'harvest': (197, 213)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (91, 121), 'development': (122, 152), 'mature': (153, 201), 'harvest': (202, 232)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (32, 79), 'development': (80, 105), 'mature': (106, 166), 'harvest': (167, 244)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (74, 121), 'development': (122, 166), 'mature': (167, 196), 'harvest': (197, 274)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (258, 309), 'development': (310, 36), 'mature': (37, 105), 'harvest': (106, 152)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (244, 288), 'development': (289, 15), 'mature': (16, 74), 'harvest': (75, 152)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (274, 335), 'development': (336, 74), 'mature': (75, 182), 'harvest': (183, 244)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (91, 121), 'development': (122, 152), 'mature': (153, 201), 'harvest': (202, 232)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (1, 2), 'development': (3, 5), 'mature': (6, 363), 'harvest': (364, 366)},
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
                    'infiltration_capacity': 40 / D_TO_H,
                    },
           'vegetation': {
               'crop_stage_days': {'initial': (1, 4), 'development': (5, 135), 'mature': (136, 288), 'harvest': (289, 366)},
               'max_crop_factors_per_stage': {'initial': 0.15, 'development': 0.9, 'mature': 0.15},
               'et_depletion_factor': 0.75,
               'rooting_depth': 1.75
               },
           'surface_coefficient': 0.6,
           'percolation_coefficient': percolation_coefficient,
           }

config = {'name': 'ruralhydro',
          't': 0,
          'delta_t' : 3600,
          'landunits': [lu_config1, lu_config2, lu_config3, lu_config4, lu_config5, lu_config6, lu_config7, lu_config8, lu_config9, lu_config10, lu_config11, lu_config12, lu_config13],
          'surface_runoff_routing_tank': {'residence_time': 2 * D_TO_H},
          'subsurface_runoff_routing_tank': {'residence_time': 20 * D_TO_H},
          }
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
def assign_percolation_with_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    return {auxiliary_attrs['_name']: attr_record_value}
requests.append(RequestTemplate(
                request_name = 'send_percolation',
                request_type = 'output_order',
                self_attr = 'percolation',
                to_node_type = 'GW_MF6',
                to_node_spec = ('rch_data', 'handle_ruralhydro_percolation'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = assign_percolation_with_name, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# build node
RuralHydroNode = nodebuilder.build_class_from_folder('lib/nodes/ruralhydro')
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'surface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'subsurface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'percolation.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
ruralhydro = RuralHydroNode(init_config)
# %%
## pyswmm node 
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def transform_rainfall(attr_records, auxiliary_attrs):
    hourly_rain = list(attr_records.values())[-1]['rainfall']  # mm/day
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    rainfall = {gage_id: hourly_rain for gage_id in gage_ids}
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
                auxiliary_attrs = ['_valid_gage_ids'],
                )
requests.append(request_template)
requests.append(RequestTemplate(
                request_name = 'send_sewage_discharge',
                request_type = 'output_order',
                self_attr = 'total_outflow_volume',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_pyswmm_total_outflow_volume_LPS'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))

iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/pyswmm_module/iomanager_template.yaml')
# build node
PySWMMNode = nodebuilder.build_class_from_folder('lib/nodes/pyswmm_module')
# state config
region = 'bishops_stortford'
from datetime import datetime, timedelta
config = {
    'name': 'pyswmm_bishop',
    't': 0,
    'delta_t': 300,
    'inp_file_path': rf'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\{region}\model_1.inp',
    'routing_step': 5,
    '_sim_end_time': datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S') - timedelta(seconds=1)
}
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'total_outflow_volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
pyswmm_bishop = PySWMMNode(init_config)

region = 'harlow'
config = {
    'name': 'pyswmm_harlow',
    't': 0,
    'delta_t': 300,
    'inp_file_path': rf'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\{region}\model_1.inp',
    'routing_step': 5,
    '_sim_end_time': datetime.strptime(end_time, '%Y-%m-%d %H:%M:%S') - timedelta(seconds=1)
}
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'total_outflow_volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
pyswmm_harlow = PySWMMNode(init_config)

# %% datastorage node
import pandas as pd
import numpy as np

# ============================
# 读取输入数据
# ============================
df = pd.read_csv('1822-land-inputs.csv.gz')
df.value = df.value * 1e3
df.time = pd.to_datetime(df.time)

rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
reference_et = df.groupby('variable').get_group('et0').set_index('time')['value'].to_dict()

# ============================
# 日→小时分配函数
# ============================
def chicago_storm(daily_rain_mm, r=0.4):
    """芝加哥雨型：日降雨量 → 24小时强度分布"""
    duration = 24
    intensities = np.zeros(duration)
    for t in range(duration):
        if t <= r * duration:
            intensities[t] = (1 - r) * ((r * duration - t) / (r * duration)) ** (r - 1)
        else:
            intensities[t] = r * ((t - r * duration) / ((1 - r) * duration)) ** ((1 - r) - 1)
    intensities = intensities / intensities.sum() * daily_rain_mm
    return {h: v for h, v in enumerate(intensities)}


def distribute_et(daily_et_mm):
    """蒸发日→小时分配：正弦曲线，6:00-18:00"""
    hours = np.arange(24)
    weights = np.sin(np.pi * (hours - 6) / 12)
    weights = np.clip(weights, 0, None)
    weights = weights / weights.sum() * daily_et_mm
    return {h: v for h, v in enumerate(weights)}


# ============================
# 只转换指定日期
# ============================
start_time = pd.Timestamp('2000-01-03 00:00:00')
daily_rain = rainfall.get(start_time, 0.0)
daily_et = reference_et.get(start_time, 0.0)

rain_profile = chicago_storm(daily_rain)
et_profile = distribute_et(daily_et)

hourly_rainfall = {}
hourly_reference_et = {}

for hour in range(24):
    dt = start_time + pd.Timedelta(hours=hour)
    hourly_rainfall[dt] = rain_profile.get(hour, 0.0)
    hourly_reference_et[dt] = et_profile.get(hour, 0.0)

# ============================
# 生成 config
# ============================
config = {
    'name': 'datastorage',
    't': 0,
    'delta_t': 3600,
    'timeseries_data': {
        'rainfall': hourly_rainfall,
        'reference_et': hourly_reference_et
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
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'send_outflow',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def general_handler(input_attr, request, auxiliary_attrs):
    input_attr.mix(request.info) # 暂无capacity设置因为后续可以计算漫滩流量，现在还未启用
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
iotemplate.save_to_yaml('lib/nodes/rivermuskingum/iomanager_template.yaml') #!!! 会直接覆盖掉？？？
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/rivermuskingum')
config = {'name': 'river1',
          't': 0,
          'delta_t' : 3600,
          }
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'inflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                               'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river1 = RiverNode(init_config)

config = {'name': 'river2',
          't': 0,
          'delta_t' : 3600,
          }
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'inflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                               'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river2 = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc0 = Arc(from_node = pyswmm_bishop, to_node = datastorage)
arc1 = Arc(from_node = pyswmm_bishop, to_node = river1)
arc2 = Arc(from_node = pyswmm_harlow, to_node = datastorage)
arc3 = Arc(from_node = pyswmm_harlow, to_node = river2)
arc4 = Arc(from_node = river1, to_node = river2)
arc5 = Arc(from_node = ruralhydro, to_node = datastorage)
arc6 = Arc(from_node = ruralhydro, to_node = river1)
# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([datastorage, 
                 pyswmm_bishop, river1, 
                 pyswmm_harlow, river2,
                 ruralhydro
                 ])
model.add_arcs([arc0, 
                arc1, 
                arc2, arc3, arc4,
                arc5, arc6
                ])

model.connect_nodes_arcs()

model.set_running_time_range(start_time, end_time)
model.set_nodes_running_order(['datastorage', 'ruralhydro'] + ['pyswmm_bishop'] * 12 + ['river1'] + ['pyswmm_harlow'] * 12 + ['river2'], draw_gantt_chart=False)

if __name__ == '__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    model.run()

# %%
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

# 提取各节点数据
surface = results[results['variable'] == 'surface_runoff.volume'].groupby('node').get_group('ruralhydro')['value'] / 3600
subsurface = results[results['variable'] == 'subsurface_runoff.volume'].groupby('node').get_group('ruralhydro')['value'] / 3600
river1_flow = results[results['variable'] == 'inflow.volume'].groupby('node').get_group('river1')['value'] / 3600
river2_flow = results[results['variable'] == 'inflow.volume'].groupby('node').get_group('river2')['value'] / 3600
bishop = results.groupby('node').get_group('pyswmm_bishop')['value'] / 1000 / 300
harlow = results.groupby('node').get_group('pyswmm_harlow')['value'] / 1000 / 300

# 统一索引到整点
t0 = pd.Timestamp('2000-01-03 00:00:00')
t_end = pd.Timestamp('2000-01-04 00:00:00')

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10))

width = 1/24  # 1小时宽度

# ===== 图1: Bishop 流域 =====
# 叠加柱状图，对齐整点
bars1 = ax1.bar(surface.index, surface.values, width=width, align='edge', color='lightgreen', alpha=0.8, label='Surface Runoff')
ax1.bar(subsurface.index, subsurface.values, width=width, align='edge', bottom=surface.values, color='darkgreen', alpha=0.8, label='Subsurface Runoff')

# river1 阶梯图
ax1.step(river1_flow.index, river1_flow.values, 'b-', linewidth=2, where='post', label='River1 总入流')

# bishop 折线
# ax1.plot(bishop.index, bishop.values, 'r-', linewidth=1.5, label='Bishop CSO')
# bishop 折线从柱状图顶点叠加
bishop_stacked = surface_rate.values + subsurface_rate.values + bishop.values
ax1.plot(bishop_rate.index, bishop_stacked, 'r-', linewidth=1.5, label='Bishop CSO (叠加)')

ax1.set_title('Bishop 流域')
ax1.set_ylabel('流量 (m³)')
ax1.legend(loc='upper left')
ax1.grid(True, alpha=0.3)
ax1.set_xlim(t0, t_end)

# ===== 图2: Harlow 流域 =====
ax2.bar(surface.index, surface.values, width=width, align='edge', color='lightgreen', alpha=0.8, label='Surface Runoff')
ax2.bar(subsurface.index, subsurface.values, width=width, align='edge', bottom=surface.values, color='darkgreen', alpha=0.8, label='Subsurface Runoff')

ax2.step(river2_flow.index, river2_flow.values, 'darkblue', linewidth=2, where='post', label='River2 总入流')
ax2.plot(harlow.index, harlow.values, 'orange', linewidth=1.5, label='Harlow CSO')

ax2.set_title('Harlow 流域')
ax2.set_xlabel('时间')
ax2.set_ylabel('流量 (m³)')
ax2.legend(loc='upper left')
ax2.grid(True, alpha=0.3)
ax2.set_xlim(t0, t_end)

plt.tight_layout()
plt.show()
# %%
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

# 提取各节点数据
surface = results[results['variable'] == 'surface_runoff.volume'].groupby('node').get_group('ruralhydro')['value'] / 3600
subsurface = results[results['variable'] == 'subsurface_runoff.volume'].groupby('node').get_group('ruralhydro')['value'] / 3600
river1_flow = results[results['variable'] == 'inflow.volume'].groupby('node').get_group('river1')['value'] / 3600
river2_flow = results[results['variable'] == 'inflow.volume'].groupby('node').get_group('river2')['value'] / 3600
bishop = results.groupby('node').get_group('pyswmm_bishop')['value'] / 1000 / 300
harlow = results.groupby('node').get_group('pyswmm_harlow')['value'] / 1000 / 300

t0 = pd.Timestamp('2000-01-03 00:00:00')
t_end = pd.Timestamp('2000-01-04 00:00:00')

fig, (ax0, ax1, ax2) = plt.subplots(3, 1, figsize=(14, 12), gridspec_kw={'height_ratios': [1, 3, 3]})
width = 1/24

# ===== 图0: 降雨分布 =====
rain_times = list(hourly_rainfall.keys())
rain_values = list(hourly_rainfall.values())
ax0.bar(rain_times, rain_values, width=width, align='edge', color='navy', alpha=0.8)
ax0.set_ylabel('Rainfall (mm/h)')
ax0.set_title('小时降雨分布')
ax0.grid(True, alpha=0.3)
ax0.set_xlim(t0, t_end)

# ===== 图1: Bishop 流域 =====
ax1.bar(surface.index, surface.values, width=width, align='edge', color='lightgreen', alpha=0.8, label='Surface Runoff (1h)')
ax1.bar(subsurface.index, subsurface.values, width=width, align='edge', bottom=surface.values, color='darkgreen', alpha=0.8, label='Subsurface Runoff (1h)')
ax1.step(river1_flow.index, river1_flow.values, 'b-', linewidth=2, where='post', label='River1 总入流 (1h)')

total_rural = surface.values + subsurface.values
total_rural_5min = np.repeat(total_rural, 12)
bishop_on_bar = total_rural_5min + bishop.values
ax1.plot(bishop.index, bishop_on_bar, 'r-', linewidth=0.8, alpha=0.9, label='Bishop CSO (5min)')

ax1.set_title('Bishop 流域')
ax1.set_ylabel('流量 (m³/s)')
ax1.legend(loc='upper left')
ax1.grid(True, alpha=0.3)
ax1.set_xlim(t0, t_end)

# ===== 图2: Harlow 流域 =====
ax2.bar(surface.index, surface.values, width=width, align='edge', color='lightgreen', alpha=0.8, label='Surface Runoff (1h)')
ax2.bar(subsurface.index, subsurface.values, width=width, align='edge', bottom=surface.values, color='darkgreen', alpha=0.8, label='Subsurface Runoff (1h)')
ax2.step(river2_flow.index, river2_flow.values, 'darkblue', linewidth=2, where='post', label='River2 总入流 (1h)')

harlow_on_bar = total_rural_5min + harlow.values
ax2.plot(harlow.index, harlow_on_bar, 'orange', linewidth=0.8, alpha=0.9, label='Harlow CSO (5min)')
ax2.plot(bishop.index, bishop_on_bar, 'red', linewidth=0.8, alpha=0.9, label='Bishop CSO (5min)')

ax2.set_title('Harlow 流域')
ax2.set_xlabel('时间')
ax2.set_ylabel('流量 (m³/s)')
ax2.legend(loc='upper left')
ax2.grid(True, alpha=0.3)
ax2.set_xlim(t0, t_end)

plt.tight_layout()
plt.show()