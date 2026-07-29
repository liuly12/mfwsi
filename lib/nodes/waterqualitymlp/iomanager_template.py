# Auto-generated behaviors file
# User-defined functions extracted from template

def handle_waterparcel_unit_transform(input_attr, request, auxiliary_attrs):
    input_attr = request.info.volume / constants.DAY_TO_SECOND
    return input_attr, request

def handle_waterparcel(input_attr, request, auxiliary_attrs):
    # print(request.info.volume)
    input_attr = request.info.volume
    return input_attr, request

def handle_baseflow(input_attr, request, auxiliary_attrs):
    river_name = auxiliary_attrs['wfdid'] + '-river'
    input_attr = request.info[river_name].volume
    return input_attr, request

