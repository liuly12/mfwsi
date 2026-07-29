# Auto-generated behaviors file
# User-defined functions extracted from template

def general_handler(input_attr, request, auxiliary_attrs):
    input_attr.mix(request.info) # 暂无capacity设置因为后续可以计算漫滩流量，现在还未启用
    return input_attr, request

def handle_pyswmm_total_outflow(input_attr, request, auxiliary_attrs):
    input_attr.volume += request.info / constants.M3_TO_L # [m3] 不考虑capacity
    return input_attr, request

