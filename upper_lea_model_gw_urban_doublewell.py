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
def assign_percolation_with_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    wfdid = auxiliary_attrs['_name'].split('-')[0]
    return {wfdid: attr_record_value}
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
#!!!!!!!!!!!!!!!!!!!!!!!!!!!
def assign_leakage_with_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    wfdid = auxiliary_attrs['_name'].split('-')[0]
    return {wfdid: attr_record_value}
requests.append(RequestTemplate(
                request_name = 'send_leakage_to_mf6',
                request_type = 'output_order',
                self_attr = 'leakage_to_gw',
                to_node_type = 'GW_MF6',
                to_node_spec = ('rch_data', 'handle_urbanhydro_leakage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = assign_leakage_with_name, # IO_attr -> records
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
# def collect_gwmf6_boundary_flux(attr_records, auxiliary_attrs):
#     mf6_name = list(attr_records.values())[-1]['_name']
#     self_name = auxiliary_attrs['_name']
#     print(1111111111111111111111111111111111111111, list(attr_records.values())[-1], mf6_name, self_name)
#     lateralflow_in = list(attr_records.values())[-1]['lateralflow_in'][self_name]
#     auxiliary_attrs['well_fluxes'][mf6_name] = lateralflow_in
#     return auxiliary_attrs['well_fluxes']
# requests.append(RequestTemplate(
#                 request_name = 'enquire_gw_boundary_fluxes_mf6',
#                 request_type = 'input_enquire',
#                 self_attr = 'well_fluxes', # 需要默认添加至auxiliary_attrs
#                 to_node_type = 'GW_MF6',
#                 to_node_spec = ('lateralflow_in', '_name'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
#                 distribute_mode = 'sequential',
#                 allocator = None, # IO_attr -> records
#                 collector = collect_gwmf6_boundary_flux, # records -> IO_attr
#                 auxiliary_attrs = ['well_fluxes', '_name']
#                 ))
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

def handle_gwmf6_lateral_flow_out(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    waterparcel = auxiliary_attrs['storage'].generate_blank_waterparcel()
    waterparcel.volume = request.info['lateralflow_out'][self_name]
    input_attr[request.info['name']] = waterparcel
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_gwmf6_lateralflow_out',
                                    handler_type = 'input_reception',
                                    self_attr = 'external_inflows',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_gwmf6_lateral_flow_out,
                                    auxiliary_attrs = ['_name', 'storage']
                                    )
handlers.append(handler_template)
def handle_gwmf6_lateral_flow_in(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    input_attr[request.info['name']] = -request.info['lateralflow_in'][self_name]
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_gwmf6_lateralflow_in',
                                    handler_type = 'input_reception',
                                    self_attr = 'well_fluxes',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_gwmf6_lateral_flow_in,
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
def handle_mf6_baseflow(input_attr, request, auxiliary_attrs):
    baseflow = input_attr.generate_blank_waterparcel()
    baseflow_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if baseflow_volume:
        baseflow.volume = baseflow_volume
    input_attr.mix(baseflow)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_mf6_baseflow',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_mf6_baseflow,
                                    auxiliary_attrs = ['_name'],
                                    )
handlers.append(handler_template)
def handle_mf6_leakage(input_attr, request, auxiliary_attrs):
    leakage = input_attr.generate_blank_waterparcel()
    leakage_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if leakage_volume:
        leakage.volume = leakage_volume
    input_attr.mix(leakage)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_mf6_leakage',
                                    handler_type = 'input_reception',
                                    self_attr = 'attempted_seepage',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_mf6_leakage,
                                    auxiliary_attrs = ['_name'],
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
import yaml

to_be_jumped = ['1823-gw', '1683-gw', '1823-gw-exhead', '1683-gw-exhead']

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

start_time = '2000-01-01 00:00:00'
end_time = '2015-12-31 00:00:00'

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
        ############################################################################### !!! 剔除1823/1683gw
        if state_name in to_be_jumped:
            continue
        
        state_init_config = upper_lea_config['states'][state_name].copy()
        ############################################################################!!! 修改percolation
        if state_name in ['1683-ruralhydro']:
            state_init_config['percolation_routing_tank'] = {'residence_time': 50}
        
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
####################################!!! 添加gw_mf6 
from datetime import datetime
## gw_mf6 node 
# state config
WORKSPACE = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw-doublewell' #!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!

# 读取边界分类（缓存）
boundary_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\boundary_classification.csv')

def extract_external_gw(btype):
    parts = btype.split('-')
    wfdid1, wfdid2 = parts[0], parts[1]
    if wfdid1 in ['1823', '1683'] and wfdid2 not in ['1823', '1683']:
        return wfdid2
    elif wfdid2 in ['1823', '1683'] and wfdid1 not in ['1823', '1683']:
        return wfdid1
    return None

# 构建 dict: {gw_name: [[row, col], ...]}
adjacent_gw_cells = {}
for _, row in boundary_df.iterrows():
    ext_wfdid = extract_external_gw(row['type'])
    if ext_wfdid is not None:
        gw_name = f'{ext_wfdid}-gw'
        if gw_name not in adjacent_gw_cells:
            adjacent_gw_cells[gw_name] = []
        adjacent_gw_cells[gw_name].append([int(row['row']), int(row['col'])])

print("邻接边界网格:")
for gw_name, cells in sorted(adjacent_gw_cells.items()):
    print(f"  {gw_name}: {len(cells)} 个网格")

config = {'name': 'gw_mf6',
          't': 0,
          'delta_t' : 86400,
          'end_time' : datetime(2020, 12, 31),
          'workspace' : WORKSPACE,
          '_mf6_lib_path' : r"D:\Huawei\Independent\WatSysInt\5.0\lib\nodes\gw_mf6\win64\libmf6.dll",
          'adjacent_boundary_cells' : adjacent_gw_cells
          }

# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def update_river_stage(attr_records, auxiliary_attrs):
    depth = list(attr_records.values())[-1]['depth']
    riv_data = auxiliary_attrs['riv_data']  # [(cellid, stage, cond, rbot), ...]

    new_riv_data = []
    for record in riv_data:
        # tuple → list → 修改 → 转回 tuple
        record_list = list(record)
        record_list[1] = record_list[3] + depth   # stage = rbot + depth
        new_riv_data.append(tuple(record_list))

    return new_riv_data
requests.append(RequestTemplate(
                request_name = 'enquire_river_depth',
                request_type = 'input_enquire',
                self_attr = 'riv_data',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('depth',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = update_river_stage, # records -> IO_attr
                auxiliary_attrs = ['riv_data']
                ))

requests.append(RequestTemplate(
                request_name = 'send_baseflow',
                request_type = 'output_order',
                self_attr = 'baseflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_mf6_baseflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'acquire_leakage',
                request_type = 'output_order',
                self_attr = 'leakage',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('attempted_seepage', 'handle_mf6_leakage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
def add_self_name_in(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'lateralflow_in': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_lateralflow_in',
                request_type = 'output_order',
                self_attr = 'lateralflow_in',
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('well_fluxes', 'handle_gwmf6_lateralflow_in'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = add_self_name_in, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
def add_self_name_out(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'lateralflow_out': attr_record_value
            }
    return info
requests.append(RequestTemplate(
                request_name = 'send_lateralflow_out',
                request_type = 'output_order',
                self_attr = 'lateralflow_out',
                to_node_type = 'GroundwaterTank',
                to_node_spec = ('external_inflows', 'handle_gwmf6_lateralflow_out'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = add_self_name_out, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
iotemplate.add_request_templates(requests)

handlers = []
def handle_ruralhydro_percolation(input_attr, request, auxiliary_attrs):
    cell_area = auxiliary_attrs['cell_area']
    
    # 创建 land_name -> index 的映射
    land_index = {}
    for i, record in enumerate(input_attr):
        # record[0] = cellid, record[1] = recharge, record[2] = boundname (即 land_name)
        land_name = record[2]
        if land_name not in land_index:
            land_index[land_name] = []
        land_index[land_name].append(i)
    
    # 处理每个土地的产流
    for land_name, percolation in request.info.items():
        volume_m3_d = percolation.volume
        
        if land_name in land_index:
            indices = land_index[land_name]
            n_cells = len(indices)
            
            if n_cells == 0:
                continue
            
            # ✅ 每个网格分配均等的补给率
            recharge_per_cell = volume_m3_d / n_cells
            
            for idx in indices:
                cellid = input_attr[idx][0]
                row, col = cellid[1], cellid[2]
                
                # 体积流量 → 补给率 (m/d)
                recharge_rate = recharge_per_cell / cell_area[row, col]
                
                # 更新 recharge 值
                record = list(input_attr[idx])
                record[1] = recharge_rate
                input_attr[idx] = tuple(record)
    
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_ruralhydro_percolation',
                                    handler_type = 'input_reception',
                                    self_attr = 'rch_data',
                                    from_node_type = 'RuralHydro',
                                    accepted_info_type = 'dict',
                                    handler = handle_ruralhydro_percolation,
                                    auxiliary_attrs = ['cell_area']
                                    )
handlers.append(handler_template)
#!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
def handle_urbanhydro_leakage(input_attr, request, auxiliary_attrs):
    cell_area = auxiliary_attrs['cell_area']
    
    # 创建 land_name -> index 的映射
    land_index = {}
    for i, record in enumerate(input_attr):
        # record[0] = cellid, record[1] = recharge, record[2] = boundname (即 land_name)
        land_name = record[2]
        if land_name not in land_index:
            land_index[land_name] = []
        land_index[land_name].append(i)
    
    # 处理每个城区的渗漏
    for land_name, leakage in request.info.items():
        volume_m3_d = leakage.volume
        
        if land_name in land_index:
            indices = land_index[land_name]
            n_cells = len(indices)
            
            if n_cells == 0:
                continue
            
            # 每个网格分配均等的渗漏量
            leakage_per_cell = volume_m3_d / n_cells
            
            for idx in indices:
                cellid = input_attr[idx][0]
                row, col = cellid[1], cellid[2]
                
                # 体积流量 → 补给率 (m/d)
                leakage_rate = leakage_per_cell / cell_area[row, col]
                
                # ✅ 关键区别：累加到现有的 recharge 值上
                record = list(input_attr[idx])
                record[1] += leakage_rate  # 使用 += 累加
                input_attr[idx] = tuple(record)
    
    return input_attr, request

handler_template = HandlerTemplate(
    handler_name = 'handle_urbanhydro_leakage',
    handler_type = 'input_reception',
    self_attr = 'rch_data',
    from_node_type = 'UrbanHydro',
    accepted_info_type = 'dict',
    handler = handle_urbanhydro_leakage,
    auxiliary_attrs = ['cell_area']
)
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/gw_mf6/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/gw_mf6/iomanager_template.yaml')
# build node
GW_MF6Node = nodebuilder.build_class_from_folder('lib/nodes/GW_MF6')
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'baseflow': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'leakage': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              '{bn: sum(r[1] for r in self.state.rch_data if r[2] == bn) for bn in set(r[2] for r in self.state.rch_data)}': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
gw_mf6 = GW_MF6Node(init_config)

nodes['gw_mf6'] = gw_mf6
print(f"共创建 {len(nodes)} 个节点")

# %%
####################################
# Arc
####################################
from core.arc import Arc
# 直接从 YAML 读取 arcs，批量生成
arcs = [
    Arc(from_node=nodes[arc['from_node']], to_node=nodes[arc['to_node']], ratios = arc['ratios'])
    for arc in upper_lea_config['arcs']
    ################################################### !!! 去除与1683/1823-gw有关的arcs
    if arc['from_node'] not in to_be_jumped and arc['to_node'] not in to_be_jumped
]
################################################!!! 添加gw_mf6 arcs
arcs.append(Arc(from_node = nodes['1823-ruralhydro'], to_node = nodes['gw_mf6']))
arcs.append(Arc(from_node = nodes['1823-urbanhydro'], to_node = nodes['gw_mf6']))
arcs.append(Arc(from_node = nodes['gw_mf6'], to_node = nodes['1823-river']))
arcs.append(Arc(from_node = nodes['1683-ruralhydro'], to_node = nodes['gw_mf6']))
arcs.append(Arc(from_node = nodes['1683-urbanhydro'], to_node = nodes['gw_mf6']))
arcs.append(Arc(from_node = nodes['gw_mf6'], to_node = nodes['1683-river']))
arcs.append(Arc(from_node = nodes['gw_mf6'], to_node = nodes['1685-gw']))
arcs.append(Arc(from_node = nodes['gw_mf6'], to_node = nodes['1701-gw']))
arcs.append(Arc(from_node = nodes['gw_mf6'], to_node = nodes['1695-gw']))
arcs.append(Arc(from_node = nodes['1685-gw'], to_node = nodes['gw_mf6']))
arcs.append(Arc(from_node = nodes['1701-gw'], to_node = nodes['gw_mf6']))
arcs.append(Arc(from_node = nodes['1695-gw'], to_node = nodes['gw_mf6']))

print(f"共创建 {len(arcs)} 条 arc")

# %%
####################################### model
from core.model import Model

model = Model(name = 'upper_lea_gw_doublewell')
model.add_nodes(nodes.values()) #这里是list of nodes
model.add_arcs(arcs)

model.connect_nodes_arcs(draw_topology_graph = False)

model.set_running_time_range(start_time, end_time)
#########################################################!!! 去除与1683/1823-gw有关的arcs
#!!! 在1695-gw的前添加gw_mf6
insert_pos = upper_lea_config['nodes_running_order'].index('1685-gw')
upper_lea_config['nodes_running_order'].insert(insert_pos, 'gw_mf6')
upper_lea_config['nodes_running_order'] = [node_name for node_name in upper_lea_config['nodes_running_order'] if node_name not in to_be_jumped]


model.set_nodes_running_order(upper_lea_config['nodes_running_order'], draw_gantt_chart=False)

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

# # 读取 json（fluxes 结果）
# import json
# with open(r'D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea.json', 'r', encoding='utf-8') as f:
#     results = json.load(f)

# # 提取 1683-gw 的 external_inflows 和 external_outflows
# node = '1683-gw'
# target = '1683-gw-exhead'

# # 找 external_inflows 的变量名
# inflows_var = [k for k in results[node].keys() if 'external_inflows' in k][0]
# outflows_var = [k for k in results[node].keys() if 'external_outflows' in k][0]

# # 提取时间序列
# inflow_series = {}
# outflow_series = {}

# for time_str, flux_dict in results[node][inflows_var].items():
#     if target in flux_dict:
#         inflow_series[time_str] = flux_dict[target]

# for time_str, flux_dict in results[node][outflows_var].items():
#     if target in flux_dict:
#         outflow_series[time_str] = flux_dict[target]

# # 转为 DataFrame
# df_in = pd.Series(inflow_series, name='inflow_from_exhead').sort_index()
# df_in.index = pd.to_datetime(df_in.index)

# df_out = pd.Series(outflow_series, name='outflow_to_exhead').sort_index()
# df_out.index = pd.to_datetime(df_out.index)

# # 画图
# fig, ax = plt.subplots(figsize=(14, 4))
# ax.plot(df_in.index, df_in.values, label='Inflow from exhead', alpha=0.7)
# ax.plot(df_out.index, df_out.values, label='Outflow to exhead', alpha=0.7)
# ax.set_ylabel('Volume (m³)')
# ax.set_title(f'{node} ↔ {target}')
# ax.legend()
# ax.grid(True, alpha=0.3)
# plt.tight_layout()
# plt.show()

