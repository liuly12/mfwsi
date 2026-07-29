# Auto-generated behaviors file
# User-defined functions extracted from template

def collect_gw_heads(attr_records, auxiliary_attrs):
    name = list(attr_records.values())[-1]['_name']
    head = list(attr_records.values())[-1]['head']
    auxiliary_attrs['external_heads']['gw'][name] = head
    return auxiliary_attrs['external_heads']

def collect_river_heads(attr_records, auxiliary_attrs):
    name = list(attr_records.values())[-1]['_name']
    depth = list(attr_records.values())[-1]['depth']
    datum = list(attr_records.values())[-1]['datum']
    auxiliary_attrs['external_heads']['surface_wb'][name] = (depth + datum, datum)
    return auxiliary_attrs['external_heads']

def collect_gw_boundary_flux(attr_records, auxiliary_attrs):
    gw_boundary_flux = list(attr_records.values())[-1]['gw_boundary_fluxes']
    well_flux = list(attr_records.values())[-1]['well_flux']
    auxiliary_attrs['well_fluxes']['gw_boundary_flux'] = gw_boundary_flux
    auxiliary_attrs['well_fluxes']['well_flux'] = well_flux
    return auxiliary_attrs['well_fluxes']

def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'external_outflows': attr_record_value
            }
    return info

def handle_recharge(input_attr, request, auxiliary_attrs):
    input_attr[request.info['name']] = request.info['recharge']
    return input_attr, request

def handle_lateral_flow(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    input_attr[request.info['name']] = request.info['external_outflows'][self_name]
    return input_attr, request

def handle_sewer_leakage(input_attr, request, auxiliary_attrs):
    input_attr[request.info['name']] = request.info['leakage_to_gw']
    return input_attr, request

def handle_river_leakage(input_attr, request, auxiliary_attrs):
    input_attr[request.info['name']] = request.info['seepage_loss']
    return input_attr, request

