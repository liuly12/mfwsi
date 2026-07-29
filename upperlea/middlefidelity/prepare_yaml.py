# -*- coding: utf-8 -*-
"""
Created on Tue Jun 23 13:41:59 2026

@author: leyan
"""

import yaml

# 读取 YAML 文件
with open(r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0\model\config_ModifyRecharge_NW_noneABS_gwh_reservoir_timevaryingdemand.yml', 'r', encoding='utf-8') as f:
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

# # 提取所有 **land 节点中 surfaces 的 keys
# def normalize(name):
#     return name.lower().replace('_', ' ')

# land_surface_keys = set()

# for node_name, node_data in data['nodes'].items():
#     if 'land' in node_name.lower():
#         surfaces = node_data.get('surfaces', {})
#         land_surface_keys.update(normalize(k) for k in surfaces.keys())

# preset_keys = set(normalize(k) for k in crop_calendar_database.keys())

# missing = land_surface_keys - preset_keys

# print(f"land surfaces keys (normalized): {land_surface_keys}")
# print(f"crop_calendar_database keys (normalized): {preset_keys}")
# print(f"不在 crop_calendar_database 中的: {missing}")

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
        volume = surface_data.get('initial_storage', {}).get('volume', area * field_capacity)
        perc_coeff = surface_data.get('percolation_coefficient', percolation_coefficient_default)
        surface_coeff = surface_data.get('surface_coefficient', 0.6)
        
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
            }
    
    if not merged:
        return None
    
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
                'storage': {'volume': m['volume']}
            },
            'vegetation': crop_calendar_database[preset_name],
            'surface_runoff_coefficient': m['surface_coeff'],
            'percolation_coefficient': m['perc_coeff'],
        }
        lu_configs.append(lu)
    
    wfdid = node_name.split('-')[0]
    
    return {
        'name': f'{wfdid}-ruralhydro',
        't': 0,
        'delta_t': 86400,
        'landunits': lu_configs,
        'surface_runoff_routing_tank': {'residence_time': surface_residence_time},
        'subsurface_runoff_routing_tank': {'residence_time': subsurface_residence_time},
    }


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

    # 人口：从 stw-{wfdid}-demand 节点获取
    stw_node_name = f'stw-{wfdid}-demand'
    stw_data = data['nodes'].get(stw_node_name, {})
    population = stw_data.get('population', 0)
    
    # 管网容量：从 {wfdid}-storm 节点获取
    storm_node_name = f'{wfdid}-storm'
    storm_data = data['nodes'].get(storm_node_name, {})
    total_storage_capacity = storm_data.get('capacity', 0)
    
    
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
        },
        'combined_fraction': 1,
        # ===== Combined Sewer =====
        'combined_sewer': {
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
    
    wfdid = node_name.split('-')[0]
    
    return {
        'name': f'{wfdid}-wwtp',
        't': 0,
        'delta_t': 86400,
        'treatment_capacity': treatment_capacity,
        'storm_tank_capacity': storm_tank_capacity,
    }


all_wwtw_configs = {}

for node_name, node_data in data['nodes'].items():
    if node_name.endswith('-wwtw') and 'external' not in node_name.lower():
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
            external_conductance[f'{neighbor_wfdid}-gw'] = cond
    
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

data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\additional_data_LL'

boundary_gws = ['1823', '1683', '1695', '1703', '1694', '1822', '1686', 
                '1895', '1894', '1896', '1893', '1684', '1685', '1701']

# 生成 2000-01-01 到 2020-12-31 的完整日期范围
full_date_range = pd.date_range(start='2000-01-01', end='2020-12-31', freq='D')

for wfdid in boundary_gws:
    # 读取
    budget_ex = pd.read_csv(os.path.join(data_dir, 'Budget_EXTERNALBOUND', f'{wfdid}.csv'))
    budget_calc = pd.read_csv(os.path.join(data_dir, 'Budget_calc', f'{wfdid}.csv'))
    
    budget_ex = budget_ex.set_index('time')
    budget_calc = budget_calc.set_index('time')
    
    # 根据 wfdid 计算月值
    if wfdid == '1695':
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
#############################################
# ═══════════════════════════════════════════
# 收集所有 Upper Lee 的 nodes
# ═══════════════════════════════════════════
upper_lea_all_nodes = {}

for name, config in upper_lea_land.items():
    upper_lea_all_nodes[name] = config
for name, config in upper_lea_urban.items():
    upper_lea_all_nodes[name] = config
for name, config in upper_lea_gw.items():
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


def add_arc(from_node, to_node):
    """添加 arc，只去重完全相同的连接"""
    if from_node not in upper_lea_all_nodes or to_node not in upper_lea_all_nodes:
        return
    
    pair = (from_node, to_node)
    
    if pair in added_pairs:
        return
    
    added_pairs.add(pair)
    arcs[pair] = {
        'from_node': from_node,
        'to_node': to_node,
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

# urbanhydro - wwtp 之间的arc


  
# wwtp - river之间的arc

# gw 之间的 arc
for name, config in upper_lea_gw.items():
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

# 生成最终计算顺序
# 流域内节点计算顺序
internal_order = ['datastorage', 'ruralhydro', 'urbanhydro', 'gw', 'river']

# 生成全部计算顺序
full_order = []
for wfdid in calc_order:
    for node_type in internal_order:
        node_name = f'{wfdid}-{node_type}'
        full_order.append(node_name)

print(f"总节点数: {len(full_order)}")
print("前10个:", full_order[:10])
print("后10个:", full_order[-10:])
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
    'arcs': [{'from_node': from_node, 'to_node': to_node} for (from_node, to_node) in sorted(arcs.keys())],
    'nodes_running_order': full_order,
}

# 导出 YAML
output_path = 'upper_lea_config.yaml'
with open(output_path, 'w', encoding='utf-8') as f:
    yaml.dump(output, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

print(f"已导出: {output_path}")
print(f"  nodes: {len(output['states'])} 个")
print(f"  arcs: {len(output['arcs'])} 条")