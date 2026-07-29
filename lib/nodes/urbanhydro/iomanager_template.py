# Auto-generated behaviors file
# User-defined functions extracted from template

def distribute_sewage(attr_record_value, auxiliary_attrs, arc_ratio):
    if arc_ratio == None:
        raise ValueError('For UrbanHdroNode, "send_sewage_to_wwtp" is parallel request, the arc ratio should not be none')
    to_be_distributed = attr_record_value.remove_proportion(attr_record_value.volume * arc_ratio)
    return to_be_distributed

def add_self_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'leakage_to_gw': attr_record_value
            }
    return info

