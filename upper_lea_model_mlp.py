# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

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
                request_name = 'send_surface_runoffs_to_mlp',
                request_type = 'output_order',
                self_attr = 'surface_runoff',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('surface_runoff', 'handle_surface_runoff'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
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
                request_name = 'send_subsurface_runoffs_to_mlp',
                request_type = 'output_order',
                self_attr = 'subsurface_runoff',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('subsurface_runoff', 'handle_subsurface_runoff'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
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
                request_name = 'send_storm_discharge_to_mlp',
                request_type = 'output_order',
                self_attr = 'storm_discharge',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('storm_discharge', 'handle_storm_discharge'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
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
                request_name = 'send_cso_overflow_to_mlp',
                request_type = 'output_order',
                self_attr = 'cso_overflow',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('cso_overflow', 'handle_cso_overflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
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
                request_name = 'send_treated_effluent_to_mlp',
                request_type = 'output_order',
                self_attr = 'treated_effluent',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('treated_effluent', 'handle_treated_effluent'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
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
                request_name = 'send_bypass_to_mlp',
                request_type = 'output_order',
                self_attr = 'bypass',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('bypass', 'handle_bypass'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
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
#!!! 添加
requests.append(RequestTemplate(
                request_name = 'send_river_baseflow_to_mlp',
                request_type = 'output_order',
                self_attr = 'external_outflows',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('baseflow', 'handle_baseflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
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
#!!! 添加
requests.append(RequestTemplate(
                request_name = 'send_river_seepage_to_mlp',
                request_type = 'output_order',
                self_attr = 'seepage_loss',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('seepage', 'handle_seepage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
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
                request_name = 'send_flow_to_mlp',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'WaterQualityMLP',
                to_node_spec = ('flow', 'handle_river_outflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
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
## mlp node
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
                request_name = 'enquire_temperature',
                request_type = 'input_enquire',
                self_attr = 'temperature',
                to_node_type = 'DataStorage',
                to_node_spec = ('temperature',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def handle_waterparcel_unit_transform(input_attr, request, auxiliary_attrs):
    input_attr = request.info.volume / constants.DAY_TO_SECOND
    return input_attr, request
handlers.append(HandlerTemplate(
                                handler_name = 'handle_river_outflow',
                                handler_type = 'input_reception',
                                self_attr = 'flow',
                                from_node_type = 'RiverMuskingum',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel_unit_transform,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
def handle_waterparcel(input_attr, request, auxiliary_attrs):
    # print(request.info.volume)
    input_attr = request.info.volume
    return input_attr, request
handlers.append(HandlerTemplate(
                                handler_name = 'handle_surface_runoff',
                                handler_type = 'input_reception',
                                self_attr = 'surface_runoff',
                                from_node_type = 'RuralHydro',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
handlers.append(HandlerTemplate(
                                handler_name = 'handle_subsurface_runoff',
                                handler_type = 'input_reception',
                                self_attr = 'subsurface_runoff',
                                from_node_type = 'RuralHydro',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
handlers.append(HandlerTemplate(
                                handler_name = 'handle_storm_discharge',
                                handler_type = 'input_reception',
                                self_attr = 'storm_discharge',
                                from_node_type = 'UrbanHydro',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
handlers.append(HandlerTemplate(
                                handler_name = 'handle_cso_overflow',
                                handler_type = 'input_reception',
                                self_attr = 'cso_overflow',
                                from_node_type = 'UrbanHydro',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
handlers.append(HandlerTemplate(
                                handler_name = 'handle_treated_effluent',
                                handler_type = 'input_reception',
                                self_attr = 'treated_effluent',
                                from_node_type = 'WWTP',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
handlers.append(HandlerTemplate(
                                handler_name = 'handle_bypass',
                                handler_type = 'input_reception',
                                self_attr = 'bypass',
                                from_node_type = 'WWTP',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
#!!! 添加
def handle_baseflow(input_attr, request, auxiliary_attrs):
    river_name = auxiliary_attrs['wfdid'] + '-river'
    input_attr = request.info[river_name].volume
    return input_attr, request
handlers.append(HandlerTemplate(
                                handler_name = 'handle_baseflow',
                                handler_type = 'input_reception',
                                self_attr = 'baseflow',
                                from_node_type = 'GroundwaterTank',
                                accepted_info_type = 'dict',
                                handler = handle_baseflow,
                                auxiliary_attrs = ['wfdid'],
                                ))
handlers.append(HandlerTemplate(
                                handler_name = 'handle_seepage',
                                handler_type = 'input_reception',
                                self_attr = 'seepage',
                                from_node_type = 'RiverMuskingum',
                                accepted_info_type = 'WaterParcel',
                                handler = handle_waterparcel,
                                dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                ))
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/waterqualitymlp/iomanager_template.yaml')
# build node
MLPNode = nodebuilder.build_class_from_folder('lib/nodes/waterqualitymlp')
# %%
#############################
# Node
#############################
import os
import pandas as pd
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

start_time = '2015-12-01 00:00:00'
end_time = '2020-12-31 00:00:00'

SAVE_CONFIGS = {
    'ruralhydro': ['surface_runoff.volume', 'subsurface_runoff.volume', 'percolation.volume'],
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

for group_idx, (wfdid, state_names) in enumerate(sorted(wfdid_groups.items())):
    for node_idx, state_name in enumerate(sorted(state_names)):
        state_init_config = upper_lea_config['states'][state_name].copy()
        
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
            temperature = df.groupby('variable').get_group('temperature').set_index('time')['value'] / 1e3
            temperature = temperature.to_dict()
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
                'temperature': temperature,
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

print(f"共创建 {len(nodes)} 个节点")

#!!! 添加mlp nodes
import re
# ========== 统一配置（推荐） ==========
# 获取训练数据文件夹中所有 watershed_{wfdid}_train.csv 的 wfdid
training_data_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\training_data'
train_files = os.listdir(training_data_dir)
mlp_wfdids = []
nodes_running_order = upper_lea_config['nodes_running_order']
for f in train_files:
    match = re.match(r'watershed_(\d+)_train\.csv', f)
    if match:
        mlp_wfdids.append(match.group(1))

print(f"找到 {len(mlp_wfdids)} 个流域的训练数据: {mlp_wfdids}")

# 批量创建 mlp Nodes
# ==================== 个性化参数配置 ====================
# 格式: {(wfdid, target_var): {参数}}
mlp_para = {
    'default': {
        'no3': {
            'hidden_size': 64,
            'num_layers': 2,
            'dropout': 0.,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
        'po4': {
            'hidden_size': 64,
            'num_layers': 2,
            'dropout': 0.,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
    },
    # # 流域 ** 1894 NO3/1821 PO4/1695 PO4/1686 PO4/1684 NO3 PO4
    # # 流域 * 1821 NO3 （可能过拟合）/1818 PO4/1704 NO3/1695 NO3/1686 NO3
    '1684': {
        'no3': {
            'hidden_size': 32,
            'num_layers': 2,
            'dropout': 0,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
        'po4': {
            'hidden_size': 32,
            'num_layers': 2,
            'dropout': 0,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
    },
    '1821': {
        'no3': {
            'hidden_size': 32,
            'num_layers': 2,
            'dropout': 0,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
        'po4': {
            'hidden_size': 32,
            'num_layers': 2,
            'dropout': 0,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
    },
    '1818': {
        'po4': {
            'hidden_size': 32,
            'num_layers': 2,
            'dropout': 0,
            'learning_rate': 0.0005,
            'num_epochs': 200,
        },
    }
}


# ==================== 批量创建 mlp Nodes ====================
for wfdid in mlp_wfdids:
    for target_var in ['no3', 'po4']:
        wfdid_params = mlp_para.get(wfdid, mlp_para['default'])
        params = wfdid_params.get(target_var, mlp_para['default'][target_var])
        
        config = {
            'name': f'wq_mlp_{wfdid}_{target_var}',
            't': 0,
            'delta_t': 86400,
            'wfdid': wfdid,
            'device': 'cpu',
            
            'training_data_path': f'upperlea/lowfidelity_lstm/training_data/watershed_{wfdid}_train.csv',
            'training_target_vars': [target_var],
            'force_retrain': False,
            
            **params,  # 展开参数
            
            'model_dir': 'upperlea/lowfidelity_lstm/models',
            'model_file': '',
            
            'var_config': {
                'temperature': {'type': 'input', 'default': 0.0},
                'rainfall': {'type': 'input', 'default': 0.0},
                'flow': {'type': 'input', 'default': 0.0},
                'subsurface_runoff': {'type': 'input', 'default': 0.0},
                'surface_runoff': {'type': 'input', 'default': 0.0},
                'cso_overflow': {'type': 'input', 'default': 0.0},
                'storm_discharge': {'type': 'input', 'default': 0.0},
                'treated_effluent': {'type': 'input', 'default': 0.0},
                'bypass': {'type': 'input', 'default': 0.0},
                'baseflow': {'type': 'input', 'default': 0.0},
                'seepage': {'type': 'input', 'default': 0.0},
                target_var: {'type': 'output', 'default': 0.0},
            }
        }
        
        init_config = {
            'node_init_config': {'x': 3, 'y': 1},
            'state_init_config': config,
            'save_config': {
                target_var: ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
            }
        }
        
        nodes[f'wq_mlp_{wfdid}_{target_var}'] = MLPNode(init_config)
        nodes_running_order.append(f'wq_mlp_{wfdid}_{target_var}')
# %%
####################################
# Arc
####################################
from core.arc import Arc
# 直接从 YAML 读取 arcs，批量生成
arcs = [
    Arc(from_node=nodes[arc['from_node']], to_node=nodes[arc['to_node']], ratios = arc['ratios'])
    for arc in upper_lea_config['arcs']
]

#!!! 添加mlp arcs
wwtp_discharge = {
    'luton-wwtp': '1683-river',
    'harpenden_harpenden_herts-wwtp': '1683-river',
    'mill_green_hatfield_herts-wwtp': '1683-river',
    'widford_widford_herts-wwtp': '1704-river',
    'kimpton-wwtp': '1701-river',
    'bishops_stortford_bishops_sto-wwtp': '1819-river',
    'buntingford_aspenden_lane_bun-wwtp': '1896-river',
    'standon_standon_herts-wwtp': '1821-river',
    'stansted_mountfitchet_stansted-wwtp': '1820-river',
    'hatfield_heath_hatfield_heath-wwtp': '1822-river',
}

# 反向映射：river → wwtp列表
river_to_wwtp = {}
for wwtp, river in wwtp_discharge.items():
    if river not in river_to_wwtp:
        river_to_wwtp[river] = []
    river_to_wwtp[river].append(wwtp)

for wfdid in mlp_wfdids:
    for target_var in ['no3', 'po4']:
        mlp_node_name = f'wq_mlp_{wfdid}_{target_var}'
        river_node_name = f'{wfdid}-river'
        datastorage_node_name = f'{wfdid}-datastorage'
        gw_node_name = f'{wfdid}-gw'
        rural_node_name = f'{wfdid}-ruralhydro'
        urban_node_name = f'{wfdid}-urbanhydro'
        
        # river → mlp (模拟流量输入)
        arcs.append(Arc(from_node=nodes[river_node_name], to_node=nodes[mlp_node_name]))
        
        # mlp → datastorage (预测水质输出)
        arcs.append(Arc(from_node=nodes[mlp_node_name], to_node=nodes[datastorage_node_name]))
        
        # gw → mlp (baseflow/seepage输入)
        arcs.append(Arc(from_node=nodes[gw_node_name], to_node=nodes[mlp_node_name]))
        
        # ruralhydro → mlp (surface_runoff/subsurface_runoff输入)
        arcs.append(Arc(from_node=nodes[rural_node_name], to_node=nodes[mlp_node_name]))
        
        # urbanhydro → mlp (storm_discharge/cso_overflow输入)
        arcs.append(Arc(from_node=nodes[urban_node_name], to_node=nodes[mlp_node_name]))
        
        # wwtp → mlp，根据映射关系反向查找
        river_key = f'{wfdid}-river'
        wwtp_list = river_to_wwtp.get(river_key, [])
        for wwtp in wwtp_list:
            if wwtp in nodes:
                arcs.append(Arc(from_node=nodes[wwtp], to_node=nodes[mlp_node_name]))
            else:
                print(f"  警告：WWTP节点 {wwtp} 不存在，跳过")

print(f"共创建 {len(arcs)} 条 arc")

# %%
####################################### model
from core.model import Model

model = Model(name = 'upper_lea_mlp')
model.add_nodes(nodes.values()) #这里是list of nodes
model.add_arcs(arcs)

model.connect_nodes_arcs(draw_topology_graph = False)

model.set_running_time_range(start_time, end_time)
model.set_nodes_running_order(nodes_running_order, draw_gantt_chart=False)

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
import pandas as pd
fig, axs = plt.subplots(2, 1)
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

for river_name in ['1695-river', '1703-river']:
    result = results.groupby('node').get_group(river_name)['value'] / 86400
    result.plot(ax = axs[0], label = river_name)
    axs[0].legend()
# %%
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import os

# ==================== 读取模拟结果 ====================
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

# 获取所有 mlp 节点
mlp_nodes = [node for node in results.groupby('node').groups.keys() if node.startswith('wq_mlp_')]
print(f"找到 mlp 节点: {mlp_nodes}")

# ==================== 读取观测数据 ====================
PREDICT_START = pd.Timestamp('2016-01-01')

wq_data = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\validation_wq_upper_lea.parquet")
wq_data['sample.sampleDateTime'] = pd.to_datetime(wq_data['sample.sampleDateTime'])

# ==================== 创建保存目录 ====================
save_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\evaluation_plots'
os.makedirs(save_dir, exist_ok=True)

# 汇总指标
all_metrics = []

# ==================== 对每个 mlp 节点绘图和评估 ====================
for mlp_node in mlp_nodes:
    # 解析 wfdid 和 target_var
    parts = mlp_node.replace('wq_mlp_', '').rsplit('_', 1)
    wfdid = parts[0]
    target_var = parts[1]
    
    # 提取该节点的模拟结果
    mlp_results = results.groupby('node').get_group(mlp_node)
    mlp_pivot = mlp_results.pivot_table(
        index=mlp_results.index, 
        columns='variable', 
        values='value'
    )
    
    # 筛选该流域预测期的观测数据
    wq_wfdid = wq_data[(wq_data['wfdid'] == wfdid) & 
                        (wq_data['sample.sampleDateTime'] >= PREDICT_START)].copy()
    
    if len(wq_wfdid) == 0:
        print(f"流域 {wfdid}: 预测期无观测数据，跳过")
        continue
    
    wq_wfdid['date'] = pd.to_datetime(wq_wfdid['sample.sampleDateTime'].dt.date)
    wq_daily = wq_wfdid.groupby(['date', 'determinand.definition'])['result'].mean().reset_index()
    wq_daily['date'] = pd.to_datetime(wq_daily['date'])
    
    wq_obs = wq_daily.pivot_table(
        index='date', 
        columns='determinand.definition', 
        values='result'
    ).reset_index()
    wq_obs.columns.name = None
    
    wq_obs.rename(columns={
        'Nitrogen, Total Oxidised as N': 'no3_obs',
        'Orthophosphate, reactive as P': 'po4_obs',
    }, inplace=True)
    
    # 每个节点只有一个输出变量
    obs_col = f'{target_var}_obs'
    if obs_col not in wq_obs.columns:
        print(f"流域 {wfdid}: 观测数据中无 {obs_col}，跳过")
        continue
    
    # ==================== 绘图 ====================
    fig, ax = plt.subplots(figsize=(15, 5))
    
    mlp_predict = mlp_pivot[mlp_pivot.index >= PREDICT_START]
    if target_var in mlp_predict.columns:
        mlp_predict[target_var].plot(ax=ax, c='blue', linewidth=1, label=f'MLP Predicted {target_var.upper()}')
    
    valid = wq_obs[['date', obs_col]].dropna()
    ax.scatter(valid['date'].values, valid[obs_col].values, 
               c='red', s=25, marker='o', alpha=0.7, label=f'Observed {target_var.upper()}')
    
    ax.set_ylabel(f'{target_var.upper()} (mg/L)')
    ax.set_title(f'MLP Prediction vs Observation - {target_var.upper()} (Watershed {wfdid})')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)
    ax.set_xlabel('Date')
    
    plt.tight_layout()
    
    # 保存图片
    plot_path = os.path.join(save_dir, f'prediction_vs_obs_{wfdid}_{target_var}.png')
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    print(f"图片已保存: {plot_path}")
    plt.close()
    
    # ==================== 统计指标 ====================
    print(f"\n{'='*60}")
    print(f"流域 {wfdid} ({target_var.upper()}) 模型性能评估")
    print(f"{'='*60}")
    
    obs_indexed = wq_obs.set_index('date')[obs_col].dropna()
    sim_predict = mlp_pivot[mlp_pivot.index >= PREDICT_START]
    
    if target_var in sim_predict.columns:
        sim_predict = sim_predict[target_var]
        common = sim_predict.index.intersection(obs_indexed.index)
        sim_valid = sim_predict.loc[common]
        obs_valid = obs_indexed.loc[common]
        
        mask = ~(sim_valid.isna() | obs_valid.isna())
        sim_valid, obs_valid = sim_valid[mask], obs_valid[mask]
        
        if len(sim_valid) > 0:
            rmse = np.sqrt(((sim_valid - obs_valid) ** 2).mean())
            mae = np.abs(sim_valid - obs_valid).mean()
            nse = 1 - ((obs_valid - sim_valid) ** 2).sum() / ((obs_valid - obs_valid.mean()) ** 2).sum()
            
            print(f"\n{target_var.upper()}:")
            print(f"  数据点数: {len(sim_valid)}")
            print(f"  RMSE: {rmse:.4f}")
            print(f"  MAE: {mae:.4f}")
            print(f"  NSE: {nse:.4f}")
            
            all_metrics.append({
                'wfdid': wfdid,
                'variable': target_var,
                'n_points': len(sim_valid),
                'rmse': rmse,
                'mae': mae,
                'nse': nse,
                'obs_mean': obs_valid.mean(),
                'sim_mean': sim_valid.mean(),
            })

# ==================== 保存汇总指标 ====================
if all_metrics:
    metrics_df = pd.DataFrame(all_metrics)
    metrics_path = os.path.join(save_dir, 'all_evaluation_metrics.csv')
    metrics_df.to_csv(metrics_path, index=False, encoding='utf-8-sig')
    print(f"\n指标汇总已保存: {metrics_path}")
    print(metrics_df.to_string(index=False))
