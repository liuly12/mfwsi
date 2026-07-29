# Auto-generated behaviors file
# User-defined functions extracted from template

def generate_wastewater(self):
    """
    生成生活污水
    Q_wastewater = population × per_capita_water_use × return_factor
    """
    ww_flow = (
        self.population *
        self.per_capita_water_use *
        self.return_factor /
        constants.M3_TO_L  # L → m³
    )

    self.wastewater.empty()
    self.wastewater.volume = ww_flow

