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
end_time = '2000-10-29 00:00:00'

SAVE_CONFIGS = {
    'ruralhydro': ['surface_runoff.volume', 'subsurface_runoff.volume', 'percolation.volume', 
                   '{v._name: v.soil.storage.volume for v in self.state.landunits}', 'surface_runoff_routing_tank.storage.volume', 'subsurface_runoff_routing_tank.storage.volume', 'percolation_routing_tank.storage.volume'], #!!!!!!!!!!!!!!!!!!!!!!!!!!!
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
                #!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
                save_config = {var: ('2000-10-28 00:00:00', '2000-10-29 00:00:00', 1) for var in save_vars}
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

print(f"共创建 {len(arcs)} 条 arc")

# %%
####################################### model
from core.model import Model

model = Model(name = 'upper_lea_model_pre_for_urban')
model.add_nodes(nodes.values()) #这里是list of nodes
model.add_arcs(arcs)

model.connect_nodes_arcs(draw_topology_graph = False)

model.set_running_time_range(start_time, end_time)
model.set_nodes_running_order(upper_lea_config['nodes_running_order'], draw_gantt_chart=False)

model.run()

# %%
import json
import pandas as pd

# ==================== 1. 从 parquet 提取 ruralhydro 存储数据 ====================
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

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

print("从 parquet 提取的 ruralhydro 存储数据:")
for node, storage in rural_storage_parquet.items():
    print(f"  {node}: {storage}")

# ==================== 2. 从 JSON 提取 ruralhydro 土壤存储数据 ====================
with open(rf'D:\Huawei\Independent\WatSysInt\5.0\simulation_results_{model.name}.json', 'r', encoding='utf-8') as f:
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

print("\n从 JSON 提取的 ruralhydro 土壤存储数据:")
for node, soil in rural_soil_storage_json.items():
    print(f"  {node}: {soil}")