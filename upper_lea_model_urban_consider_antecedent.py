# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

# import pandas as pd
# import numpy as np
# from scipy import stats

# df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1822-land-inputs.csv.gz')
# df.value = df.value * 1e3
# df.time = pd.to_datetime(df.time)

# rainfall = df.groupby('variable').get_group('precipitation')
# # 假设 df 是20年日降雨数据，columns=['date', 'rainfall_mm']
# rainfall['year'] = rainfall['time'].dt.year

# # 1. 提取年最大日降雨量
# annual_max = rainfall.groupby('year')['value'].max()

# # 2. 拟合Gumbel分布（最常用）
# params = stats.gumbel_r.fit(annual_max)

# # 3. 计算不同重现期的降雨量
# return_periods = [2, 5, 10, 30, 50, 100]
# design_rainfall = {}
# for T in return_periods:
#     p = 1 - 1/T  # 非超越概率
#     design_rainfall[T] = stats.gumbel_r.ppf(p, *params)

# print(design_rainfall)
# #{2: np.float64(26.892247449213155), 5: np.float64(32.98717220304305), 10: np.float64(37.02254272698032), 30: np.float64(43.120156733621386), 50: np.float64(45.903752013500686), 100: np.float64(49.65833050064029)}

# 意义不大，选择最大值对应的日期
#time        2000-10-29 00:00:00
#value                 44.052398
start_time = '2000-10-29 00:00:00'
end_time = '2000-10-30 00:00:00'

# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate

####################################
# IOTemplate
####################################
from core.factory.nodebuilder import NodeBuilder
nodebuilder = NodeBuilder()
## ruralhydro node 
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
## urbanhydro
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
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_cso_overflow',
                request_type = 'output_order',
                self_attr = 'cso_overflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
def distribute_sewage(attr_record_value, auxiliary_attrs, arc_ratio):
    if arc_ratio == None:
        raise ValueError('For UrbanHdroNode, "send_sewage_to_wwtp" is parallel request, the arc ratio should not be none')
    to_be_distributed = attr_record_value.remove_proportion(attr_record_value.volume * arc_ratio)
    return to_be_distributed
requests.append(RequestTemplate(
                request_name = 'send_sewage_to_wwtp',
                request_type = 'output_order',
                self_attr = 'sewage_to_wwtp',
                to_node_type = 'WWTP',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'parallel',
                allocator = distribute_sewage, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'leakage_to_gw': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_leakage_to_gw',
                request_type = 'output_order',
                self_attr = 'leakage_to_gw',
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('external_inflows', 'handle_sewer_leakage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = add_self_name, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/urbanhydro/iomanager_template.yaml')
# WWTP node
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'send_treated_effluent',
                request_type = 'output_order',
                self_attr = 'treated_effluent',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_bypass',
                request_type = 'output_order',
                self_attr = 'bypass',
                to_node_type = 'RiverMuskingum',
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
## gwtank node 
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
requests.append(RequestTemplate(
                request_name = 'enquire_gw_exhead',
                request_type = 'input_enquire',
                self_attr = 'external_heads', # 需要默认添加至auxiliary_attrs
                to_node_type = 'GroundwaterTank_ExHead',
                to_node_spec = ('_name', 'head'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = collect_gw_heads, # records -> IO_attr
                auxiliary_attrs = ['external_heads']
                ))
def collect_gw_boundary_flux(attr_records, auxiliary_attrs):
    gw_boundary_flux = list(attr_records.values())[-1]['gw_boundary_fluxes']
    well_flux = list(attr_records.values())[-1]['well_flux']
    auxiliary_attrs['well_fluxes']['gw_boundary_flux'] = gw_boundary_flux
    auxiliary_attrs['well_fluxes']['well_flux'] = well_flux
    return auxiliary_attrs['well_fluxes']
requests.append(RequestTemplate(
                request_name = 'enquire_gw_boundary_fluxes',
                request_type = 'input_enquire',
                self_attr = 'well_fluxes', # 需要默认添加至auxiliary_attrs
                to_node_type = 'DataStorage',
                to_node_spec = ('gw_boundary_fluxes', 'well_flux'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = collect_gw_boundary_flux, # records -> IO_attr
                auxiliary_attrs = ['well_fluxes']
                ))
def collect_river_heads(attr_records, auxiliary_attrs):
    name = list(attr_records.values())[-1]['_name']
    depth = list(attr_records.values())[-1]['depth']
    datum = list(attr_records.values())[-1]['datum']
    auxiliary_attrs['external_heads']['surface_wb'][name] = (depth + datum, datum)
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
def multi_step_seepage_demands(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'delta_t': auxiliary_attrs['delta_t'],
            'attempted_seepage': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_river_seepage_demands',
                request_type = 'output_order',
                self_attr = 'external_inflow_demands',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('attempted_seepage', 'handle_gwtank_seepage_demand'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = multi_step_seepage_demands, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['delta_t']
                ))
def multi_step_baseflow(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'delta_t': auxiliary_attrs['delta_t'],
            'baseflow': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_river_baseflow',
                request_type = 'output_order',
                self_attr = 'external_outflows',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_gwtank_baseflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = multi_step_baseflow, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['delta_t']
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
    if request.info['name'] in input_attr:
        input_attr[request.info['name']].mix(request.info['recharge'])
    else:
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
handler_template = HandlerTemplate(
                                    handler_name = 'handle_lateral_flow',
                                    handler_type = 'input_reception',
                                    self_attr = 'external_inflows',
                                    from_node_type = 'GroundwaterTank_ExHead',
                                    accepted_info_type = 'dict',
                                    handler = handle_lateral_flow,
                                    auxiliary_attrs = ['_name']
                                    )
handlers.append(handler_template)
def handle_sewer_leakage(input_attr, request, auxiliary_attrs):
    if request.info['name'] in input_attr:
        input_attr[request.info['name']].mix(request.info['leakage_to_gw'])
    else:
        input_attr[request.info['name']] = request.info['leakage_to_gw']
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_sewer_leakage',
                                    handler_type = 'input_reception',
                                    self_attr = 'external_inflows',
                                    from_node_type = 'UrbanHydro',
                                    accepted_info_type = 'dict',
                                    handler = handle_sewer_leakage,
                                    auxiliary_attrs = ['_name']
                                    )
handlers.append(handler_template)
def handle_river_leakage(input_attr, request, auxiliary_attrs):
    if request.info['name'] in input_attr:
        input_attr[request.info['name']].mix(request.info['seepage_loss'])
    else:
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

## gwtank_exhead node - 从上面挑选的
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
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/groundwatertank_exhead/iomanager_template.yaml')

# DataStorage
# iomanager
iotemplate = IOTemplate()
iotemplate.save_to_yaml('lib/nodes/datastorage/iomanager_template.yaml')

## river node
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
    baseflow = request.info['baseflow'][self_name]
    baseflow = baseflow.remove_proportion(baseflow.volume / (request.info['delta_t'] / auxiliary_attrs['delta_t']))
    input_attr.mix(baseflow)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_gwtank_baseflow',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'GroundwaterTank',
                                    accepted_info_type = 'dict',
                                    handler = handle_gwtank_baseflow,
                                    auxiliary_attrs = ['_name', 'delta_t'],
                                    )
handlers.append(handler_template)
def handle_gwtank_seepage_demand(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    attempted_seepage = auxiliary_attrs['storage'].generate_blank_waterparcel()
    attempted_seepage.volume = request.info['attempted_seepage'][self_name] / (request.info['delta_t'] / auxiliary_attrs['delta_t'])
    input_attr = attempted_seepage
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_gwtank_seepage_demand',
                                    handler_type = 'input_reception',
                                    self_attr = 'attempted_seepage',
                                    from_node_type = 'GroundwaterTank',
                                    accepted_info_type = 'dict',
                                    handler = handle_gwtank_seepage_demand,
                                    auxiliary_attrs = ['_name', 'storage', 'delta_t'],
                                    )
handlers.append(handler_template)
# !!!新增
def handle_pyswmm_total_outflow(input_attr, request, auxiliary_attrs):
    input_attr.volume += request.info / constants.M3_TO_L# [m3] 不考虑capacity
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_pyswmm_total_outflow_volume',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'PySWMM_Module',
                                    accepted_info_type = 'float',
                                    handler = handle_pyswmm_total_outflow,
                                    auxiliary_attrs = [],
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
requests.append(RequestTemplate(
                request_name = 'send_outflow_downstream',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/rivermuskingum/iomanager_template.yaml')

# %%
#############################
# Node
#############################
import os
import pandas as pd
import numpy as np
import yaml

# load nodes
RuralHydroNode = nodebuilder.build_class_from_folder('lib/nodes/ruralhydro')
UrbanHydroNode = nodebuilder.build_class_from_folder('lib/nodes/urbanhydro')
WWTPNode = nodebuilder.build_class_from_folder('lib/nodes/wwtp')
GroundwaterTankNode = nodebuilder.build_class_from_folder('lib/nodes/groundwatertank')
GroundwaterTankExHeadNode = nodebuilder.build_class_from_folder('lib/nodes/groundwatertank_exhead')
DataStorageNode = nodebuilder.build_class_from_folder('lib/nodes/datastorage')
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/rivermuskingum')

nodetype_map = {
    'ruralhydro': RuralHydroNode,
    'urbanhydro': UrbanHydroNode,
    'wwtp': WWTPNode,
    'gw': GroundwaterTankNode,
    'gw-exhead': GroundwaterTankExHeadNode,
    'datastorage': DataStorageNode,
    'river': RiverNode,
}

# load upper_lea_model.yaml
with open(r'upperlea\middlefidelity\upper_lea_config.yaml', 'r', encoding='utf-8') as f:
    upper_lea_config = yaml.full_load(f)

SAVE_CONFIGS = {
    'ruralhydro': ['surface_runoff.volume', 'subsurface_runoff.volume', 'percolation.volume',
                   '{v._name: v.soil.storage.volume for v in self.state.landunits}', 'surface_runoff_routing_tank.storage.volume', 'subsurface_runoff_routing_tank.storage.volume', 'percolation_routing_tank.storage.volume'],
    'urbanhydro': ['storm_discharge.volume', 'cso_overflow.volume', 'sewage_to_wwtp.volume', 'leakage_to_gw.volume'],
    'wwtp': ['treated_effluent.volume', 'bypass.volume'],
    'gw': ['{k: v.volume for k ,v in self.state.external_inflows.items()}', '{k: v.volume for k ,v in self.state.external_outflows.items()}', 'head', 'well_fluxes["gw_boundary_flux"]'],
    'river': ['outflow.volume', 'inflow.volume', 'storage.volume'],
}

nodes = {}

# 预先读取所有 bc 文件
bc_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\bc'
bc_data = {}
for fname in os.listdir(bc_dir):
    if fname.endswith('-external.csv'):
        wfdid = fname.replace('-external.csv', '')
        df = pd.read_csv(os.path.join(bc_dir, fname), index_col=0, parse_dates=True)
        bc_data[wfdid] = df['flow'].to_dict()

# 按 wfdid 分组规划位置
wfdid_groups = {}
for state_name in upper_lea_config['states']:
    wfdid = state_name.split('-')[0]
    wfdid_groups.setdefault(wfdid, []).append(state_name)

x_spacing = 200
y_spacing = 150

#!!! nodes to remove
replace_wfdids = ['1895', '1686', '1820', '1819', '1697', '1702', '1822', '1700', '1694', '1703']
remove_urban_wfdids = ['1703', '1694', '1702', '1820']
D_TO_H = 24

#!!! 读取antecedent结果 - 主要针对ruralhydro
import json
import pandas as pd
antecedent_model_name = 'upper_lea_model_pre_for_urban'
# ==================== 1. 从 parquet 提取 ruralhydro 存储数据 ====================
results = pd.read_parquet(f"simulation_results_{antecedent_model_name}.parquet").set_index('time')

# 筛选 ruralhydro 节点的 storage 变量
storage_vars = [
    'surface_runoff_routing_tank.storage.volume',
    'subsurface_runoff_routing_tank.storage.volume',
    'percolation_routing_tank.storage.volume'
]

rural_storage_parquet = {}

for node in results['node'].unique():
    if 'ruralhydro' not in node:
        continue
    
    node_data = results[results['node'] == node]
    storage_dict = {}
    
    for var in storage_vars:
        var_data = node_data[node_data['variable'] == var]
        if len(var_data) > 0:
            storage_dict[var] = var_data['value'].iloc[0]  # 取第一个时间步的值
        else:
            storage_dict[var] = 0.0
    
    rural_storage_parquet[node] = storage_dict

# print("从 parquet 提取的 ruralhydro 存储数据:")
# for node, storage in rural_storage_parquet.items():
#     print(f"  {node}: {storage}")

# ==================== 2. 从 JSON 提取 ruralhydro 土壤存储数据 ====================
with open(rf'D:\Huawei\Independent\WatSysInt\5.0\simulation_results_{antecedent_model_name}.json', 'r', encoding='utf-8') as f:
    json_results = json.load(f)

rural_soil_storage_json = {}

for node, node_data in json_results.items():
    if 'ruralhydro' not in node:
        continue
    
    for key_str, time_dict in node_data.items():
        # key_str 类似 '{v._name: v.soil.storage.volume for v in self.state.landunits}'
        if 'soil.storage.volume' in key_str:
            for time_str, soil_dict in time_dict.items():
                # soil_dict: {'beet': xxx, 'grassland': xxx, ...}
                rural_soil_storage_json[node] = soil_dict
            break  # 每个节点只取一次

# print("\n从 JSON 提取的 ruralhydro 土壤存储数据:")
# for node, soil in rural_soil_storage_json.items():
#     print(f"  {node}: {soil}")


for group_idx, (wfdid, state_names) in enumerate(sorted(wfdid_groups.items())):
    for node_idx, state_name in enumerate(sorted(state_names)):
        state_init_config = upper_lea_config['states'][state_name].copy()
        #!!! 对于ruralhydro 进行替换
        if 'ruralhydro' in state_name:
            #对于routing tank的storage.volume添加初始条件
            state_init_config['surface_runoff_routing_tank']['storage'] = {'volume': rural_storage_parquet[state_name]['surface_runoff_routing_tank.storage.volume']}
            state_init_config['subsurface_runoff_routing_tank']['storage'] = {'volume': rural_storage_parquet[state_name]['subsurface_runoff_routing_tank.storage.volume']}
            state_init_config['percolation_routing_tank'] = {'storage': {'volume': rural_storage_parquet[state_name]['percolation_routing_tank.storage.volume']}}
            #对于landunits的soil的storage.volume修改初始条件
            for landunit, new_value in zip(state_init_config['landunits'], rural_soil_storage_json[state_name].values()):
                landunit['soil']['storage']['volume'] = new_value
        
        #!!! 对于state_name含有要replace的{wfdid}，分类处理其state_init_config
        if wfdid in replace_wfdids:
            if state_name == f'{wfdid}-ruralhydro':
                state_init_config['delta_t'] = 3600
                state_init_config['surface_runoff_routing_tank']['residence_time'] *= D_TO_H
                state_init_config['subsurface_runoff_routing_tank']['residence_time'] *= D_TO_H
                for landunit in state_init_config['landunits']:
                    landunit['soil']['infiltration_capacity'] /= D_TO_H
            if state_name == f'{wfdid}-river':
                state_init_config['delta_t'] = 3600
            if state_name == f'{wfdid}-urbanhydro':
                state_init_config['delta_t'] = 3600
                state_init_config['households']['per_capita_water_use'] = 150 / D_TO_H
                state_init_config['storm_sewer']['max_outflow_rate'] /= D_TO_H
                state_init_config['sanitary_sewer']['max_outflow_rate'] /= D_TO_H
                if wfdid in remove_urban_wfdids:
                    state_init_config['imperviousland']['area'] = 0
        if state_name in ['bishops_stortford_bishops_sto-wwtp', 'hatfield_heath_hatfield_heath-wwtp']:
            state_init_config['delta_t'] = 3600
            state_init_config['treatment_capacity'] /= D_TO_H
        
        node_init_config = {
            'x': group_idx * x_spacing,
            'y': node_idx * y_spacing,
        }

        # 如果是 datastorage，添加 timeseries_data
        if 'datastorage' in state_name:
            input_csv = rf'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0\model\{wfdid}-land-inputs.csv.gz'
            df = pd.read_csv(input_csv)
            df['value'] = df['value'] * 1e3
            df['time'] = pd.to_datetime(df['time'])
            
            rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
            reference_et = df.groupby('variable').get_group('et0').set_index('time')['value'].to_dict()
            
            input_csv = rf'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\abstractions_HERT_from_data\{wfdid}-gw-demand-inputs.csv.gz'
            if os.path.exists(input_csv):
                df = pd.read_csv(input_csv)
                df['value'] = df['value'] * -1 # [转换符号：现在 - = 抽水，+ = 注水]
                df['time'] = pd.to_datetime(df['time'])
                well_flux = df.set_index('time')['value'].to_dict()
            else:
                # 全为0，用 rainfall 的时间轴
                well_flux = {t: 0.0 for t in rainfall.keys()}
            
            # 读取自己 wfdid 对应的 bc 数据
            if wfdid in bc_data:
                gw_boundary_fluxes = bc_data[wfdid]
            else:
                gw_boundary_fluxes = {t: 0.0 for t in rainfall.keys()}
            
            state_init_config['timeseries_data'] = {
                'rainfall': rainfall,
                'reference_et': reference_et,
                'gw_boundary_fluxes': gw_boundary_fluxes,
                'well_flux': well_flux
            }
        
        save_config = {}
        for nodetype, save_vars in SAVE_CONFIGS.items():
            if state_name.endswith(nodetype):
                save_config = {var: (start_time, end_time, 1) for var in save_vars}
                break
        
        init_config = {
            'node_init_config': node_init_config,
            'state_init_config': state_init_config,
            'save_config': save_config,
        }
        
        for nodetype, NodeClass in nodetype_map.items():
            if state_name.endswith(nodetype):
                nodes[state_name] = NodeClass(init_config)
                break
        
        # !!! 原来的日步长的datastorage不变，补充1hr与5min的datastorage
        if 'datastorage' in state_name and wfdid in replace_wfdids:
            input_csv = rf'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0\model\{wfdid}-land-inputs.csv.gz'
            df = pd.read_csv(input_csv)
            df['value'] = df['value'] * 1e3
            df['time'] = pd.to_datetime(df['time'])
            
            rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
            reference_et = df.groupby('variable').get_group('et0').set_index('time')['value'].to_dict()
            # ============================
            # 分配函数
            # ============================
            def bartlett_lewis_daily_5min(daily_rain_mm, seed=7):
                """
                Bartlett-Lewis 矩形脉冲模型：日降雨量 → 5分钟脉冲序列
                
                两层结构：
                - 风暴（storm）：锋面过境，持续数小时
                - 细胞（cell）：风暴内的对流脉冲，持续数分钟
                - 每个5分钟独立采样，保证变异性
                
                Parameters
                ----------
                daily_rain_mm : float
                    日降雨总量 (mm)
                seed : int
                    随机种子
                    
                Returns
                -------
                np.array : 288个5分钟降雨量 (mm/5min)
                """
                np.random.seed(seed)
                n_steps = 24 * 12  # 288个5分钟
                
                # 风暴层参数
                n_storms = np.random.poisson(lam=3)      # 一天3次锋面过境
                cells = np.zeros(n_steps)
                
                for _ in range(n_storms):
                    # 风暴到达时间
                    storm_start = 0#np.random.randint(0, n_steps)
                    # 风暴持续约50步 ≈ 4小时（几何分布，p=0.02 → 均值50）
                    storm_duration = np.random.geometric(p=0.02)
                    # 每风暴内细胞数量
                    n_cells = np.random.poisson(lam=30)
                    
                    for __ in range(n_cells):
                        # 细胞在风暴内随机分布
                        cell_start = storm_start + np.random.randint(0, max(1, storm_duration))
                        # 细胞持续约3步 ≈ 15分钟（几何分布，p=0.3 → 均值3.3）
                        cell_duration = np.random.geometric(p=0.3)
                        # 细胞平均强度
                        cell_intensity = np.random.exponential(scale=daily_rain_mm / (n_storms * n_cells * 3))
                        
                        # 每个5分钟独立采样强度
                        for j in range(cell_start, min(cell_start + cell_duration, n_steps)):
                            cells[j] += np.random.exponential(scale=max(1e-9, cell_intensity))
                
                # 归一化到日总量
                if cells.sum() > 0:
                    cells = cells / cells.sum() * daily_rain_mm
                
                return cells

            def distribute_et(daily_et_mm):
                """蒸发日→小时分配"""
                hours = np.arange(24)
                weights = np.sin(np.pi * (hours - 6) / 12)
                weights = np.clip(weights, 0, None)
                if weights.sum() > 0:
                    weights = weights / weights.sum() * daily_et_mm
                return {h: v for h, v in enumerate(weights)}

            # ============================
            # 只转换指定日期
            # ============================
            start_t = pd.Timestamp(start_time)
            daily_rain = rainfall.get(start_t, 0.0)
            daily_et = reference_et.get(start_t, 0.0)

            # 5分钟降雨序列
            rain_5min = bartlett_lewis_daily_5min(daily_rain)

            # 小时蒸发
            et_profile = distribute_et(daily_et)

            # 生成两套时间序列
            rainfall_5min = {}
            rainfall_1hr = {}
            hourly_reference_et = {}

            for i in range(24 * 12):
                dt = start_t + pd.Timedelta(minutes=5 * i)
                rainfall_5min[dt] = rain_5min[i] * 12 # [mm/5min] -> [mm/h] 因为swmm里面要mm/h

            for hour in range(24):
                dt = start_t + pd.Timedelta(hours=hour)
                # 小时总量 = 12个5分钟求和
                rainfall_1hr[dt] = rain_5min[hour*12:(hour+1)*12].sum() # [mm/5min] -> [mm/h]
                hourly_reference_et[dt] = et_profile.get(hour, 0.0)
            
            state_init_config = {
                'name': f'{wfdid}-datastorage_1hr',
                't': 0,
                'delta_t': 3600,
                'timeseries_data': {
                    'rainfall': rainfall_1hr,
                    'reference_et': hourly_reference_et
                },
            }
        
            save_config = {'rainfall': (start_time, end_time, 1)}

            init_config = {
                'node_init_config': node_init_config,
                'state_init_config': state_init_config,
                'save_config': save_config,
            }
            
            for nodetype, NodeClass in nodetype_map.items():
                if state_name.endswith(nodetype):
                    nodes[state_init_config['name']] = NodeClass(init_config)
                    break
            
            if wfdid in ['1702', '1703']:
                state_init_config = {
                    'name': f'{wfdid}-datastorage_5min',
                    't': 0,
                    'delta_t': 300,
                    'timeseries_data': {
                        'rainfall': rainfall_5min,
                    },
                }
            
                save_config = {'rainfall': (start_time, end_time, 1)}
    
                init_config = {
                    'node_init_config': node_init_config,
                    'state_init_config': state_init_config,
                    'save_config': save_config,
                }
                
                for nodetype, NodeClass in nodetype_map.items():
                    if state_name.endswith(nodetype):
                        nodes[state_init_config['name']] = NodeClass(init_config)
                        break
        
print(f"共创建 {len(nodes)} 个节点")

#!!! 更改nodes_running_order
# 要删除的node名称
remove_patterns = []
for wfdid in replace_wfdids:
    remove_patterns += [
        f'{wfdid}-ruralhydro',
        f'{wfdid}-urbanhydro', 
        f'{wfdid}-river',
    ]
remove_patterns += ['bishops_stortford_bishops_sto-wwtp', 'hatfield_heath_hatfield_heath-wwtp']

# 从原顺序中删除
nodes_running_order = upper_lea_config['nodes_running_order']
nodes_running_order = [n for n in nodes_running_order if not any(p in n for p in remove_patterns)]

# 在前面添加新顺序
new_running_order = []
for wfdid in replace_wfdids:
    if wfdid == '1702':
        new_running_order += [f'{wfdid}-datastorage_1hr', f'{wfdid}-ruralhydro', f'{wfdid}-urbanhydro'] + [f'{wfdid}-datastorage_5min', 'pyswmm_bishop'] * 12
    elif wfdid == '1703':
        new_running_order += [f'{wfdid}-datastorage_1hr', f'{wfdid}-ruralhydro', f'{wfdid}-urbanhydro'] + [f'{wfdid}-datastorage_5min', 'pyswmm_harlow'] * 12
    else:
        new_running_order += [f'{wfdid}-datastorage_1hr', f'{wfdid}-ruralhydro', f'{wfdid}-urbanhydro']
    if wfdid == '1819':
        new_running_order += ['bishops_stortford_bishops_sto-wwtp']
    if wfdid == '1822':
        new_running_order += ['hatfield_heath_hatfield_heath-wwtp']
    
    new_running_order += [f'{wfdid}-river']

nodes_running_order = new_running_order * 24 + nodes_running_order
# %%
####################################
# Node
####################################
## pyswmm node 
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def transform_rainfall(attr_records, auxiliary_attrs):
    rainfall = {}
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    for gage_id in gage_ids:
        rainfall[gage_id] = list(attr_records.values())[-1]['rainfall'] # [mm/day -> mm/h]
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
                )
requests.append(request_template)
requests.append(RequestTemplate(
                request_name = 'send_sewage_discharge',
                request_type = 'output_order',
                self_attr = 'total_outflow_volume',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_pyswmm_total_outflow_volume'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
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
nodes['pyswmm_bishop'] = PySWMMNode(init_config)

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
nodes['pyswmm_harlow'] = PySWMMNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
# 直接从 YAML 读取 arcs，批量生成
arcs = []
for arc in upper_lea_config['arcs']:
    #!!! 去除对应的{wfdid}-urbanhydro-to-{wfdid}-datastorage, {wfdid}-ruralhydro-to-{wfdid}-datastorage
    skip = False
    for wfdid in replace_wfdids:
        if (arc['from_node'] == f'{wfdid}-urbanhydro' and arc['to_node'] == f'{wfdid}-datastorage') or \
           (arc['from_node'] == f'{wfdid}-ruralhydro' and arc['to_node'] == f'{wfdid}-datastorage'):
            skip = True
            break
    if skip:
        continue
    arcs.append(Arc(from_node=nodes[arc['from_node']], to_node=nodes[arc['to_node']], ratios=arc['ratios']))

#!!! 重新建立
for wfdid in replace_wfdids:
    arcs.append(Arc(from_node=nodes[f'{wfdid}-ruralhydro'], to_node=nodes[f'{wfdid}-datastorage_1hr']))
    arcs.append(Arc(from_node=nodes[f'{wfdid}-urbanhydro'], to_node=nodes[f'{wfdid}-datastorage_1hr']))

arcs.append(Arc(from_node=nodes['pyswmm_bishop'], to_node=nodes['1702-datastorage_5min']))
arcs.append(Arc(from_node=nodes['pyswmm_bishop'], to_node=nodes['1702-river']))
arcs.append(Arc(from_node=nodes['pyswmm_harlow'], to_node=nodes['1703-datastorage_5min']))
arcs.append(Arc(from_node=nodes['pyswmm_harlow'], to_node=nodes['1703-river']))

print(f"共创建 {len(arcs)} 条 arc")

# %%
####################################### model
from core.model import Model

model = Model(name = 'upper_lea_swmm')
model.add_nodes(nodes.values()) #这里是list of nodes
model.add_arcs(arcs)

model.connect_nodes_arcs(draw_topology_graph = False)

model.set_running_time_range(start_time, end_time)

# 检查运行次数是否匹配
for node_name in model.node_run_counts:
    required = model.node_run_counts[node_name]
    actual = sum(1 for n in nodes_running_order if n == node_name)
    if required != actual:
        print(f"{node_name}: required={required}, actual={actual} MISMATCH")

model.set_nodes_running_order(nodes_running_order, draw_gantt_chart=False)

# #!!! 检查初始状态是否符合设定
# # ==================== 检查初始状态是否符合设定 ====================

# # 要检查的 ruralhydro 节点列表
# ruralhydro_nodes = [node for node in nodes.keys() if 'ruralhydro' in node]

# for rural_node_name in ruralhydro_nodes:
#     rural_node = nodes[rural_node_name]
    
#     print(f"\n检查 {rural_node_name}:")
    
#     # 1. 检查 soil.storage.volume
#     json_soil_values = list(rural_soil_storage_json.get(rural_node_name, {}).values())
#     landunits = rural_node.state.landunits
    
#     if len(landunits) != len(json_soil_values):
#         print(f"  [WARN] landunits数量({len(landunits)}) != JSON土壤存储值数量({len(json_soil_values)})")
    
#     soil_mismatch = 0
#     for landunit, new_value in zip(landunits, json_soil_values):
#         actual = landunit.soil.storage.volume
#         if abs(actual - new_value) > 1e-6:
#             soil_mismatch += 1
#             print(f"  [MISMATCH] {landunit._name}: 实际={actual:.4f}, 期望={new_value:.4f}")
    
#     if soil_mismatch == 0:
#         print(f"  ✓ soil.storage.volume: {len(landunits)} 个landunits全部匹配")
#     else:
#         print(f"  ✗ soil.storage.volume: {soil_mismatch} 个不匹配")
    
#     # 2. 检查 surface_runoff_routing_tank.storage.volume
#     expected_surface = rural_storage_parquet.get(rural_node_name, {}).get('surface_runoff_routing_tank.storage.volume', None)
#     if expected_surface is not None:
#         actual_surface = rural_node.state.surface_runoff_routing_tank.storage.volume
#         if abs(actual_surface - expected_surface) > 1e-6:
#             print(f"  [MISMATCH] surface_runoff_routing_tank: 实际={actual_surface:.4f}, 期望={expected_surface:.4f}")
#         else:
#             print(f"  ✓ surface_runoff_routing_tank.storage.volume: {actual_surface:.4f}")
#     else:
#         print(f"  [WARN] 无 surface_runoff_routing_tank 数据")
    
#     # 3. 检查 subsurface_runoff_routing_tank.storage.volume
#     expected_subsurface = rural_storage_parquet.get(rural_node_name, {}).get('subsurface_runoff_routing_tank.storage.volume', None)
#     if expected_subsurface is not None:
#         actual_subsurface = rural_node.state.subsurface_runoff_routing_tank.storage.volume
#         if abs(actual_subsurface - expected_subsurface) > 1e-6:
#             print(f"  [MISMATCH] subsurface_runoff_routing_tank: 实际={actual_subsurface:.4f}, 期望={expected_subsurface:.4f}")
#         else:
#             print(f"  ✓ subsurface_runoff_routing_tank.storage.volume: {actual_subsurface:.4f}")
#     else:
#         print(f"  [WARN] 无 subsurface_runoff_routing_tank 数据")
    
#     # 4. 检查 percolation_routing_tank.storage.volume
#     expected_percolation = rural_storage_parquet.get(rural_node_name, {}).get('percolation_routing_tank.storage.volume', None)
#     if expected_percolation is not None:
#         actual_percolation = rural_node.state.percolation_routing_tank.storage.volume
#         if abs(actual_percolation - expected_percolation) > 1e-6:
#             print(f"  [MISMATCH] percolation_routing_tank: 实际={actual_percolation:.4f}, 期望={expected_percolation:.4f}")
#         else:
#             print(f"  ✓ percolation_routing_tank.storage.volume: {actual_percolation:.4f}")
#     else:
#         print(f"  [WARN] 无 percolation_routing_tank 数据")

if __name__ == '__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    model.run()

