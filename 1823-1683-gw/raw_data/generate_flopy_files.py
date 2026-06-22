# -*- coding: utf-8 -*-
"""
Created on Sat Jun 20 10:51:21 2026

@author: leyan
"""
import pandas as pd
import numpy as np
from pathlib import Path
from shapely.geometry import Point
from flopy.utils.gridintersect import GridIntersect
import flopy.mf6 as mf6
import os

# ============================================================
# 1. 参数设置（与第一部分一致）
# ============================================================
CELL_SIZE = 200
CRS = 'EPSG:27700'
HK = 1.0
VKA = 1.0
SY = 0.1
SS = 1.0e-4
AQUIFER_THICKNESS = 50
RCH_RATE = 0.0100676

INPUT_DIR = 'raw_data'
WELL_DIR = 'raw_data/well'
WORKSPACE = Path('./1823-1683-gw')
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

# 顶层和底层高程（填充 NaN）
active_grid = grid_df[grid_df['active']]
ztop_val = active_grid['avg_elevation'].median()
ztop = ztop_val if not np.isnan(ztop_val) else 100.0 # 能这么胡乱填充？填充也应该报警吧
zbot = ztop - AQUIFER_THICKNESS

top = np.full((nrow, ncol), ztop)
botm = np.full((nlay, nrow, ncol), zbot)

for _, row in active_grid.iterrows():
    r, c = int(row['row']), int(row['col'])
    if not np.isnan(row['avg_elevation']):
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
strt = np.full((nlay, nrow, ncol), ztop * 0.8)
for _, row in active_grid.iterrows():
    r, c = int(row['row']), int(row['col'])
    if not np.isnan(row['avg_elevation']):
        strt[0, r, c] = row['avg_elevation'] * 0.8

# ============================================================
# 4. 构建 RCH 数据
# ============================================================
rch_data = []
for _, row in active_grid.iterrows():
    r, c = int(row['row']), int(row['col'])
    wfdid = row['wfdid']
    name = f'{wfdid}-ruralhydro'
    rch_data.append(((0, r, c), RCH_RATE, name))

print(f"RCH: {len(rch_data)} 个单元")

# ============================================================
# 5. 构建 RIV 数据
# ============================================================
riv_data = []
for _, row in river_df.iterrows():
    r, c = int(row['row']), int(row['col'])
    stage = row['riverbed'] + row['depth']
    rbot = row['riverbed']
    cond = row['riv_cond']
    name = row['river_name']
    riv_data.append(((0, r, c), stage, cond, rbot, name))

print(f"RIV: {len(riv_data)} 个单元")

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
    perioddata=[(365, 1, 1.0)],  # 临时值
    time_units='days',
)

ims = mf6.ModflowIms(
    sim, print_option="summary",
    outer_dvclose=1e-6, inner_dvclose=1e-6,
    outer_maximum=200, inner_maximum=200, # 500， 300
)

gwf = mf6.ModflowGwf(sim, modelname="gwf1", save_flows=True)

# DIS
dis = mf6.ModflowGwfdis(
    gwf, nlay=nlay, nrow=nrow, ncol=ncol,
    delr=delr, delc=delc, top=ztop, botm=botm[0],
    idomain=idomain,
)

# IC
ic = mf6.ModflowGwfic(gwf, strt=strt)

# NPF
npf = mf6.ModflowGwfnpf(
    gwf, icelltype=1, k=HK, k33=VKA,
    save_specific_discharge=True,
)

# STO
sto = mf6.ModflowGwfsto(
    gwf, sy=SY, ss=SS,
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

# ============================================================
# 7. WEL 包（含时间序列）
# ============================================================
borehole_loc = pd.read_csv(os.path.join(WELL_DIR, 'borehole_locations.csv'))
points = [Point(row.x, row.y) for _, row in borehole_loc.iterrows()]

ix = GridIntersect(gwf.modelgrid)
results = ix.intersect(points)

well_data = []
for i, (_, well) in enumerate(borehole_loc.iterrows()):
    if len(results[i]) > 0:
        cellid = results[i].cellids[0]
        row, col = cellid[0], cellid[1]
        well_data.append({
            'borehole_id': str(well['borehole_id']),
            'wfdid': well['wfdid'],
            'cellid': (0, row, col),
        })

well_df = pd.DataFrame(well_data)
print(f"井匹配: {len(well_df)}/{len(borehole_loc)}")

# 读取时间序列
ts_dir = WELL_DIR
ts_records = []
ts_names = []
max_days = 0

for _, well in well_df.iterrows():
    bid = well['borehole_id']
    ts_file = os.path.join(ts_dir, f'well_{bid}.csv')
    
    if os.path.exists(ts_file):
        ts_df = pd.read_csv(ts_file)
        dates = pd.to_datetime(ts_df['date'])
        flows = ts_df['abstraction_m3d'].values
        
        ts_name = f'well_{bid}'
        ts_names.append(ts_name)
        
        cum_time = 0
        for date, flow in zip(dates, flows):
            cum_time += date.days_in_month
            ts_records.append((ts_name, cum_time, -flow))
        
        max_days = max(max_days, cum_time)

print(f"时间序列: {len(ts_names)} 口井, {len(ts_records)} 条记录, 总天数: {max_days}")

# 更新 TDIS
tdis.perioddata.set_data([(max_days, 1, 1.0)])

# 时间序列包
ts_package = mf6.ModflowUtlts(
    sim,
    timeseries=ts_records,
    time_series_namerecord=ts_names,
    interpolation_methodrecord=['stepwise'] * len(ts_names),
)

# WEL 包
wel_spd = []
for _, well in well_df.iterrows():
    ts_name = f'well_{well["borehole_id"]}'
    if ts_name in ts_names:
        layer, row, col = well['cellid']
        wel_spd.append((layer, row, col, ts_name))

wel = mf6.ModflowGwfwel(
    gwf,
    stress_period_data={0: wel_spd},
    boundnames=True,
    save_flows=True,
)

print(f"WEL: {len(wel_spd)} 口井")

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