# -*- coding: utf-8 -*-
"""
Vegetation Module Design Script.
"""
from datetime import datetime
import matplotlib.pyplot as plt
from mfwsi.design import ModuleTemplate, ModuleBuilder

# =========================================================================
# 1. Define the Module Template
# =========================================================================
template = ModuleTemplate(class_name='Vegetation', base_class='Module', category='rural_catchment')

# Add parameters and states
template.add_attr(attr_name='rooting_depth', attr_type='parameters', attr_value=1, attr_unit='m', attr_doc='Rooting depth')
template.add_attr(attr_name='et_depletion_factor', attr_type='parameters', attr_value=1, attr_unit='m', attr_doc='Water stress factor')
template.add_attr(attr_name='crop_stage_days', attr_type='parameters', attr_value={'initial': (0, 30), 'development': (31, 180), 'mature': (181, 210), 'harvest': (211, 240)}, attr_unit='day', attr_doc='Crop growth calendar')
template.add_attr(attr_name='max_crop_factors_per_stage', attr_type='parameters', attr_value={'initial': 0.2, 'development': 0.8, 'mature': 1.15}, attr_unit='-', attr_doc='Max crop factor per stage')
template.add_attr(attr_name='crop_factor_bare_soil', attr_type='parameters', attr_value=0.15, attr_unit='-', attr_doc='Bare soil crop factor')
template.add_attr(attr_name='max_crop_cover_per_stage', attr_type='parameters', attr_value={'initial': 0.09, 'development': 0.9, 'mature': 0.9}, attr_unit='-', attr_doc='Max crop cover per stage')
template.add_attr(attr_name='max_ground_cover_per_stage', attr_type='parameters', attr_value={'initial': 0.03, 'development': 0.3, 'mature': 0.3}, attr_unit='-', attr_doc='Max ground cover per stage')

template.add_attr(attr_name='current_stage_timeseries', attr_type='parameters', attr_value=[], attr_unit='-', attr_doc='Time series of stages')
template.add_attr(attr_name='crop_factor_timeseries', attr_type='parameters', attr_value=[], attr_unit='-', attr_doc='Time series of crop factors')
template.add_attr(attr_name='crop_cover_timeseries', attr_type='parameters', attr_value=[], attr_unit='-', attr_doc='Time series of crop covers')
template.add_attr(attr_name='ground_cover_timeseries', attr_type='parameters', attr_value=[], attr_unit='-', attr_doc='Time series of ground covers')

# Note: attr_type changed from 'states' to 'state_vars'
template.add_attr(attr_name='current_stage', attr_type='state_vars', attr_value='fallow', attr_unit='-', attr_doc='Current growth stage')
template.add_attr(attr_name='crop_factor', attr_type='state_vars', attr_value=1.0, attr_unit='-', attr_doc='Current crop factor')
template.add_attr(attr_name='crop_cover', attr_type='state_vars', attr_value=0.0, attr_unit='-', attr_doc='Current crop cover')
template.add_attr(attr_name='ground_cover', attr_type='state_vars', attr_value=0.0, attr_unit='-', attr_doc='Current ground cover')

# =========================================================================
# 2. Define Behaviours
# =========================================================================

def validate_config(self):
    """Validate parameter integrity."""
    # 0. Boundary normalization
    #    YAML/JSON delivers lists; hand-written Python configs use tuples.
    #    Normalize to tuple so all downstream code sees exactly one type.
    self.crop_stage_days = {
        stage: tuple(days) if isinstance(days, (list, tuple)) else days
        for stage, days in self.crop_stage_days.items()
    }

    required_stages = ['initial', 'development', 'mature', 'harvest']
    total_days = 367

    # 1. Stage existence and range validation
    for stage in required_stages:
        if stage not in self.crop_stage_days:
            raise ValueError(f"Vegetation {self._name} init failed: missing stage {stage}")
        days = self.crop_stage_days[stage]
        # Post-normalization this is always a tuple; (list, tuple) is kept as
        # defensive coverage in case normalization was bypassed.
        if not (isinstance(days, (list, tuple)) and len(days) == 2):
            raise ValueError(f"Vegetation {self._name} init failed: crop_stage_days['{stage}'] must be (start, end)")
        start, end = days
        if start < 0 or end > 366:
            raise ValueError(f"Vegetation {self._name} init failed: crop_stage_days['{stage}'] out of range [0, 366]")

    # 2. Stage continuity validation
    for i in range(len(required_stages) - 1):
        curr_end = self.crop_stage_days[required_stages[i]][-1]
        next_start = self.crop_stage_days[required_stages[i + 1]][0]
        if curr_end + 1 == next_start:
            continue
        if curr_end == 366 and next_start == 0:
            continue
        raise ValueError(f"Vegetation {self._name} init failed: discontinuity between {required_stages[i]} and {required_stages[i+1]}")

    # 3. Overlap validation
    coverage = [False] * 367
    for stage in required_stages:
        start, end = self.crop_stage_days[stage]
        day_range = range(start, end + 1) if start <= end else list(range(start, 367)) + list(range(0, end + 1))
        for day in day_range:
            if coverage[day]:
                raise ValueError(f"Vegetation {self._name} init failed: overlap at day {day}")
            coverage[day] = True

    # 4. Additional parameter checks
    for stage in ['initial', 'development', 'mature']:
        if stage not in self.max_crop_factors_per_stage:
            raise ValueError(f"Vegetation {self._name} init failed: missing max_crop_factors_per_stage['{stage}']")
        if not (0 <= self.max_crop_factors_per_stage[stage] <= 2.0):
            raise ValueError(f"Vegetation {self._name} init failed: invalid max_crop_factors_per_stage['{stage}']")

        if stage not in self.max_crop_cover_per_stage:
            raise ValueError(f"Vegetation {self._name} init failed: missing max_crop_cover_per_stage['{stage}']")
        if not (0 <= self.max_crop_cover_per_stage[stage] <= 1.0):
            raise ValueError(f"Vegetation {self._name} init failed: invalid max_crop_cover_per_stage['{stage}']")

        if stage not in self.max_ground_cover_per_stage:
            raise ValueError(f"Vegetation {self._name} init failed: missing max_ground_cover_per_stage['{stage}']")
        if not (0 <= self.max_ground_cover_per_stage[stage] <= 1.0):
            raise ValueError(f"Vegetation {self._name} init failed: invalid max_ground_cover_per_stage['{stage}']")

    if self.rooting_depth <= 0:
        raise ValueError(f"Vegetation {self._name} init failed: rooting_depth must be > 0")

def calculate_vegetation_lifecycle(self):
    """Generate the daily time series for crop factors and covers."""
    total_days = 367
    cs_timeseries = [''] * total_days
    cf_timeseries = [0.0] * total_days
    cc_timeseries = [0.0] * total_days
    gc_timeseries = [0.0] * total_days

    cf_start_end = {
        'initial':      (self.crop_factor_bare_soil, self.max_crop_factors_per_stage['initial']),
        'development':  (self.max_crop_factors_per_stage['initial'], self.max_crop_factors_per_stage['development']),
        'mature':       (self.max_crop_factors_per_stage['development'], self.max_crop_factors_per_stage['mature']),
        'harvest':       (self.max_crop_factors_per_stage['mature'], self.crop_factor_bare_soil),
    }
    cc_start_end = {
        'initial':      (0.0, self.max_crop_cover_per_stage['initial']),
        'development':  (self.max_crop_cover_per_stage['initial'], self.max_crop_cover_per_stage['development']),
        'mature':       (self.max_crop_cover_per_stage['development'], self.max_crop_cover_per_stage['mature']),
        'harvest':       (self.max_crop_cover_per_stage['mature'], 0.0),
    }
    gc_start_end = {
        'initial':      (0.0, self.max_ground_cover_per_stage['initial']),
        'development':  (self.max_ground_cover_per_stage['initial'], self.max_ground_cover_per_stage['development']),
        'mature':       (self.max_ground_cover_per_stage['development'], self.max_ground_cover_per_stage['mature']),
        'harvest':       (self.max_ground_cover_per_stage['mature'], 0.0),
    }

    stages_growing = ['initial', 'development', 'mature', 'harvest']

    def _get_stage_progress(day, start, end):
        if start <= end:
            if start <= day <= end:
                return True, 1.0 if end == start else (day - start) / (end - start)
            return False, None
        else:
            n_days = total_days - start + end + 1
            if day >= start:
                return True, (day - start) / (n_days - 1)
            elif day <= end:
                return True, (total_days - start + day) / (n_days - 1)
            return False, None

    for day in range(total_days):
        active_stage = None
        progress = None

        for stage in stages_growing:
            start, end = self.crop_stage_days[stage]
            belongs, prog = _get_stage_progress(day, start, end)
            if belongs:
                active_stage = stage
                progress = prog
                break

        if active_stage is None:
            cs_timeseries[day] = 'fallow'
            cf_timeseries[day] = self.crop_factor_bare_soil
            cc_timeseries[day] = 0.0
            gc_timeseries[day] = 0.0
        else:
            cs_timeseries[day] = active_stage
            cf_start, cf_end = cf_start_end[active_stage]
            cf_timeseries[day] = cf_start + (cf_end - cf_start) * progress
            cc_start, cc_end = cc_start_end[active_stage]
            cc_timeseries[day] = cc_start + (cc_end - cc_start) * progress
            gc_start, gc_end = gc_start_end[active_stage]
            gc_timeseries[day] = gc_start + (gc_end - gc_start) * progress

    self.current_stage_timeseries = cs_timeseries
    self.crop_factor_timeseries = cf_timeseries
    self.crop_cover_timeseries = cc_timeseries
    self.ground_cover_timeseries = gc_timeseries


def obtain_vegetation_status(self):
    """Update current states based on simulation time."""
    day_of_year = self.t.timetuple().tm_yday
    day = day_of_year - 1
    self.current_stage = self.current_stage_timeseries[day]
    self.crop_factor = self.crop_factor_timeseries[day]
    self.crop_cover = self.crop_cover_timeseries[day]
    self.ground_cover = self.ground_cover_timeseries[day]

# =========================================================================
# 3. Register Behaviours
# =========================================================================
# Note: behaviour type changed to 'initialisation_behaviours'
template.add_behaviours(behaviour_type='initialisation_behaviours', behaviours=[validate_config, calculate_vegetation_lifecycle])
template.add_behaviours(behaviour_type='running_behaviours', behaviours=[obtain_vegetation_status])

# =========================================================================
# 4. Build and Load Module
# =========================================================================
print("Building Vegetation module...")
Vegetation = ModuleBuilder.build(template, is_temp=False)

# =========================================================================
# 5. Demonstrate and Verify
# =========================================================================
if __name__ == "__main__":
    import matplotlib.pyplot as plt
    from datetime import datetime

    # ---------------------------------------------------------
    # Case 1: Non-cross-year (Soybean)
    # ---------------------------------------------------------
    config_non_cross = {
        'name': 'Soybean',
        't': datetime(2024, 1, 1),
        'delta_t': 86400,
        'rooting_depth': 1.2,
        'crop_stage_days': {
            'initial':      (121, 140),   # 5/1 ~ 5/20
            'development':  (141, 228),   # 5/21 ~ 8/16
            'mature':       (229, 258),   # 8/17 ~ 9/15
            'harvest':      (259, 259),   # 9/16
        },
        'max_crop_factors_per_stage': {
            'initial':      0.40,
            'development':  1.15,
            'mature':       0.50,
        },
        'max_crop_cover_per_stage': {
            'initial':      0.10,
            'development':  0.90,
            'mature':       0.70,
        },
        'max_ground_cover_per_stage': {
            'initial':      0.05,
            'development':  0.30,
            'mature':       0.60,
        },
        'crop_factor_bare_soil': 0.15,
    }

    print("\n--- Testing Non-cross-year Case (Soybean) ---")
    soybean = Vegetation(**config_non_cross)
    soybean.validate_config()
    soybean.calculate_vegetation_lifecycle()

    print(f"Day 120 (Fallow):     Stage={soybean.current_stage_timeseries[120]}, Kc={soybean.crop_factor_timeseries[120]:.2f} (Expected: fallow, 0.15)")
    print(f"Day 121 (Initial):    Stage={soybean.current_stage_timeseries[121]}, Kc={soybean.crop_factor_timeseries[121]:.2f} (Expected: initial, 0.15)")
    print(f"Day 140 (Initial):    Stage={soybean.current_stage_timeseries[140]}, Kc={soybean.crop_factor_timeseries[140]:.2f} (Expected: initial, 0.40)")
    print(f"Day 141 (Develop):    Stage={soybean.current_stage_timeseries[141]}, Kc={soybean.crop_factor_timeseries[141]:.2f} (Expected: development, 0.40)")
    print(f"Day 259 (Harvest):    Stage={soybean.current_stage_timeseries[259]}, Kc={soybean.crop_factor_timeseries[259]:.2f} (Expected: harvest, 0.15)")


    # ---------------------------------------------------------
    # Case 2: Cross-year (Winter Wheat)
    # ---------------------------------------------------------
    config_cross = {
        'name': 'WinterWheat',
        't': datetime(2024, 1, 1),
        'delta_t': 86400,
        'rooting_depth': 1.5,
        'crop_stage_days': {
            'initial':      (274, 303),    # 10/1 ~ 10/30
            'development':  (304, 66),     # 10/31 ~ 3/7 (cross-year)
            'mature':       (67, 119),     # 3/8 ~ 4/29
            'harvest':      (120, 147),    # 4/30 ~ 5/27
        },
        'max_crop_factors_per_stage': {
            'initial':      0.40,
            'development':  0.70,
            'mature':       1.15,
        },
        'max_crop_cover_per_stage': {
            'initial':      0.10,
            'development':  0.50,
            'mature':       0.90,
        },
        'max_ground_cover_per_stage': {
            'initial':      0.05,
            'development':  0.20,
            'mature':       0.40,
        },
        'crop_factor_bare_soil': 0.15,
    }

    print("\n--- Testing Cross-year Case (Winter Wheat) ---")
    wheat = Vegetation(**config_cross)
    wheat.validate_config()
    wheat.calculate_vegetation_lifecycle()

    print(f"Day 273 (Fallow):     Stage={wheat.current_stage_timeseries[273]}, Kc={wheat.crop_factor_timeseries[273]:.2f} (Expected: fallow, 0.15)")
    print(f"Day 274 (Initial):    Stage={wheat.current_stage_timeseries[274]}, Kc={wheat.crop_factor_timeseries[274]:.2f} (Expected: initial, 0.15)")
    print(f"Day 366 (Develop):    Stage={wheat.current_stage_timeseries[366]}, Kc={wheat.crop_factor_timeseries[366]:.2f} (Expected: development, 0.54)")
    print(f"Day 0   (Develop):    Stage={wheat.current_stage_timeseries[0]}, Kc={wheat.crop_factor_timeseries[0]:.2f} (Expected: development, 0.55)")
    print(f"Day 66  (Develop):    Stage={wheat.current_stage_timeseries[66]}, Kc={wheat.crop_factor_timeseries[66]:.2f} (Expected: development, 0.70)")
    print(f"Day 67  (Mature):     Stage={wheat.current_stage_timeseries[67]}, Kc={wheat.crop_factor_timeseries[67]:.2f} (Expected: mature, 0.70)")

    print("\nDemonstration completed successfully.")

    # ---------------------------------------------------------
    # Plotting
    # ---------------------------------------------------------
    fig, axes = plt.subplots(2, 1, figsize=(10, 8))
    
    # Plot Non-cross-year
    axes[0].plot(soybean.crop_factor_timeseries, label='Crop Factor (Kc)')
    axes[0].plot(soybean.crop_cover_timeseries, label='Crop Cover')
    axes[0].plot(soybean.ground_cover_timeseries, label='Ground Cover')
    axes[0].set_title('Non-cross-year Case (Soybean)')
    axes[0].set_xlabel('Day of Year')
    axes[0].set_ylabel('Value')
    axes[0].legend()
    axes[0].grid(True)

    # Plot Cross-year
    axes[1].plot(wheat.crop_factor_timeseries, label='Crop Factor (Kc)')
    axes[1].plot(wheat.crop_cover_timeseries, label='Crop Cover')
    axes[1].plot(wheat.ground_cover_timeseries, label='Ground Cover')
    axes[1].set_title('Cross-year Case (Winter Wheat)')
    axes[1].set_xlabel('Day of Year')
    axes[1].set_ylabel('Value')
    axes[1].legend()
    axes[1].grid(True)

    plt.tight_layout()
    plt.show()