# Auto-generated behaviors file
# User-defined functions extracted from template

def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'seepage_loss': attr_record_value
            }
    return info

def general_handler(input_attr, request, auxiliary_attrs=None):
    input_attr.mix(request.info)
    return input_attr, request

def handle_gwtank_baseflow(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    baseflow = request.info[self_name]
    input_attr.mix(baseflow)
    return input_attr, request

def handle_gwtank_seepage_demand(input_attr, request, auxiliary_attrs):
    self_name = auxiliary_attrs['_name']
    attempted_seepage = auxiliary_attrs['storage'].generate_blank_waterparcel()
    attempted_seepage.volume = request.info[self_name]
    input_attr = attempted_seepage
    return input_attr, request

