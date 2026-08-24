# -*- coding: utf-8 -*-
"""
Created on Thu Jun 25 13:40:24 2026

@author: leyan
"""

import os
import pandas as pd
import geopandas as gpd
from matplotlib import pyplot as plt
import numpy as np

# ============================================================
# 1. 读取数据
# ============================================================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'

# 观测流量
val_flows = pd.read_parquet(os.path.join(data_dir, "validation_flows.gzip"))

# 测站、河流、流域
nrfa = gpd.read_file(os.path.join(data_dir, "nrfa.geojson")).set_crs(27700, allow_override=True)
river = gpd.read_file(os.path.join(data_dir, "river.geojson")).set_crs(27700, allow_override=True)
cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)

# 模拟结果
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
df_parquet = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea.parquet'))
df_sim = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
df_sim['time'] = pd.to_datetime(df_sim['time'])

# wfdid → nrfa_id 映射
wfdid_to_nrfa = {
    '1823': '38033', '1685': '38017', '1683': '38018',
    '1701': '38003', '1684': '38012', '1818': '38030',
    '1821': '38004', '1894': '38029', '1704': '38002',
    '1695': '38031', '1703': '38027', '1694': '38007',
    '1822': '38026', '1686': '38028', '1895': '38016',
}

# ============================================================
# 2. 筛选时间范围
# ============================================================
t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2020-12-31')

# ============================================================
# 3. 逐个站点绘图 + 计算指标
# ============================================================
metric_df = pd.DataFrame(index=wfdid_to_nrfa.values(), 
                          columns=['nse', 'rmse', 'r', 'ksg', 'mape', 'pbias'])

figs_dir = os.path.join('plots')

for wfdid, nrfa_id in wfdid_to_nrfa.items():
    sim_node = f'{wfdid}-river'
    
    # 检查模拟数据
    if sim_node not in df_sim['node'].unique():
        print(f"  [WARN] {sim_node} 不在模拟结果中，跳过 {nrfa_id}")
        continue
    
    # 获取观测数据
    obs_data = val_flows[val_flows['nrfa-id'] == nrfa_id]
    if len(obs_data) == 0:
        print(f"  [WARN] {nrfa_id} 不在观测数据中，跳过")
        continue
    
    obs_flow = obs_data.set_index('time')['obs_flow']  # m³/s
    
    # 获取模拟流量 (m³/d → m³/s)
    sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time').loc[t_start:t_end]
    sim_flow = sim_flow['value'] / 86400
    
    # 对齐时间
    common_idx = obs_flow.index.intersection(sim_flow.index)
    obs = obs_flow.loc[common_idx]
    sim = sim_flow.loc[common_idx]
    
    if len(common_idx) < 10:
        print(f"  [WARN] {nrfa_id} ({wfdid}) 公共时间点不足 ({len(common_idx)})，跳过")
        continue
    
    obs_vals = obs.values.ravel()
    sim_vals = sim.values.ravel()
    
    # 计算指标
    nse = 1 - np.sum((obs_vals - sim_vals)**2) / np.sum((obs_vals - obs_vals.mean())**2)
    rmse = np.sqrt(np.mean((obs_vals - sim_vals)**2))
    r = np.corrcoef(obs_vals, sim_vals)[0, 1]
    std_ratio = sim_vals.std() / obs_vals.std() if obs_vals.std() > 0 else 0
    mean_ratio = sim_vals.mean() / obs_vals.mean() if obs_vals.mean() != 0 else 0
    kge = 1 - np.sqrt((r - 1)**2 + (std_ratio - 1)**2 + (mean_ratio - 1)**2)
    mape = np.mean(np.abs((sim_vals - obs_vals) / np.maximum(obs_vals, 1e-6))) * 100
    pbias = np.sum(sim_vals - obs_vals) / np.sum(obs_vals) * 100 if np.sum(obs_vals) != 0 else np.nan
    
    metric_df.loc[nrfa_id] = [nse, rmse, r, kge, mape, pbias]
    
    # 绘图
    fig, ax = plt.subplots(1, 1, figsize=(18, 5))
    ax.scatter(obs.index, obs, s=3, c='blue', label='Observed', zorder=2)    # ← 点
    ax.plot(sim.index, sim, 'r-', label='Simulated', linewidth=1.5, alpha=0.8)
    ax.set_xlim([t_start, t_end])
    ymax = max(obs.max(), sim.max()) * 1.3
    ax.set_ylim([0, ymax])
    ax.set_title(f'{nrfa_id} ({wfdid}-river)  NSE={nse:.3f}  KGE={kge:.3f}  PBIAS={pbias:.1f}%', fontsize=14)
    ax.set_ylabel('Flow (m³/s)', fontsize=12)
    ax.legend(fontsize=12)
    ax.tick_params(labelsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_frame_on(False)
    plt.tight_layout()
    plt.savefig(os.path.join(figs_dir, f'flow_{nrfa_id}.png'), dpi=150)
    plt.close()
    
    print(f"  {nrfa_id} ({wfdid}): NSE={nse:.3f}, KGE={kge:.3f}, PBIAS={pbias:.1f}%")

# ============================================================
# 4. 保存指标
# ============================================================
metric_df = metric_df.dropna(how='all')
stats = pd.DataFrame({
    'nse': [metric_df['nse'].mean(), metric_df['nse'].min(), metric_df['nse'].median(), metric_df['nse'].max()],
    'rmse': [metric_df['rmse'].mean(), metric_df['rmse'].min(), metric_df['rmse'].median(), metric_df['rmse'].max()],
    'r': [metric_df['r'].mean(), metric_df['r'].min(), metric_df['r'].median(), metric_df['r'].max()],
    'ksg': [metric_df['ksg'].mean(), metric_df['ksg'].min(), metric_df['ksg'].median(), metric_df['ksg'].max()],
    'pbias': [metric_df['pbias'].mean(), metric_df['pbias'].min(), metric_df['pbias'].median(), metric_df['pbias'].max()],
}, index=['Mean', 'Min', 'Median', 'Max'])
metric_df_out = pd.concat([metric_df, stats])
metric_df_out.to_csv(os.path.join(figs_dir, 'flow_metrics.csv'))

# ============================================================
# 5. NSE 空间分布图
# ============================================================
# 从模拟结果中提取所有 river 节点的 wfdid
sim_wfdids = sorted(set(
    node.replace('-river', '') 
    for node in df_sim['node'].unique() 
    if '-river' in node
))

cb_upper = cb[cb['wfdid'].isin(sim_wfdids)]

nrfa_filtered = nrfa[nrfa['id'].isin(metric_df.index)].copy()
nrfa_filtered = nrfa_filtered.set_index('id')
nrfa_filtered['nse'] = metric_df['nse'].round(2)
nrfa_filtered = nrfa_filtered.reset_index()

# def nse_group(val):
#     if pd.isna(val): return '< 0'
#     if val >= 0.7: return '>= 0.7'
#     if val >= 0.6: return '0.6 - 0.7'
#     if val >= 0.5: return '0.5 - 0.6'
#     if val >= 0.4: return '0.4 - 0.5'
#     if val >= 0: return '0 - 0.4'
#     return '< 0'

# group_colors = {
#     '>= 0.7': 'darkgreen', '0.6 - 0.7': 'green', '0.5 - 0.6': 'lightgreen',
#     '0.4 - 0.5': 'yellow', '0 - 0.4': 'orange', '< 0': 'red',
# }
def nse_group(val):
    if pd.isna(val): return '< 0'
    if val >= 0.7: return '>= 0.7'
    if val >= 0.6: return '0.6 - 0.7'
    if val >= 0.5: return '0.5 - 0.6'
    return '< 0.5'

group_colors = {
    '>= 0.7': 'darkgreen', '0.6 - 0.7': 'green', '0.5 - 0.6': 'lightgreen',
    '< 0.5': 'yellow',
}
nrfa_filtered['group'] = nrfa_filtered['nse'].apply(nse_group)

fig, ax = plt.subplots(figsize=(10, 10))
cb_upper.plot(ax=ax, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)
river.clip(cb_upper).plot(ax=ax, color='blue', linewidth=0.5, zorder=1)

for group, color in group_colors.items():
    subset = nrfa_filtered[nrfa_filtered['group'] == group]
    if len(subset) > 0:
        subset.plot(ax=ax, edgecolor=color, markersize=100, facecolor=color, label=group, zorder=2)

ax.axis('off')
ax.legend(title='NSE', loc='lower left', fontsize=10, title_fontsize=12)
ax.set_title('NSE Spatial Distribution', fontsize=14)
plt.tight_layout()
plt.savefig(os.path.join(figs_dir, 'nse_map.png'), dpi=300)
plt.close()

print(f"\n完成! 图表保存在: {figs_dir}")










df_sim = df_parquet[df_parquet['variable'] == 'inflow.volume'].copy()
df_sim = df_sim[df_sim['node'] == '1895-river'].set_index('time')
df_sim = df_parquet[df_parquet['variable'] == 'surface_runoff.volume'].copy()
df_sim = df_sim[df_sim['node'] == '1683-ruralhydro'].set_index('time')
df_sim.plot()
df_sim = df_parquet[df_parquet['variable'] == 'storm_discharge.volume'].copy()
df_sim = df_sim[df_sim['node'] == '1683-urbanhydro'].set_index('time')
df_sim.plot()

flux_records_gw_river = []
for node_name, variables in json_data.items():
    # 处理 gw → river 和 river → gw
    is_gw = '-gw' in node_name and '-exhead' not in node_name
    is_river = '-river' in node_name
    
    if not (is_gw or is_river):
        continue
    
    # 只看 outflows
    for var_name, time_dict in variables.items():
        if 'outflow' not in var_name.lower():
            continue
        
        for time_str, flux_dict in time_dict.items():
            if isinstance(flux_dict, dict):
                for neighbor, volume in flux_dict.items():
                    if is_gw and '-river' in neighbor:
                        # gw → river
                        flux_records_gw_river.append({
                            'time': pd.to_datetime(time_str),
                            'from': node_name,
                            'to': neighbor,
                            'flow': float(volume),
                            'arc': f'{node_name}-to-{neighbor}'
                        })
                    elif is_river and '-gw' in neighbor:
                        # river → gw
                        flux_records_gw_river.append({
                            'time': pd.to_datetime(time_str),
                            'from': node_name,
                            'to': neighbor,
                            'flow': float(volume),
                            'arc': f'{node_name}-to-{neighbor}'
                        })
df_fluxes_gw_river = pd.DataFrame(flux_records_gw_river)
df_sim = df_fluxes_gw_river[df_fluxes_gw_river['arc'] == '1821-gw-to-1821-river']
df_sim.flow.plot()