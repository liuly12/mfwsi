# -*- coding: utf-8 -*-
"""
Households Module Design Script with demonstration.
"""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder
import mfwsi.utils.constants as constants

# =========================================================================
# 1. Define the Module Template
# =========================================================================
template = ModuleTemplate(class_name='Households', base_class='Module', category='urban_catchment')

template.add_attr('population', 'parameters', 1000.0, 'capita', 'Population')
template.add_attr('per_capita_use', 'parameters', 150.0, 'L/capita/day', 'Per capita water use')
template.add_attr('return_factor', 'parameters', 0.9, '0-1', 'Usage to wastewater ratio')
template.add_attr('wastewater', 'outputs', 0.0, 'm3', 'Wastewater generation')

def hh_gen_ww(self):
    """Generate wastewater based on population and daily usage, scaled by delta_t."""
    daily_ww = self.population * self.per_capita_use * self.return_factor / constants.M3_TO_L
    self.wastewater = daily_ww * (self.delta_t / constants.DAY_TO_SECOND)

template.add_behaviours('running_behaviours', [hh_gen_ww])
template.dep_manager.register('constants', 'mfwsi.utils.constants')

Households = ModuleBuilder.build(template, is_temp=False)

# =========================================================================
# 2. Demonstration
# =========================================================================
if __name__ == "__main__":
    print("Building Households module...")

    hh = Households(
        name='TownA',
        t=datetime(2024, 1, 1),
        delta_t=3600,  # 1 hour
        population=1000.0,
        per_capita_use=150.0,
        return_factor=0.9,
    )
    hh.hh_gen_ww()

    # Expected: 
    #   daily_ww = 1000 * 150 * 0.9 / 1000 = 135 m3/day
    #   hourly_ww = 135 * (3600/86400) = 5.625 m3
    print("\n--- Testing Households: Hourly Wastewater ---")
    print(f"Wastewater (1h): {hh.wastewater:.3f} m3 (Expected: 5.625)")

    hh_daily = Households(
        name='TownB', t=datetime(2024, 1, 1), delta_t=86400,  # 1 day
        population=1000.0, per_capita_use=150.0, return_factor=0.9,
    )
    hh_daily.hh_gen_ww()
    print(f"Wastewater (1d): {hh_daily.wastewater:.3f} m3 (Expected: 135.000)")