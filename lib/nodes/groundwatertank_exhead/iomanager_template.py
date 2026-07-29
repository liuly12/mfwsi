# Auto-generated behaviors file
# User-defined functions extracted from template

def collect_gw_heads(attr_records, auxiliary_attrs):
    name = list(attr_records.values())[-1]['_name']
    head = list(attr_records.values())[-1]['head']
    auxiliary_attrs['external_heads']['gw'][name] = head
    return auxiliary_attrs['external_heads']

def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'external_outflows': attr_record_value
            }
    return info

def handle_lateral_flow(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    input_attr[request.info['name']] = request.info['external_outflows'][self_name]
    return input_attr, request

