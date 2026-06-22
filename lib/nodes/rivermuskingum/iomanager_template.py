# Auto-generated behaviors file
# User-defined functions extracted from template

def general_handler(input_attr, request, auxiliary_attrs):
    input_attr.mix(request.info) # 暂无capacity设置因为后续可以计算漫滩流量，现在还未启用
    return input_attr, request

def handle_mf6_baseflow(input_attr, request, auxiliary_attrs):
    baseflow = input_attr.generate_blank_waterparcel()
    baseflow_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if baseflow_volume:
        baseflow.volume = baseflow_volume
    input_attr.mix(baseflow)
    return input_attr, request

def handle_mf6_leakage(input_attr, request, auxiliary_attrs):
    leakage = input_attr.generate_blank_waterparcel()
    leakage_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if leakage_volume:
        leakage.volume = leakage_volume
    input_attr.mix(leakage)
    return input_attr, request

