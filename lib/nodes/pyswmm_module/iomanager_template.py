# Auto-generated behaviors file
# User-defined functions extracted from template

def transform_rainfall(attr_records, auxiliary_attrs):
    rainfall = {}
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    for gage_id in gage_ids:
        rainfall[gage_id] = list(attr_records.values())[-1]['rainfall'] # [mm/day -> mm/h]
    return rainfall

