# Auto-generated behaviors file
# User-defined functions extracted from template

def generate_rainfall_waterparcel(attr_records, auxiliary_attrs):
    rainfall = auxiliary_attrs['soil_water'].storage
    rainfall.empty()
    rainfall.volume = list(attr_records.values())[-1]['rainfall'] / 1e3 * auxiliary_attrs['soil_water'].depth * auxiliary_attrs['soil_water'].area
    return rainfall

def generate_reference_et_waterparcel(attr_records, auxiliary_attrs):
    reference_et = auxiliary_attrs['soil_water'].storage
    reference_et.empty()
    reference_et.volume = list(attr_records.values())[-1]['reference_et'] / 1e3 * auxiliary_attrs['soil_water'].depth * auxiliary_attrs['soil_water'].area
    return reference_et

