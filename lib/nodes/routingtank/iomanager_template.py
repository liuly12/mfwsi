# Auto-generated behaviors file
# User-defined functions extracted from template

def general_handler(input_attr, request, auxiliary_attrs):
    receive_volume_capacity = max(0, auxiliary_attrs['capacity'] - auxiliary_attrs['storage'].volume - input_attr.volume)
    to_be_received = min(request.info.volume, receive_volume_capacity)
    to_be_received = request.info.remove_proportion(to_be_received)
    input_attr.mix(to_be_received)
    request.feedback = request.info
    return input_attr, request

def handle_pyswmm_total_outflow(input_attr, request, auxiliary_attrs):
    input_attr.volume += request.info / constants.M3_TO_L # [m3] 不考虑capacity
    return input_attr, request

