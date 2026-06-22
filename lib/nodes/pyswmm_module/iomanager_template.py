# Auto-generated behaviors file
# User-defined functions extracted from template

def transform_rainfall(attr_records, auxiliary_attrs):
    # 暴雨设计分布
    hours = np.arange(24)
    coeffs = np.exp(-0.5 * ((hours - 4) / 4.0) ** 2)
    # 归一化：总和 = 24，保证日总量守恒
    coeffs = coeffs / coeffs.sum()
    hour = auxiliary_attrs['t'].hour
    coeff = coeffs[hour]
    
    rainfall = {}
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    for gage_id in gage_ids:
        rainfall[gage_id] = list(attr_records.values())[-1]['rainfall'] * coeff # [mm/day -> mm/h]
    return rainfall

