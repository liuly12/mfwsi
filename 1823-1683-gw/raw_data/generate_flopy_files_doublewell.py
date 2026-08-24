# -*- coding: utf-8 -*-
"""
Created on Sat Jun 20 10:51:21 2026

@author: leyan
"""
import pandas as pd
import numpy as np
from pathlib import Path
import flopy.mf6 as mf6
import os

# ============================================================
# 1. 参数设置（与第一部分一致）
# ============================================================
# 进一步改进方向：
# 增加1823 SY 同时减小RIV_K，同时加入urban？
# 增加1683 urban？

CELL_SIZE = 200
CRS = 'EPSG:27700'
HK = {'1823': 30, '1683': 10 / 3 * 5} # [m/d] # 改变初始条件
RIV_K = {'1823-river': 0.0001, '1683-river': 2.5 / 5} # [m/d]
VKA = 1.0
SY = {'1823': 0.1 / 4, '1683': 0.1 / 5 / 5}
regional_sy = {(82, 1): 0.02, #6aead
               (60, 93): 0.05, #7fab5
               (76, 60): 0.01} #e4b32 # 观测井位置 → 更小的 Sy
regional_hk = {
    (82, 1): 0.1,      # 6aead 观测井附近，增大 HK，加速排泄
    (60, 93): 0.15,     # 7fab5 观测井附近，增大 HK
    (76, 60): 0.1,    # e4b32 观测井附近，减小 HK，壅高水位
}
GHB_K = {'general': 10 / 3, **regional_hk} # [m/d]
SS = 1.0e-4
AQUIFER_THICKNESS = 150
RCH_RATE = 0.002

INPUT_DIR = ''
WELL_DIR = os.path.join(INPUT_DIR, 'well')
WORKSPACE = Path('./1823-1683-gw-doublewell')#!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
WORKSPACE.mkdir(exist_ok=True, parents=True)

# ============================================================
# 2. 读取网格数据
# ============================================================
grid_df = pd.read_csv(os.path.join(INPUT_DIR, 'grid_cells.csv'))
river_df = pd.read_csv(os.path.join(INPUT_DIR, 'river_cells.csv'))

nrow = grid_df['row'].max() + 1
ncol = grid_df['col'].max() + 1
nlay = 1

# 计算模型范围
delr = CELL_SIZE
delc = CELL_SIZE

# 顶层和底层高程
active_grid = grid_df[grid_df['active']]
top = np.full((nrow, ncol), 0.0)  # inactive 网格用 0
botm = np.full((nlay, nrow, ncol), -1.0)  # inactive 网格用 -1

for _, row in active_grid.iterrows():
    r, c = int(row['row']), int(row['col'])
    top[r, c] = row['avg_elevation']
    botm[0, r, c] = row['avg_elevation'] - AQUIFER_THICKNESS

# idomain
idomain = np.zeros((nlay, nrow, ncol), dtype=int)
for _, row in grid_df.iterrows():
    if row['active']:
        idomain[0, int(row['row']), int(row['col'])] = 1

print(f"模型网格: {nrow}×{ncol}, 活跃: {idomain.sum()}")

# ============================================================
# 3. 初始水头
# ============================================================
# # 用elevation数据
# strt = np.full((nlay, nrow, ncol), 0.0)
# for _, row in active_grid.iterrows():
#     r, c = int(row['row']), int(row['col'])
#     strt[0, r, c] = row['avg_elevation'] * 0.8
# # 用steady 结果
# from flopy.utils import HeadFile
# hds = HeadFile(f'{str(WORKSPACE)}/head_init.hds')
# strt = hds.get_alldata()[-1, 0]
# 用满意的transient的结果
# from flopy.utils import HeadFile
# hds = HeadFile(f'{str(WORKSPACE)}/head.hds')
# strt = hds.get_alldata()[-1, 0]
# np.save(f'{str(WORKSPACE)}/strt.npy', strt)

strt = np.load(f'{str(WORKSPACE)}/strt.npy')
strt = strt - 2.0  # 整体下降 2m
# ============================================================
# 4. 构建 RCH 数据
# ============================================================
rch_data = []
for _, row in active_grid.iterrows():
    r, c = int(row['row']), int(row['col'])
    wfdid = row['wfdid']
    name = f'{wfdid}'
    rch_data.append(((0, r, c), RCH_RATE, name))

print(f"RCH: {len(rch_data)} 个单元")

# ============================================================
# 5. 构建 RIV 数据
# ============================================================
riv_data = []
skipped = 0
for _, row in river_df.iterrows():
    r, c = int(row['row']), int(row['col'])
    if idomain[0, r, c] == 0:
        print(f"  跳过 inactive 河流网格 ({r},{c})")
        skipped += 1
        continue
    
    stage = row['riverbed'] + row['depth']
    rbot = row['riverbed']
    cond = row['riv_cond'] * RIV_K.get(row['river_name'], 1.0)
    name = row['river_name']
    riv_data.append(((0, r, c), stage, cond, rbot, name))

print(f"RIV: {len(riv_data)} 个单元, 跳过 {skipped} 个 inactive")

# ============================================================
# 6. 创建 Simulation
# ============================================================
sim = mf6.MFSimulation(
    sim_name="gw_river",
    version="mf6",
    exe_name="mf6",
    sim_ws=str(WORKSPACE),
)

# TDIS（先用占位值，后面 WEL TS 会更新）
tdis = mf6.ModflowTdis(
    sim, nper=1,
    perioddata=[(1, 1, 1.0)],  # 临时值
    time_units='days',
)

ims = mf6.ModflowIms(
    sim, print_option="summary",
    outer_dvclose=1e-6, inner_dvclose=1e-6,
    outer_maximum=500, inner_maximum=300, # 500， 300
)

gwf = mf6.ModflowGwf(sim, modelname="gwf1", save_flows=True)

# DIS
dis = mf6.ModflowGwfdis(
    gwf, nlay=nlay, nrow=nrow, ncol=ncol,
    delr=delr, delc=delc, top=top, botm=botm[0],
    idomain=idomain,
)

# IC
ic = mf6.ModflowGwfic(gwf, strt=strt)

# ── 构建空间分布的参数数组 ──
hk_array = np.zeros((nrow, ncol))
sy_array = np.zeros((nrow, ncol))
active_cells = grid_df[grid_df['active']]

for _, row in active_cells.iterrows():
    r, c = int(row['row']), int(row['col'])
    wfdid = str(row['wfdid'])
    
    # 流域级参数
    if wfdid in HK:
        hk_array[r, c] = HK[wfdid]
    if wfdid in SY:
        sy_array[r, c] = SY[wfdid]
    
    # 观测井附近用特殊的 Sy
    for (wr, wc), sy_val in regional_sy.items():
        if abs(r - wr) <= 2 and abs(c - wc) <= 2:
            sy_array[r, c] = sy_val
    
    # ✅ 新增：观测井附近用特殊的 HK
    for (wr, wc), hk_val in regional_hk.items():
        if abs(r - wr) <= 2 and abs(c - wc) <= 2:
            hk_array[r, c] = hk_val

# ── NPF ──
npf = mf6.ModflowGwfnpf(
    gwf,
    icelltype=1,
    k=hk_array,
    k33=VKA,
    save_specific_discharge=True,
)

# ── STO ──
sto = mf6.ModflowGwfsto(
    gwf,
    sy=sy_array,
    ss=SS,
    transient={0: True},
    iconvert=1,
)

# RCH
rch = mf6.ModflowGwfrch(
    gwf,
    stress_period_data={0: rch_data},
    boundnames=True,
)

# RIV
riv = mf6.ModflowGwfriv(
    gwf,
    stress_period_data={0: riv_data},
    boundnames=True,
)

# ── GHB：混合策略（一般恒定 + 特殊完整时间序列，按网格指定 cond）──
GHB_DIR = 'GW level'
ghb_params = pd.read_csv(GHB_DIR+'/ghb_parameters.csv', header=None, index_col=0)
ghb_cond_val = float(ghb_params.loc['conductance', 1])

boundary_df = pd.read_csv(GHB_DIR+'/boundary_cells_ghb.csv')

def get_ghb_k(r, c, ghb_k_dict, ghb_cond_val):
    """根据网格位置获取对应的 conductance"""
    key = f'({r}, {c})'
    if key in ghb_k_dict:
        return ghb_cond_val * ghb_k_dict[key]
    return ghb_cond_val * ghb_k_dict.get('general', 1)

obs_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'
special_bids = [
    '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified',
    '7fab534d-fd57-4432-8676-aab4e8c066d2-gw-dipped-i-mAOD-qualified',
    'e4b324b5-60f9-48c2-9d64-d89d22a5305e-gw-dipped-i-mAOD-qualified',
]

obs_wells_config = [
    {'grid': (82, 1), 'borehole_id': special_bids[0]},
    {'grid': (60, 93), 'borehole_id': special_bids[1]},
    {'grid': (76, 60), 'borehole_id': special_bids[2]},
]
obs_grids = [w['grid'] for w in obs_wells_config]
radius = 6

def is_near_obs(r, c, obs_grids, radius):
    for wr, wc in obs_grids:
        if abs(r - wr) <= radius and abs(c - wc) <= radius:
            return True
    return False

special_cells = []
general_cells = []
for _, cell in boundary_df.iterrows():
    r, c = int(cell['row']), int(cell['col'])
    if is_near_obs(r, c, obs_grids, radius):
        special_cells.append(cell)
    else:
        general_cells.append(cell)

print(f"特殊边界网格: {len(special_cells)}")
print(f"一般边界网格: {len(general_cells)}")

ghb_spd = []
ts_records_special = []
ts_names_special = []

# 一般边界：恒定水头，按网格位置分配 cond
for cell in general_cells:
    r, c = int(cell['row']), int(cell['col'])
    cond = get_ghb_k(r, c, GHB_K, ghb_cond_val)
    ghb_spd.append(((0, r, c), cell['ghb_head'], cond))

# ── 读取参考井（82,1）的完整序列 ──
ref_bid = special_bids[0]
ref_series = None
for f in os.listdir(obs_dir):
    if ref_bid[:20] in f and f.endswith('.csv'):
        ref_obs = pd.read_csv(os.path.join(obs_dir, f))
        ref_obs['date'] = pd.to_datetime(ref_obs['date'])
        ref_obs = ref_obs[ref_obs['date'] >= '2000-01-01']
        ref_obs = ref_obs.set_index('date')
        ref_series = ref_obs['value'].sort_index()
        break

# 特殊边界：完整观测序列，按网格位置分配 cond
for obs_cfg in obs_wells_config:
    bid = obs_cfg['borehole_id']
    wr, wc = obs_cfg['grid']
    
    obs_series = None
    for f in os.listdir(obs_dir):
        if bid[:20] in f and f.endswith('.csv'):
            obs = pd.read_csv(os.path.join(obs_dir, f))
            obs['date'] = pd.to_datetime(obs['date'])
            obs = obs[obs['date'] >= '2000-01-01']
            obs = obs.set_index('date')
            obs_series = obs['value'].sort_index()
            break
    
    if obs_series is None:
        continue
    
    if wr == 76 and wc == 60 and ref_series is not None:
        first_date = obs_series.index[0]
        if first_date > pd.Timestamp('2000-01-01'):
            common_dates = obs_series.index.intersection(ref_series.index)
            if len(common_dates) > 0:
                delta_h = (ref_series.loc[common_dates] - obs_series.loc[common_dates]).mean()
            else:
                delta_h = 17.5
            print(f"  ({wr},{wc}) 观测从 {first_date.date()} 开始，用参考井填充, Δh={delta_h:.1f}m")
            gap = ref_series[ref_series.index < first_date] - delta_h
            obs_series = pd.concat([gap, obs_series]).sort_index()
    
    nearby_cells = [c for c in special_cells 
                    if abs(int(c['row']) - wr) <= radius and abs(int(c['col']) - wc) <= radius]
    
    for cell in nearby_cells:
        r, c = int(cell['row']), int(cell['col'])
        ts_name = f'ghb_special_{r}_{c}'
        ts_names_special.append(ts_name)
        
        cum_time = 0
        prev_date = None
        for date, head in obs_series.items():
            if prev_date is not None:
                cum_time += (date - prev_date).days
            prev_date = date
            ts_records_special.append((ts_name, cum_time, head))
        
        cond = get_ghb_k(r, c, GHB_K, ghb_cond_val)
        ghb_spd.append(((0, r, c), ts_name, cond))

ghb = mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_spd}, boundnames=True, save_flows=True)

# TS 构建
if ts_records_special:
    ts_dict = {}
    for name, t, v in ts_records_special:
        if name not in ts_dict:
            ts_dict[name] = {}
        ts_dict[name][t] = v
    
    all_times = sorted(set(t for name, t, v in ts_records_special))
    ts_data = []
    for t in all_times:
        row = [t]
        for name in ts_names_special:
            if t in ts_dict[name]:
                row.append(ts_dict[name][t])
            else:
                times_list = sorted(ts_dict[name].keys())
                prev_val = None
                for tt in times_list:
                    if tt > t:
                        break
                    prev_val = ts_dict[name][tt]
                row.append(prev_val if prev_val is not None else ts_dict[name][times_list[0]])
        ts_data.append(tuple(row))
    
    if all_times and all_times[0] != 0:
        first_row = list(ts_data[0])
        first_row[0] = 0.0
        ts_data.insert(0, tuple(first_row))
    
    ghb.ts.initialize(
        timeseries=ts_data,
        time_series_namerecord=ts_names_special,
        interpolation_methodrecord=['stepwise'] * len(ts_names_special),
    )

print(f"GHB: {len(ghb_spd)} 单元（一般=恒定, 特殊=完整观测TS, cond按网格指定）")
# # ── GHB（RBF 插值恒定水头，边界观测井附近减小 cond）──
# GHB_DIR = 'GW level'
# ghb_params = pd.read_csv(GHB_DIR+'/ghb_parameters.csv', header=None, index_col=0)
# ghb_cond_val = float(ghb_params.loc['conductance', 1])

# boundary_df = pd.read_csv(GHB_DIR+'/boundary_cells_ghb.csv')

# # 边界观测井位置
# obs_wells = [(82, 1), (76, 60)]
# # 影响半径（网格数）
# radius = 3

# # 为每个边界网格计算是否在观测井附近
# def is_near_obs(r, c, obs_wells, radius):
#     for wr, wc in obs_wells:
#         if abs(r - wr) <= radius and abs(c - wc) <= radius:
#             return True
#     return False

# ghb_spd = []
# for _, cell in boundary_df.iterrows():
#     r, c = int(cell['row']), int(cell['col'])
#     if is_near_obs(r, c, obs_wells, radius):
#         cond = ghb_cond_val * GHB_K['special']  # 减小到 1/10
#     else:
#         cond = ghb_cond_val * GHB_K['general']
#     ghb_spd.append(((0, r, c), cell['ghb_head'], cond))

# ghb = mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_spd}, boundnames=True, save_flows=True)
# print(f"GHB: {len(ghb_spd)} 单元（RBF 插值恒定水头，边界观测井附近 cond×0.1）")
# # ── GHB（RBF 插值恒定水头）──
# GHB_DIR = 'GW level'
# ghb_params = pd.read_csv(GHB_DIR+'/ghb_parameters.csv', header=None, index_col=0)
# ghb_cond_val = float(ghb_params.loc['conductance', 1])

# boundary_df = pd.read_csv(GHB_DIR+'/boundary_cells_ghb.csv')

# ghb_spd = []
# for _, cell in boundary_df.iterrows():
#     ghb_spd.append(((0, int(cell['row']), int(cell['col'])), cell['ghb_head'], ghb_cond_val))

# ghb = mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_spd}, boundnames=True, save_flows=True)
# print(f"GHB: {len(ghb_spd)} 单元（RBF 插值恒定水头）")

# # ── GHB（年均值，不用 TS）──
# GHB_DIR = 'GW level'
# ghb_params = pd.read_csv(GHB_DIR+'/ghb_parameters.csv', header=None, index_col=0)
# ghb_cond_val = float(ghb_params.loc['conductance', 1])

# ts_df = pd.read_csv(GHB_DIR+'/ghb_timeseries.csv')
# annual_mean = ts_df.groupby('ts_name')['head'].mean()

# boundary_df = pd.read_csv(GHB_DIR+'/boundary_cells.csv')
# ghb_spd = []
# for _, cell in boundary_df.iterrows():
#     ts_name = f'ghb_bc_{cell["row"]}_{cell["col"]}'
#     mean_head = annual_mean[ts_name]
#     ghb_spd.append(((0, cell['row'], cell['col']), mean_head, ghb_cond_val * GHB_K))

# ghb = mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_spd}, boundnames=True, save_flows=True)
# print(f"GHB: {len(ghb_spd)} 单元（恒定水头）")
# # ── GHB（从 CSV 读取）── !!! 会报错 !!! 疑似是边界数量太多
# GHB_DIR = 'GW level'
# ghb_params = pd.read_csv(GHB_DIR+'/ghb_parameters.csv', header=None, index_col=0)
# ghb_cond_val = float(ghb_params.loc['conductance', 1])

# ts_df = pd.read_csv(GHB_DIR+'/ghb_timeseries.csv')
# ghb_ts_names = sorted(ts_df['ts_name'].unique())

# # 构建 TS 字典
# ts_dict = {}
# for _, row in ts_df.iterrows():
#     name = row['ts_name']
#     if name not in ts_dict:
#         ts_dict[name] = []
#     ts_dict[name].append((row['time'], row['head']))

# # 对齐时间轴
# all_times = sorted(ts_df['time'].unique())
# ts_data = []
# for t in all_times:
#     row_data = [t]
#     for name in ghb_ts_names:
#         vals = [v for tt, v in ts_dict[name] if tt == t]
#         row_data.append(vals[0] if vals else ts_dict[name][-1][1])
#     ts_data.append(tuple(row_data))

# # GHB spd
# boundary_df = pd.read_csv(GHB_DIR+'/boundary_cells.csv')
# ghb_spd = []
# for _, cell in boundary_df.iterrows():
#     ts_name = f'ghb_bc_{cell["row"]}_{cell["col"]}'
#     ghb_spd.append(((0, cell['row'], cell['col']), ts_name, ghb_cond_val))

# ghb = mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_spd}, boundnames=True, save_flows=True)
# # ===== GHB 的 ts_data 插入 time=0 =====
# if all_times and all_times[0] != 0:
#     first_row = list(ts_data[0])
#     first_row[0] = 0.0
#     ts_data.insert(0, tuple(first_row))
# ghb.ts.initialize(timeseries=ts_data, time_series_namerecord=ghb_ts_names,
#                    interpolation_methodrecord=['stepwise'] * len(ghb_ts_names))
# print(f"GHB: {len(ghb_spd)} 单元")

# ============================================================
# 7. WEL 包（含时间序列）
# ============================================================
borehole_loc = pd.read_csv(os.path.join(WELL_DIR, 'borehole_locations.csv'))
ts_dir = WELL_DIR

ts_dict = {}
all_times = set()
max_days = 0
wel_spd = []
ts_names = []

for _, well in borehole_loc.iterrows():
    bid = str(well['borehole_id'])
    ts_file = os.path.join(ts_dir, f'well_{bid}.csv')
    
    if os.path.exists(ts_file):
        ts_df = pd.read_csv(ts_file)
        dates = pd.to_datetime(ts_df['date'])
        flows = ts_df['abstraction_m3d'].values * 2 #!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
        
        ts_name = f'well_{bid}'
        ts_names.append(ts_name)
        ts_dict[ts_name] = {}
        
        cum_time = 0
        for date, flow in zip(dates, flows):
            cum_time += date.days_in_month
            ts_dict[ts_name][cum_time] = flow # - = 抽水；+ = 注水
            all_times.add(cum_time)
            max_days = max(max_days, cum_time)
        
        wel_spd.append((0, int(well['row']), int(well['col']), ts_name, bid))

# 对齐时间轴
all_times = sorted(all_times)
ts_data = []
for t in all_times:
    row = [t]
    for name in ts_names:
        row.append(ts_dict[name].get(t, ts_dict[name].get(
            min(ts_dict[name].keys(), key=lambda k: abs(k-t)), 0)))
    ts_data.append(tuple(row))

print(f"井匹配: {len(wel_spd)}/{len(borehole_loc)}")
print(f"时间序列: {len(ts_names)} 口井, {len(ts_data)} 个时间点, 总天数: {max_days}")

# 更新 TDIS
# tdis.perioddata.set_data([(max_days, max_days, 1.0)])
tdis.perioddata.set_data([(365, 365, 1.0)])

# WEL 包
wel = mf6.ModflowGwfwel(
    gwf,
    stress_period_data={0: wel_spd},
    boundnames=True,
    save_flows=True,
)

# ===== WEL 的 ts_data 插入 time=0 =====
if all_times and all_times[0] != 0:
    first_row = list(ts_data[0])
    first_row[0] = 0.0
    ts_data.insert(0, tuple(first_row))

# 初始化 TS
wel.ts.initialize(
    timeseries=ts_data,
    time_series_namerecord=ts_names,
    interpolation_methodrecord=['stepwise'] * len(ts_names),
)

print(f"WEL: {len(wel_spd)} 口井")

print(f"井匹配: {len(wel_spd)}/{len(borehole_loc)}")
print(f"时间序列: {len(ts_names)} 口井, {len(ts_data)} 个时间点, 总天数: {max_days}")

# ← 加下面这些
print(f"wel_spd 中有 TS 名称的井数: {sum(1 for w in wel_spd if isinstance(w[3], str))}")
print(f"wel_spd 中有数值的井数: {sum(1 for w in wel_spd if not isinstance(w[3], str))}")
print(f"ts_names 数量: {len(ts_names)}")
print(f"前5个 ts_names: {ts_names[:5]}")
print(f"前5个 wel_spd: {wel_spd[:5]}")

# 检查哪些井在 wel_spd 中但不在 ts_names 中
wel_ts_names = [w[3] for w in wel_spd if isinstance(w[3], str)]
not_in_ts = set(wel_ts_names) - set(ts_names)
print(f"在 wel_spd 中但不在 ts_names 中的 TS 名称: {not_in_ts}")
# ============================================================
# 8. 输出控制
# ============================================================
oc = mf6.ModflowGwfoc(
    gwf,
    budget_filerecord="budget.cbc",
    head_filerecord="head.hds",
    saverecord=[("HEAD", "ALL"), ("BUDGET", "ALL")],
)

# ============================================================
# 9. 写入文件
# ============================================================
sim.write_simulation()
print(f"\n✅ 模型文件已生成: {WORKSPACE}")
print(f"  网格: {nrow}×{ncol}")
print(f"  RCH: {len(rch_data)}, RIV: {len(riv_data)}, WEL: {len(wel_spd)}")

# %%
# 试运行
if False:
    import subprocess, os
    
    sim_ws = '1823-1683-gw'
    cwd = os.getcwd()
    os.chdir(sim_ws)
    result = subprocess.run(['mf6', 'gw_river.mfsim'], capture_output=True, text=True)
    os.chdir(cwd)
    
    # 打印所有错误相关行
    for line in result.stdout.split('\n'):
        if 'ERROR' in line.upper() or 'FAIL' in line.upper() or 'STOP' in line.upper():
            print(line)
    
    print("\n=== 最后30行 ===")
    lines = result.stdout.split('\n')
    for line in lines[-30:]:
        print(line)
    
    # %%
    import numpy as np
    import matplotlib.pyplot as plt
    import pandas as pd
    import os
    
    sim_ws = '1823-1683-gw'
    
    # 读水头（365步）
    from flopy.utils import HeadFile
    hds = HeadFile(f'{sim_ws}/head.hds')
    head = hds.get_alldata()  # shape: (365, 1, 125, 173)
    head = head[:, 0, :, :]   # → (365, 125, 173)
    print(f"水头 shape: {head.shape}")
    
    # 读 budget
    from flopy.utils import CellBudgetFile
    cbc = CellBudgetFile(f'{sim_ws}/budget.cbc')
    
    # 画最后一步水头
    fig, ax = plt.subplots(figsize=(10, 8))
    h = head[-1].copy()
    h[idomain[0] == 0] = np.nan
    im = ax.imshow(h, cmap='Blues', origin='lower')
    plt.colorbar(im, ax=ax, label='Head (m)')
    ax.set_title(f'Simulated Groundwater Head (Step {head.shape[0]})')
    ax.set_xlabel('Column')
    ax.set_ylabel('Row')
    plt.show()
    
    # 打印水量平衡
    for name in ['WEL', 'RIV', 'GHB', 'RCH']:
        bud = cbc.get_data(text=name)
        flux = sum(b['q'].sum() for b in bud)
        print(f"{name}: total flux = {flux:.2f} m³/d")
    
    # 与观测水头时间序列对比
    obs_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'
    
    inside_map = {
        '31ee2d1f-df9f-461c-bb77-2aca294250fe-gw-dipped-i-mAOD-qualified': (103, 30),
        '5f1ad9ed-45ff-42fc-b97d-aaff93de1ef0-gw-dipped-i-mAOD-qualified': (100, 25),
        '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified': (82, 1),
        '7fab534d-fd57-4432-8676-aab4e8c066d2-gw-dipped-i-mAOD-qualified': (60, 93),
        'e4b324b5-60f9-48c2-9d64-d89d22a5305e-gw-dipped-i-mAOD-qualified': (76, 60),
    }
    
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # 网格背景
    h = head[-1].copy()
    h[h > 1e10] = np.nan
    im = ax.imshow(h, cmap='Blues', origin='lower', alpha=0.6)
    plt.colorbar(im, ax=ax, label='Head (m)', shrink=0.7)
    
    # 观测井位置
    for bid, (r, c) in inside_map.items():
        ax.scatter(c, r, s=100, c='red', marker='o', edgecolors='black', linewidth=1, zorder=5)
        ax.annotate(bid[:5], (c, r), xytext=(8, 8), textcoords='offset points', 
                    fontsize=8, color='red', fontweight='bold')
    
    ax.set_xlabel('Column')
    ax.set_ylabel('Row')
    ax.set_title('Observation Wells (inside boreholes)')
    plt.tight_layout()
    plt.show()
    
    # 生成时间轴（每天一步，共365天）
    sim_dates = pd.date_range('2000-01-01', periods=head.shape[0], freq='D')
    
    n_boreholes = len(inside_map)
    fig, axes = plt.subplots(n_boreholes, 1, figsize=(14, 3*n_boreholes))
    if n_boreholes == 1:
        axes = [axes]
    
    for i, (bid, (r, c)) in enumerate(inside_map.items()):
        # 模拟水头时间序列
        sim_head = head[:, r, c]
        
        # 找对应的观测文件
        obs_file = None
        for f in os.listdir(obs_dir):
            if bid[:20] in f and f.endswith('.csv'):
                obs_file = os.path.join(obs_dir, f)
                break
        
        if obs_file is None:
            print(f"  [WARN] {bid[:20]}... 无观测文件")
            axes[i].text(0.5, 0.5, f'{bid[:30]}...\n无观测数据', ha='center', va='center', transform=axes[i].transAxes)
            continue
        
        # 读取观测数据
        obs = pd.read_csv(obs_file)
        obs['date'] = pd.to_datetime(obs['date'])
        obs = obs[obs['date'] >= '2000-01-01']
        
        if len(obs) == 0:
            axes[i].text(0.5, 0.5, f'{bid[:30]}...\n2000年后无数据', ha='center', va='center', transform=axes[i].transAxes)
            continue
        
        # 绘制观测值
        axes[i].scatter(obs['date'], obs['value'], s=10, c='blue', alpha=0.6, label='Observed')
        
        # 模拟水头时间序列
        axes[i].plot(sim_dates, sim_head, 'r-', linewidth=1, label='Simulated')
        
        axes[i].set_ylabel('Head (m)')
        axes[i].set_title(f'{bid[:50]}... (row={r}, col={c})')
        axes[i].legend(fontsize=8, loc='upper right')
        axes[i].grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()