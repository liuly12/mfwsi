# -*- coding: utf-8 -*-
"""
Created on Thu Aug 20 09:52:35 2026

@author: leyan
"""
# extract_gw_data.py - 在 flopy 环境运行
import os
import pandas as pd
import numpy as np
import json
import flopy
import flopy.utils.binaryfile as bf

# ==================== 输出目录 ====================
output_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_gw\gw_comparison_data'
os.makedirs(output_dir, exist_ok=True)

# ==================== 模型配置 ====================
WORKSPACES = {
    'base': r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw',
    'doublewell': r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw-doublewell'
}

print("加载模型...")
models = {}
for name, ws in WORKSPACES.items():
    sim = flopy.mf6.MFSimulation.load(sim_ws=ws, verbosity_level=0)
    gwf = sim.get_model('gwf1')
    headobj = bf.HeadFile(os.path.join(ws, "head.hds"))
    times = headobj.get_times()
    head_all = headobj.get_alldata()
    if head_all.ndim == 4:
        head_all = head_all[:, 0, :, :]
    head_all[(head_all > 1e10) | (head_all < -1e10)] = np.nan
    
    # RIV 数据
    riv_pkg = gwf.get_package('riv')
    riv_spd = riv_pkg.stress_period_data.array[0]
    riv_data = []
    for i in range(len(riv_spd)):
        cellid = riv_spd['cellid'][i]
        riv_data.append({
            'row': cellid[1], 'col': cellid[2],
            'stage': riv_spd['stage'][i],
            'rbot': riv_spd['rbot'][i],
        })
    
    # WEL 数据
    wel_pkg = gwf.get_package('wel')
    wel_spd = wel_pkg.stress_period_data.array[0]
    wel_data = []
    for i in range(len(wel_spd)):
        cellid = wel_spd['cellid'][i]
        wel_data.append({'row': cellid[1], 'col': cellid[2], 'q': wel_spd['q'][i]})
    
    models[name] = {
        'head_mean': np.nanmean(head_all, axis=0),
        'head_all': head_all,
        'riv_data': riv_data,
        'wel_data': wel_data,
        'nrow': gwf.modelgrid.nrow, 'ncol': gwf.modelgrid.ncol,
        'delr': float(gwf.modelgrid.delr[0]), 'delc': float(gwf.modelgrid.delc[0]),
    }

# ==================== 计算累积抽水量（base模型前5井位） ====================
print("计算累积抽水量...")
cbb = bf.CellBudgetFile(os.path.join(WORKSPACES['base'], "budget.cbc"))
wel_budget = cbb.get_data(text='WEL')
wel_flux_by_cell = {}
for t_step in wel_budget:
    for j in range(len(t_step['node'])):
        node_id = t_step['node'][j]
        key = np.unravel_index(node_id - 1, (models['base']['nrow'], models['base']['ncol']))
        wel_flux_by_cell[key] = wel_flux_by_cell.get(key, 0) + t_step['q'][j]

for w in models['base']['wel_data']:
    w['total_q'] = wel_flux_by_cell.get((w['row'], w['col']), 0)

wel_base_sorted = sorted(models['base']['wel_data'], key=lambda x: abs(x.get('total_q', 0)), reverse=True)
top5_wells = wel_base_sorted[:5]

# ==================== 保存数据 ====================
print("保存数据...")

# 1. head_mean（平面图）
for name, model in models.items():
    np.save(os.path.join(output_dir, f'head_mean_{name}.npy'), model['head_mean'])
    np.save(os.path.join(output_dir, f'head_all_{name}.npy'), model['head_all'])

# 2. riv_data
for name, model in models.items():
    riv_df = pd.DataFrame(model['riv_data'])
    riv_df.to_csv(os.path.join(output_dir, f'riv_data_{name}.csv'), index=False)

# 3. top5 wells
top5_df = pd.DataFrame([{'row': w['row'], 'col': w['col'], 'total_q': w.get('total_q', 0)} 
                        for w in top5_wells])
top5_df.to_csv(os.path.join(output_dir, 'top5_wells.csv'), index=False)

# 4. 模型元数据
meta = {
    'nrow': models['base']['nrow'],
    'ncol': models['base']['ncol'],
    'delr': models['base']['delr'],
    'delc': models['base']['delc'],
}
with open(os.path.join(output_dir, 'model_meta.json'), 'w') as f:
    json.dump(meta, f, indent=2)

# 5. 河流流量（从parquet提取）
results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
parquet_paths = {
    'base': os.path.join(results_dir, 'simulation_results_upper_lea_gw.parquet'),
    'doublewell': os.path.join(results_dir, 'simulation_results_upper_lea_gw_doublewell.parquet')
}

for name, ppath in parquet_paths.items():
    df = pd.read_parquet(ppath)
    df_sim = df[df['variable'] == 'outflow.volume'].copy()
    df_sim['time'] = pd.to_datetime(df_sim['time'])
    
    for wfdid in ['1683', '1701', '1695']:
        sim_node = f'{wfdid}-river'
        if sim_node in df_sim['node'].unique():
            sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time')
            sim_flow['value'] = sim_flow['value'] / 86400
            sim_flow.to_csv(os.path.join(output_dir, f'river_flow_{name}_{wfdid}.csv'))

# 6. 观测井数据
obs_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'
inside_map = {
    '31ee2d1f-df9f-461c-bb77-2aca294250fe-gw-dipped-i-mAOD-qualified': (103, 30),
    '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified': (82, 1),
}

well_data = {}
for bid, (r, c) in inside_map.items():
    obs_file = None
    for f in os.listdir(obs_dir):
        if bid[:20] in f and f.endswith('.csv'):
            obs_file = os.path.join(obs_dir, f)
            break
    
    if obs_file:
        obs = pd.read_csv(obs_file)
        obs['date'] = pd.to_datetime(obs['date'])
        obs = obs[obs['date'] >= '2000-01-01']
        obs.to_csv(os.path.join(output_dir, f'obs_well_{r}_{c}.csv'), index=False)
        well_data[f'{r}_{c}'] = {'bid': bid, 'row': r, 'col': c}

with open(os.path.join(output_dir, 'well_map.json'), 'w') as f:
    json.dump(well_data, f, indent=2)

print(f"✅ 数据已保存到: {output_dir}")