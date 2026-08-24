# -*- coding: utf-8 -*-
"""
Created on Tue Jun 23 13:41:59 2026

@author: leyan
"""

import yaml

# 读取 YAML 文件
with open(r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0\model\config_ModifyRecharge_NW_noneABS_gwh_reservoir_timevaryingdemand_generalhead.yml', 'r', encoding='utf-8') as f:
    data = yaml.safe_load(f)

############################################
# rural-urban hydro config generator (translator)
############################################
crop_calendar_database = {
    'maize': {
        'crop_stage_days': {
            'initial': (91, 120),
            'development': (121, 160),
            'mature': (161, 213),
            'harvest': (214, 244)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.3,
            'development': 1.2,
            'mature': 0.325
        },
        'et_depletion_factor': 0.55,
        'rooting_depth': 1.35
    },
    'beet': {
        'crop_stage_days': {
            'initial': (60, 90),
            'development': (91, 135),
            'mature': (136, 227),
            'harvest': (228, 244)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.5,
            'development': 1.05,
            'mature': 0.95
        },
        'et_depletion_factor': 0.5,
        'rooting_depth': 0.8
    },
    'field_beans': {
        'crop_stage_days': {
            'initial': (121, 135),
            'development': (136, 161),
            'mature': (162, 206),
            'harvest': (207, 222)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.5,
            'development': 1.15,
            'mature': 1.1
        },
        'et_depletion_factor': 0.5,
        'rooting_depth': 0.6
    },
    'oilseed_rape': {
        'crop_stage_days': {
            'initial': (258, 305),
            'development': (306, 60),
            'mature': (61, 166),
            'harvest': (167, 227)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.35,
            'development': 1.075,
            'mature': 0.35
        },
        'et_depletion_factor': 0.6,
        'rooting_depth': 1.25
    },
    'peas': {
        'crop_stage_days': {
            'initial': (121, 135),
            'development': (136, 161),
            'mature': (162, 196),
            'harvest': (197, 213)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.5,
            'development': 1.15,
            'mature': 1.1
        },
        'et_depletion_factor': 0.35,
        'rooting_depth': 0.8
    },
    'potatoes': {
        'crop_stage_days': {
            'initial': (91, 121),
            'development': (122, 152),
            'mature': (153, 201),
            'harvest': (202, 232)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.5,
            'development': 1.15,
            'mature': 0.75
        },
        'et_depletion_factor': 0.35,
        'rooting_depth': 0.5
    },
    'spring_barley': {
        'crop_stage_days': {
            'initial': (32, 79),
            'development': (80, 105),
            'mature': (106, 166),
            'harvest': (167, 244)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.3,
            'development': 1.15,
            'mature': 0.25
        },
        'et_depletion_factor': 0.55,
        'rooting_depth': 1.25
    },
    'spring_wheat': {
        'crop_stage_days': {
            'initial': (74, 121),
            'development': (122, 166),
            'mature': (167, 196),
            'harvest': (197, 274)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.3,
            'development': 1.15,
            'mature': 0.325
        },
        'et_depletion_factor': 0.55,
        'rooting_depth': 1.25
    },
    'winter_barley': {
        'crop_stage_days': {
            'initial': (258, 309),
            'development': (310, 36),
            'mature': (37, 105),
            'harvest': (106, 152)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.3,
            'development': 1.15,
            'mature': 0.25
        },
        'et_depletion_factor': 0.55,
        'rooting_depth': 1.25
    },
    'winter_oats': {
        'crop_stage_days': {
            'initial': (244, 288),
            'development': (289, 15),
            'mature': (16, 74),
            'harvest': (75, 152)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.3,
            'development': 1.15,
            'mature': 0.25
        },
        'et_depletion_factor': 0.55,
        'rooting_depth': 1.25
    },
    'winter_wheat': {
        'crop_stage_days': {
            'initial': (274, 335),
            'development': (336, 74),
            'mature': (75, 182),
            'harvest': (183, 244)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.7,
            'development': 1.15,
            'mature': 0.325
        },
        'et_depletion_factor': 0.55,
        'rooting_depth': 1.65
    },
    'other_crops': {
        'crop_stage_days': {
            'initial': (91, 121),
            'development': (122, 152),
            'mature': (153, 201),
            'harvest': (202, 232)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.464,
            'development': 1.095,
            'mature': 0.573
        },
        'et_depletion_factor': 0.51,
        'rooting_depth': 1.086
    },
    'grassland': {
        'crop_stage_days': {
            'initial': (1, 2),
            'development': (3, 5),
            'mature': (6, 363),
            'harvest': (364, 366)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.9,
            'development': 0.95,
            'mature': 0.95
        },
        'et_depletion_factor': 0.4,
        'rooting_depth': 0.75
    },
    'woodland': {
        'crop_stage_days': {
            'initial': (1, 4),
            'development': (5, 135),
            'mature': (136, 288),
            'harvest': (289, 366)
        },
        'max_crop_factors_per_stage': {
            'initial': 0.15,
            'development': 0.9,
            'mature': 0.15
        },
        'et_depletion_factor': 0.75,
        'rooting_depth': 1.75
    },
}

def normalize(name):
    return name.lower().replace('_', '').replace(' ', '')

NAME_MAPPING = {
    'beet(sugarbeet/fodderbeet)': 'beet',
    'grass': 'grassland',
    'garden': 'grassland',
}

def find_preset_name(surface_name):
    normalized = normalize(surface_name)
    if normalized in NAME_MAPPING:
        return NAME_MAPPING[normalized]
    for preset_name in crop_calendar_database:
        if normalize(preset_name) == normalized:
            return preset_name
    return None

def build_land_config(node_name, node_data, percolation_coefficient_default=0.6):
    """为单个 land 节点构建 config"""
    surfaces_data = node_data.get('surfaces', {})
    
    surface_residence_time = node_data.get('surface_residence_time', 2.0)
    subsurface_residence_time = node_data.get('subsurface_residence_time', 20.0)
    
    merged = {}
    
    for surface_name, surface_data in surfaces_data.items():
        if 'impervious' in surface_name.lower():
            continue
        
        preset_name = find_preset_name(surface_name)
        if preset_name is None:
            print(f"  [WARN] '{surface_name}' 不在 crop_calendar_database 中，跳过")
            continue
        
        area = surface_data.get('area', 0)
        field_capacity = surface_data.get('field_capacity', 0.23)
        volume = area * field_capacity * crop_calendar_database[preset_name]['rooting_depth'] * .99 #surface_data.get('initial_storage', {}).get('volume', area * field_capacity)
        perc_coeff = surface_data.get('percolation_coefficient', percolation_coefficient_default)
        surface_coeff = surface_data.get('surface_coefficient', 0.6)
        infiltration_capacity = surface_data.get('infiltration_capacity', 0.04) * 1e3 # [m -> mm]
        
        if preset_name in merged:
            merged[preset_name]['area'] += area
            merged[preset_name]['volume'] += volume
        else:
            merged[preset_name] = {
                'area': area,
                'volume': volume,
                'field_capacity': field_capacity,
                'perc_coeff': perc_coeff,
                'surface_coeff': surface_coeff,
                'infiltration_capacity': infiltration_capacity
            }
    
    if not merged:
        return None
    
    wfdid = node_name.split('-')[0]
    # 个性化
    if wfdid in ['1685', '1701']:
        for preset_name, m in merged.items():
            m['infiltration_capacity'] *= 2
            m['surface_coeff'] = 0.001
    if wfdid in ['1896', '1821']:
        for preset_name, m in merged.items():
            m['field_capacity'] = 0.19
            m['surface_coeff'] = 0.225
    if wfdid in ['1894']:
        for preset_name, m in merged.items():
            m['field_capacity'] = 0.19
            m['surface_coeff'] = 0.3
    if wfdid in ['1895']:
        for preset_name, m in merged.items():
            m['infiltration_capacity'] *= 2
            m['field_capacity'] = 0.17
            m['surface_coeff'] = 0.01
    if wfdid in ['1818']:
        for preset_name, m in merged.items():
            m['infiltration_capacity'] *= 2
            m['field_capacity'] = 0.18
            m['surface_coeff'] = 0.01
    if wfdid in ['1703', '1700', '1702', '1697', '1819', '1820']:
        for preset_name, m in merged.items():
            m['infiltration_capacity'] *= 2
            m['surface_coeff'] *= 0.1
            if wfdid in ['1702', '1820']:
                m['surface_coeff'] *= 0.4
    
    lu_configs = []
    for preset_name, m in merged.items():
        lu = {
            '_class': 'PerviousLand',
            'name': preset_name,
            'area': m['area'],
            'soil': {
                'total_porosity': 0.4,
                'field_capacity': m['field_capacity'],
                'wilting_point': 0.12,
                'storage': {'volume': m['volume']},
                'infiltration_capacity': m['infiltration_capacity'],
                'canopy_interception_depth' : 0
            },
            'vegetation': crop_calendar_database[preset_name],
            'surface_runoff_coefficient': m['surface_coeff'],
            'percolation_coefficient': m['perc_coeff'],
        }
        lu_configs.append(lu)
    
    # 个性化
    if wfdid in ['1704', '1892', 
                 '1821', '1894', 
                 '1694', '1893', '1818']:
        subsurface_residence_time *= 2
        
    config = {
        'name': f'{wfdid}-ruralhydro',
        't': 0,
        'delta_t': 86400,
        'landunits': lu_configs,
        'surface_runoff_routing_tank': {'residence_time': surface_residence_time},
        'subsurface_runoff_routing_tank': {'residence_time': subsurface_residence_time},
    }

    return config

def build_urban_config(node_name, node_data):
    """为单个 land 节点中的 Impervious 构建 urban config"""
    surfaces_data = node_data.get('surfaces', {})
    
    # 检查是否有 Impervious
    if 'Impervious' not in surfaces_data:
        return None
    
    impervious_data = surfaces_data['Impervious']
    area = impervious_data.get('area', 0)
    depression_storage_depth = impervious_data.get('pore_depth', 0.001)
    
    wfdid = node_name.split('-')[0]

    # 人口：汇总所有 stw-{wfdid}-*-demand 节点的 population
    population = 0
    for stw_name, stw_data in data['nodes'].items():
        if stw_name.endswith(f'stw-{wfdid}-demand'):
            population += stw_data.get('population', 0)
    
    # 管网容量：从 {wfdid}-storm 节点获取
    storm_node_name = f'{wfdid}-storm'
    storm_data = data['nodes'].get(storm_node_name, {})
    total_storage_capacity = storm_data.get('capacity', 0)
    leakage_fraction = 0
    
    # 个性化设置
    if wfdid in ['1685',
                 #'1896', '1821',
                 # '1818', '1893',
                 '1703',
                 '1695']:
        depression_storage_depth += 0.1
    if wfdid in ['1823']:
        depression_storage_depth += 0.04
        leakage_fraction = 0.75
    if wfdid in ['1701']:
        depression_storage_depth += 0.07
        leakage_fraction = 0.5
    if wfdid in ['1684']:
        depression_storage_depth += 0.004
    if wfdid in ['1894']:
        depression_storage_depth += 0.004
    if wfdid in ['1685']:
        leakage_fraction = 0.5
    if wfdid in ['1895']:
        leakage_fraction = 0.9
    if wfdid in ['1683']:
        leakage_fraction = 0.5
    if wfdid in ['1818', '1893']:
        leakage_fraction = 0.8
    if wfdid in ['1896', '1821']:
        leakage_fraction = 0.9
    if wfdid in ['1686']:
        population *= 3 # should be between 5000-9000 according to the web stat
    if wfdid in ['1820']:
        population *= 6 # should be between 35000-44000 according to the web stat
    if wfdid in ['1822']:
        population *= 4.5 # should be between 1600-1900 according to the web stat
    if wfdid in ['1896']:
        population *= 3 # should be between 5000-7000 according to the web stat
    if wfdid in ['1821']:
        population *= 2 # should be between 4000-5000 according to the web stat
        
        
    return {
        'name': f'{wfdid}-urbanhydro',
        't': 0,
        'delta_t': 86400,
        'imperviousland': {
            'area': area,
            'depression_storage_depth': depression_storage_depth
        },
        'households': {
            'population': population,  # 服务人口
            'return_factor': 1,
        },
        'combined_fraction': 0,
        # ===== Separate Sewer =====
        'storm_sewer': {
            'total_storage_capacity': total_storage_capacity,  # m³ # 溢流界限
            'max_outflow_rate': total_storage_capacity,#1e9,  # m³/day # 全部出流
            'leakage_fraction': leakage_fraction, # [0-1]
        },
        'sanitary_sewer': {
            'total_storage_capacity': total_storage_capacity,  # m³ # 溢流界限
            'max_outflow_rate': 1e9,  # m³/day # 全部出流
        },
    }

# ═══════════════════════════════════════════
# 遍历所有 land 节点，同时生成 rural 和 urban config
# ═══════════════════════════════════════════
all_land_configs = {}
all_urban_configs = {}

for node_name, node_data in data['nodes'].items():
    if 'land' in node_name.lower():
        # 生成 land config
        land_config = build_land_config(node_name, node_data)
        if land_config is not None:
            all_land_configs[land_config['name']] = land_config
        
        # 同一个 land 节点，如果有 Impervious，同时生成 urban config
        urban_config = build_urban_config(node_name, node_data)
        if urban_config is not None:
            all_urban_configs[urban_config['name']] = urban_config

# ═══════════════════════════════════════════
# 筛选 Upper Lee 流域
# ═══════════════════════════════════════════
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

upper_lea_land = {
    name: config for name, config in all_land_configs.items()
    if name.split('-')[0] in upper_lea_wfdid
}

upper_lea_urban = {
    name: config for name, config in all_urban_configs.items()
    if name.split('-')[0] in upper_lea_wfdid
}

print(f"\nUpper Lee: {len(upper_lea_land)} land + {len(upper_lea_urban)} urban")
for name in upper_lea_land:
    print(f"  {name}: {len(upper_lea_land[name]['landunits'])} land units")
for name in upper_lea_urban:
    print(f"  {name}: impervious area={upper_lea_urban[name]['imperviousland']['area']:.0f}")

#############################################
# wwtw config generator (translator)
#############################################

def build_wwtw_config(node_name, node_data):
    """从 **-wwtw 节点构建 WWTP config"""
    treatment_capacity = node_data.get('treatment_throughput_capacity', 0)
    storm_tank_capacity = node_data.get('stormwater_storage_capacity', 0)
    
    wwtw_name = node_name.split('_stw')[0]
    
    return {
        'name': f'{wwtw_name}-wwtp',
        't': 0,
        'delta_t': 86400,
        'treatment_capacity': treatment_capacity,
        'storm_tank_capacity': storm_tank_capacity,
    }

all_wwtw_configs = {}

for node_name, node_data in data['nodes'].items():
    if not node_name.endswith('-wwtw'):
        continue

    # 检查是否有对应的 {wwtw_name}-to-external-river 节点
    has_external_river = f'{node_name}-to-external-river' in data['arcs']
    if has_external_river:
        continue  # 排水到 external river 的跳过
    
    config = build_wwtw_config(node_name, node_data)
    if config is not None:
        all_wwtw_configs[config['name']] = config

print(f"Upper Lee WWTP: {len(all_wwtw_configs)} 个")
for name, config in all_wwtw_configs.items():
    print(f"  {name}: treatment_capacity={config['treatment_capacity']:.0f} m³/d, "
          f"storm_tank_capacity={config['storm_tank_capacity']:.0f} m³")
#############################################
# river config generator (translator)
#############################################
def build_river_config(node_name, node_data):
    """为单个 river 节点构建 config"""
    wfdid = node_name.split('-')[0]
    
    return {
        'name': f'{wfdid}-river',
        't': 0,
        'delta_t': 86400,
        'length': node_data.get('length', 100),
        'datum': node_data.get('datum', 5),
        'bottom_width': node_data.get('width', 6),
    }

all_river_configs = {}

for node_name, node_data in data['nodes'].items():
    if node_name.endswith('-river'):
        config = build_river_config(node_name, node_data)
        if config is not None:
            all_river_configs[config['name']] = config

# 筛选 Upper Lee
upper_lea_river = {
    name: config for name, config in all_river_configs.items()
    if name.split('-')[0] in upper_lea_wfdid
}

print(f"Upper Lee River: {len(upper_lea_river)} 个")
for name, config in upper_lea_river.items():
    print(f"  {name}: length={config['length']:.0f}, datum={config['datum']:.2f}, "
          f"bottom_width={config['bottom_width']}")
#############################################
# gw config generator (translator)
#############################################

def build_gw_config(node_name, node_data):
    """为单个 gw 节点构建 config"""
    wfdid = node_name.split('-')[0]
    
    head = node_data.get('h_initial', 10)
    area = node_data.get('area', 100)
    z_surface = node_data.get('z_surface', 20)
    z_bottom = node_data.get('datum', 0)
    s = node_data.get('s', 0.3)
    
    external_conductance = {}
    
    c_riverbed = node_data.get('c_riverbed', None)
    if c_riverbed is not None:
        external_conductance[f'{wfdid}-river'] = c_riverbed * all_river_configs[f'{wfdid}-river']['length'] * all_river_configs[f'{wfdid}-river']['bottom_width'] # 要乘以对应的river的length * bottom_width
    
    c_aquifer = node_data.get('c_aquifer', {})
    if c_aquifer:
        for neighbor_name, cond in c_aquifer.items():
            neighbor_wfdid = neighbor_name.split('-')[0]
            # ex-head → gw-exhead
            if neighbor_name.endswith('-ex-head'):
                external_conductance[f'{neighbor_wfdid}-gw-exhead'] = cond
            else:
                external_conductance[f'{neighbor_wfdid}-gw'] = cond
    
    # 个性化
    if wfdid == '1823':
        external_conductance['1683-gw'] *= 2
        external_conductance['1685-gw'] *= 2
        external_conductance['1701-gw'] *= 2
    if wfdid == '1683':
        external_conductance['1823-gw'] *= 2
        external_conductance['1683-gw-exhead'] *= 1.5
        head += 5
    if wfdid == '1685':
        external_conductance['1823-gw'] /= 2
        external_conductance['1685-gw-exhead'] /= 4
        head += 5
    if wfdid == '1701':
        external_conductance['1823-gw'] *= 2
        external_conductance['1818-gw'] *= 3#2
    if wfdid == '1895':
        external_conductance['1895-gw-exhead'] /= 6
        external_conductance['1894-gw'] /= 3#
        external_conductance['1892-gw'] /= 3#
    if wfdid == '1821':
        external_conductance['1896-gw'] *= 3 * 10
        external_conductance['1894-gw'] *= 3 * 10
        external_conductance['1818-gw'] /= 4#3
        # external_conductance['1821-river'] *= 2
        external_conductance['1695-gw'] /= 2 * 10
    if wfdid == '1896':
        external_conductance['1821-gw'] *= 3 * 10
        external_conductance['1818-gw'] *= 2
    if wfdid == '1894':
        external_conductance['1821-gw'] *= 3 * 10
        external_conductance['1895-gw'] /= 3#
    if wfdid == '1892':
        external_conductance['1895-gw'] /= 3#
    if wfdid == '1695':
        external_conductance['1821-gw'] /= 2 * 10
    if wfdid == '1818':
        external_conductance['1684-gw'] *= 4#3
        external_conductance['1893-gw'] *= 2
        external_conductance['1896-gw'] *= 2
        external_conductance['1701-gw'] *= 3#2
        external_conductance['1818-river'] *= 4
        external_conductance['1821-gw'] /= 3
        head -= 3
    if wfdid == '1684':
        external_conductance['1818-gw'] *= 3
    if wfdid == '1893':
        external_conductance['1818-gw'] *= 2
    if wfdid == '1702':
        external_conductance['1702-river'] *= 4
    if wfdid == '1820':
        external_conductance['1820-river'] *= 20
    
    return {
        'name': f'{wfdid}-gw',
        't': 0,
        'delta_t': 86400,
        'head': head,
        'area': area,
        'z_surface': z_surface,
        'z_bottom': z_bottom,
        's': s,
        'external_conductance': external_conductance,
        'storage': {'volume': (head - z_bottom) * area * s}
    }

# 遍历
all_gw_configs = {}

for node_name, node_data in data['nodes'].items():
    if node_name.endswith('-gw') and 'external' not in node_name.lower():
        config = build_gw_config(node_name, node_data)
        if config is not None:
            all_gw_configs[config['name']] = config  # key 现在是 '1683-gw' 这种

# 筛选
upper_lea_gw = {
    name: config for name, config in all_gw_configs.items()
    if name.split('-')[0] in upper_lea_wfdid
}

print(f"Upper Lee GW: {len(upper_lea_gw)} 个")
for name, config in upper_lea_gw.items():
    print(f"  {name}: area={config['area']:.0f}, head={config['head']:.2f}, "
          f"cond={len(config['external_conductance'])} connections")

# ===========================================
# 新增external_boundary GWs
import pandas as pd
import os
# 主要依赖外部边界通量
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\additional_data_LL'

boundary_gws = ['1823', '1683', '1695', '1703', '1694', '1822', '1686', 
                '1895', '1894', '1896', '1893', '1684', '1685', '1701']
boundary_gws_exhead = ['1683', '1685', '1895']
# 生成 2000-01-01 到 2020-12-31 的完整日期范围
full_date_range = pd.date_range(start='2000-01-01', end='2020-12-31', freq='D')

for wfdid in boundary_gws:
    # 读取
    budget_ex = pd.read_csv(os.path.join(data_dir, 'Budget_EXTERNALBOUND', f'{wfdid}.csv'))
    budget_calc = pd.read_csv(os.path.join(data_dir, 'Budget_calc', f'{wfdid}.csv'))
    
    budget_ex = budget_ex.set_index('time')
    budget_calc = budget_calc.set_index('time')
    
    # 根据 wfdid 计算月值
    if wfdid in boundary_gws_exhead:
        # ex-head 节点：通量为 0，由 head 边界替代
        monthly = pd.Series(0, index=range(1, 13))
    elif wfdid == '1695':
        monthly = -budget_calc['GW_OUT']
    elif wfdid == '1694':
        monthly = budget_ex['GW_IN'] - budget_calc['GW_OUT']
    elif wfdid == '1703':
        monthly = budget_ex['GW_IN'] - budget_ex['GW_OUT'] - (budget_calc['GW_OUT'] - budget_ex['GW_OUT']) / 3
    elif wfdid == '1683':
        ex_net = budget_ex['GW_IN'] - budget_ex['GW_OUT']
        calc_net = budget_calc['GW_IN'] - budget_calc['GW_OUT']
        monthly = ex_net + (calc_net - ex_net) * (4+2+1) / (4+2+2+1)
    else:
        monthly = budget_ex['GW_IN'] - budget_ex['GW_OUT']
    
    # 月值 → 日值：每月值重复该月天数，共 21 年
    daily_values = []
    for year in range(2000, 2021):
        for month in range(1, 13):
            val = monthly.loc[month]
            days = pd.Timestamp(year, month, 1).days_in_month
            daily_values.extend([val] * days)
    
    daily = pd.DataFrame({'flow': daily_values}, index=full_date_range)
    
    # 导出
    output_path = f'bc\{wfdid}-external.csv'
    daily.to_csv(output_path)
    print(f"  {wfdid}: {len(daily)} 天, 均值={daily['flow'].mean():.4f}")
# 1683/1895/1685三个gw的依赖与外界gw水位交互
def build_gw_exhead_config(node_name, node_data):
    """为 ex-head 节点构建 config（外部边界 groundwater）"""
    wfdid = node_name.split('-')[0]
    
    head = node_data.get('h_initial', 10)
    area = node_data.get('area', 100)
    z_surface = node_data.get('z_surface', 20)
    z_bottom = node_data.get('datum', 0)
    s = node_data.get('s', 0.3)
    
    external_conductance = {}
    
    c_riverbed = node_data.get('c_riverbed', None)
    if c_riverbed is not None and c_riverbed > 0:
        external_conductance[f'{wfdid}-river'] = c_riverbed
    
    c_aquifer = node_data.get('c_aquifer', {})
    if c_aquifer:
        for neighbor_name, cond in c_aquifer.items():
            neighbor_wfdid = neighbor_name.split('-')[0]
            external_conductance[f'{neighbor_wfdid}-gw'] = cond
    
    # 个性化
    if wfdid == '1683':
        head += 10
        external_conductance['1683-gw'] *= 1.5
    if wfdid == '1685':
        external_conductance['1685-gw'] /= 3
    if wfdid == '1895':
        external_conductance['1895-gw'] /= 4
    
    return {
        'name': f'{wfdid}-gw-exhead',
        't': 0,
        'delta_t': 86400,
        'head': head,
        'area': area,
        'z_surface': z_surface,
        'z_bottom': z_bottom,
        's': s,
        'external_conductance': external_conductance,
    }

# 遍历
all_gw_exhead_configs = {}

for node_name, node_data in data['nodes'].items():
    if node_name.endswith('-ex-head'):
        config = build_gw_exhead_config(node_name, node_data)
        if config is not None:
            all_gw_exhead_configs[config['name']] = config

print(f"Upper Lee GW Ex-Head: {len(all_gw_exhead_configs)} 个")
for name, config in all_gw_exhead_configs.items():
    print(f"  {name}: area={config['area']:.0f}, head={config['head']:.2f}, "
          f"cond={len(config['external_conductance'])} connections")

#############################################
# ═══════════════════════════════════════════
# 收集所有 Upper Lee 的 nodes
# ═══════════════════════════════════════════
upper_lea_all_nodes = {}

for name, config in upper_lea_land.items():
    upper_lea_all_nodes[name] = config
for name, config in upper_lea_urban.items():
    upper_lea_all_nodes[name] = config
for name, config in all_wwtw_configs.items():
    upper_lea_all_nodes[name] = config
for name, config in upper_lea_gw.items():
    upper_lea_all_nodes[name] = config
for name, config in all_gw_exhead_configs.items():
    upper_lea_all_nodes[name] = config
for name, config in upper_lea_river.items():
    upper_lea_all_nodes[name] = config

# 每个 wfdid 配一个 datastorage
for wfdid in upper_lea_wfdid:
    upper_lea_all_nodes[f'{wfdid}-datastorage'] = {
        'name': f'{wfdid}-datastorage',
        't': 0,
        'delta_t': 86400,
    }

print(f"Upper Lee nodes: {len(upper_lea_all_nodes)} 个")

#############################################
# arc config generator
#############################################

# ═══════════════════════════════════════════
# 生成 arc 连接关系
# ═══════════════════════════════════════════
arcs = {}  # {(from_node, to_node): {...}}
added_pairs = set()  # 用于去重

def add_arc(from_node, to_node, ratios=None):
    """添加 arc，只去重完全相同的连接"""
    missing = []
    if from_node not in upper_lea_all_nodes:
        missing.append(from_node)
    if to_node not in upper_lea_all_nodes:
        missing.append(to_node)
    if missing:
        print(f"  [WARN] arc {from_node} → {to_node} 失败，节点不存在: {missing}")
        return
    
    pair = (from_node, to_node)
    if pair in added_pairs:
        return
    
    added_pairs.add(pair)
    arcs[pair] = {
        'from_node': from_node,
        'to_node': to_node,
        'ratios': ratios if ratios else {},
    }

# 为每个 wfdid 生成固定 arc 关系
for wfdid in upper_lea_wfdid:
    ruralhydro = f'{wfdid}-ruralhydro'
    urbanhydro = f'{wfdid}-urbanhydro'
    gw = f'{wfdid}-gw'
    river = f'{wfdid}-river'
    datastorage = f'{wfdid}-datastorage'  # ← 改这里
    
    add_arc(ruralhydro, gw)
    add_arc(gw, river)
    add_arc(river, gw)
    add_arc(ruralhydro, river)
    add_arc(ruralhydro, datastorage)
    add_arc(urbanhydro, datastorage)
    add_arc(gw, datastorage)
    add_arc(urbanhydro, river)
    if wfdid in ['1823', '1895', '1685', '1701', '1683', '1818', '1893', '1896', '1821']:
        add_arc(urbanhydro, gw)

# urbanhydro - wwtp 之间的 arc
# 从 YAML 中寻找 **-foul-to-{wwtp_name} 的节点来建立连接
for arc_name, arc_data in data['arcs'].items():
    if '-foul-to-' in arc_name and 'wwtw' in arc_name:
        # 格式: {wfdid}-foul-to-{wwtp_name}
        parts = arc_name.split('-foul-to-')
        wfdid = parts[0].split('-')[-1]
        wwtp_target = parts[1].split('_stw')[0] # 如 'luton_stw'
        
        if wfdid != 'external':
            # 转换为标准名称
            urbanhydro = f'{wfdid}-urbanhydro'
            wwtp_name = wwtp_target+'-wwtp'
            
            if urbanhydro in upper_lea_all_nodes and wwtp_name in upper_lea_all_nodes:
                # 计算 arc_ratio：该 demand 的人口 / urbanhydro 总人口
                demand_population = 0
                for stw_name, stw_data in data['nodes'].items():
                    if stw_name == f'{wwtp_target}_stw-{wfdid}-demand':
                        demand_population = stw_data.get('population', 0)
                        break
                
                total_population = upper_lea_all_nodes[urbanhydro]['households']['population']
                
                arc_ratio = demand_population / total_population if total_population > 0 else 1.0
                
                add_arc(urbanhydro, wwtp_name, 
                        ratios={'sewage_to_wwtp': arc_ratio})

# wwtp - river 之间的 arc
wwtp_discharge = {
    'luton-wwtp': '1683-river',
    'harpenden_harpenden_herts-wwtp': '1683-river',
    'mill_green_hatfield_herts-wwtp': '1683-river',
    'widford_widford_herts-wwtp': '1704-river',
    'kimpton-wwtp': '1701-river',
    'bishops_stortford_bishops_sto-wwtp': '1819-river',
    'buntingford_aspenden_lane_bun-wwtp': '1896-river',
    'standon_standon_herts-wwtp': '1821-river',
    'stansted_mountfitchet_stansted-wwtp': '1820-river',
    'hatfield_heath_hatfield_heath-wwtp': '1822-river',
}

for wwtp_name, river_name in wwtp_discharge.items():
    add_arc(wwtp_name, river_name)

# gw 之间的 arc
for name, config in (upper_lea_gw | all_gw_exhead_configs).items():
    external_cond = config.get('external_conductance', {})
    for neighbor_name, cond in external_cond.items():
        if 'river' not in neighbor_name.lower():
            add_arc(name, neighbor_name)

# river 之间的 arc
up_downstream = [
    ('1823', '1683'),
    ('1683', '1695'),
    ('1685', '1701'),
    ('1701', '1695'),
    ('1684', '1818'),
    ('1893', '1818'),
    ('1818', '1695'),
    ('1896', '1821'),
    ('1894', '1821'),
    ('1821', '1695'),
    ('1892', '1704'),
    ('1704', '1695'),
    ('1895', '1820'),
    ('1686', '1820'),
    ('1820', '1702'),
    ('1819', '1702'),
    ('1697', '1702'),
    ('1702', '1703'),
    ('1822', '1703'),
    ('1700', '1703'),
    ('1694', '1703'),
]

for upstream, downstream in up_downstream:
    add_arc(f'{upstream}-river', f'{downstream}-river')

################
# 构建上下游关系
from collections import deque, defaultdict
upstream_of = defaultdict(set)
downstream_of = {}
all_nodes = set()

for up, down in up_downstream:
    upstream_of[down].add(up)
    downstream_of[up] = down
    all_nodes.add(up)
    all_nodes.add(down)

# 最上游：不在 downstream_of 的 values 中
all_downstreams = set(downstream_of.values())
no_upstream = [n for n in all_nodes if n not in all_downstreams]

order = {}
queue = deque(no_upstream)
for n in no_upstream:
    order[n] = 0

while queue:
    node = queue.popleft()
    down = downstream_of.get(node)
    if down is None:
        continue
    if all(up in order for up in upstream_of[down]):
        order[down] = max(order[up] for up in upstream_of[down]) + 1
        queue.append(down)

by_order = defaultdict(list)
for node, o in sorted(order.items()):
    by_order[o].append(node)

calc_order = []
for o in sorted(by_order.keys()):
    calc_order.extend(sorted(by_order[o]))

print("河流分级:")
for o in sorted(by_order.keys()):
    print(f"  等级 {o}: {sorted(by_order[o])}")

print(f"\n流域计算顺序: {calc_order}")
###################
# 生成最终计算顺序
full_order = []

# 阶段1：每个 wfdid 的 datastorage / ruralhydro / urbanhydro
for wfdid in calc_order:
    for node_type in ['datastorage', 'ruralhydro', 'urbanhydro']:
        node_name = f'{wfdid}-{node_type}'
        if node_name in upper_lea_all_nodes:
            full_order.append(node_name)

# 阶段2：每个 wfdid 的 gw-exhead / gw
for wfdid in calc_order:
    exhead_name = f'{wfdid}-gw-exhead'
    if exhead_name in upper_lea_all_nodes:
        full_order.append(exhead_name)
    gw_name = f'{wfdid}-gw'
    full_order.append(gw_name)

# 阶段3：所有 wwtp
for name in sorted(upper_lea_all_nodes.keys()):
    if '-wwtp' in name:
        full_order.append(name)

# 阶段4：按 calc_order 计算 river
for wfdid in calc_order:
    river_name = f'{wfdid}-river'
    if river_name in upper_lea_all_nodes:
        full_order.append(river_name)

print(f"总节点运行顺序数: {len(full_order)}")

# ═══════════════════════════════════════════
# 3. 输出
# ═══════════════════════════════════════════
print(f"总 arc 数: {len(arcs)}")
for (from_node, to_node) in sorted(arcs.keys()):
    print(f"  {from_node} → {to_node}")

#############################################
# 生成为yaml
# 构建输出结构
output = {
    'states': upper_lea_all_nodes,
    'arcs': [{'from_node': from_node, 'to_node': to_node, 'ratios': arcs[(from_node, to_node)].get('ratios', {})} 
             for (from_node, to_node) in sorted(arcs.keys())],
    'nodes_running_order': full_order,
}

# 导出 YAML
output_path = 'upper_lea_config.yaml'
with open(output_path, 'w', encoding='utf-8') as f:
    yaml.dump(output, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

print(f"已导出: {output_path}")
print(f"  nodes: {len(output['states'])} 个")
print(f"  arcs: {len(output['arcs'])} 条")