# Auto-generated behaviors file
# User-defined functions extracted from template

def transform_rainfall(attr_records, auxiliary_attrs):
    hourly_rain = list(attr_records.values())[-1]['rainfall']  # mm/day
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    rainfall = {gage_id: hourly_rain for gage_id in gage_ids}
    return rainfall

