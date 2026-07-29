# -*- coding: utf-8 -*-
"""
Created on Thu Jun 25 13:40:24 2026

@author: leyan
"""
import os
import pandas as pd
import geopandas as gpd
from matplotlib import pyplot as plt
from shapely.geometry import LineString
from matplotlib.lines import Line2D
import json
import numpy as np

# ============================================================
# 1. 读取数据
# ============================================================

# 读取 subcatchments
cb = gpd.read_file(r"D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\subcatchments.geojson")
cb = cb.set_crs(27700, allow_override=True)
cb['wfdid'] = cb['wfdid'].astype(str)  # ← 统一转字符串

# 读取 parquet（head 结果）
df_parquet = pd.read_parquet(r'D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea.parquet')
df_head = df_parquet[df_parquet['variable'] == 'head'].copy()
df_head['time'] = pd.to_datetime(df_head['time'])

# 读取 json（fluxes 结果）
with open(r'D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea.json', 'r', encoding='utf-8') as f:
    json_data = json.load(f)

# ============================================================
# 2. 计算平均 head
# ============================================================
t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2020-12-31')

df_head_period = df_head[(df_head['time'] >= t_start) & (df_head['time'] <= t_end)]
h_mean = df_head_period.groupby('node')['value'].mean().reset_index()
h_mean.columns = ['node', 'h_mean']
h_mean['wfdid'] = h_mean['node'].str.replace('-gw', '')

# ============================================================
# 3. 计算平均 fluxes（修正版：按双向配对求 net）
# ============================================================
flux_records = []

for node_name, variables in json_data.items():
    if '-gw' not in node_name:
        continue
    
    wfdid1 = node_name.replace('-gw', '')
    
    for var_name, time_dict in variables.items():
        if 'outflow' not in var_name.lower():
            continue
        
        for time_str, flux_dict in time_dict.items():
            if isinstance(flux_dict, dict):
                for neighbor, volume in flux_dict.items():
                    if '-gw' in neighbor:
                        wfdid2 = neighbor.replace('-gw', '')
                        flux_records.append({
                            'time': pd.to_datetime(time_str),
                            'from': wfdid1,
                            'to': wfdid2,
                            'flow': float(volume),
                            'arc': f'{wfdid1}-gw-to-{wfdid2}-gw'
                        })

df_fluxes = pd.DataFrame(flux_records)

# 计算 net flow：按双向配对
if len(df_fluxes) > 0:
    df_fluxes_period = df_fluxes[(df_fluxes['time'] >= t_start) & (df_fluxes['time'] <= t_end)]
    
    # 所有存在的 arc
    all_arcs = df_fluxes_period['arc'].unique()
    all_gw_nodes = sorted(set(df_fluxes_period['from'].unique()) | set(df_fluxes_period['to'].unique()))
    
    net_flows_list = []
    for gw1 in all_gw_nodes:
        for gw2 in all_gw_nodes:
            if gw1 >= gw2:
                continue  # 每对只算一次
            
            arc1 = f'{gw1}-gw-to-{gw2}-gw'
            arc2 = f'{gw2}-gw-to-{gw1}-gw'
            
            flow_1to2 = df_fluxes_period[df_fluxes_period['arc'] == arc1]['flow'].mean() if arc1 in all_arcs else 0
            flow_2to1 = df_fluxes_period[df_fluxes_period['arc'] == arc2]['flow'].mean() if arc2 in all_arcs else 0
            
            if flow_1to2 == 0 and flow_2to1 == 0:
                continue
            
            if flow_1to2 > flow_2to1:
                net_flow = flow_1to2 - flow_2to1
                direction = arc1
            else:
                net_flow = flow_2to1 - flow_1to2
                direction = arc2
            
            if net_flow > 0:
                net_flows_list.append([net_flow, direction])
    
    net_flows = pd.DataFrame(net_flows_list, columns=['net_flow', 'direction'])
    net_flows['wfdid_from'] = net_flows['direction'].str.split('-').str[0]
    net_flows['wfdid_to'] = net_flows['direction'].str.split('-to-').str[1].str.split('-').str[0]
else:
    net_flows = pd.DataFrame(columns=['wfdid_from', 'wfdid_to', 'net_flow', 'direction'])

# ============================================================
# 4. 绘制 head 分布 + fluxes（含边界流量）
# ============================================================
merged = cb.merge(h_mean, on='wfdid', how='left')

variable = 'h_mean'
vmin, vmax = 0, merged[variable].max() * 1.1 if not merged[variable].isna().all() else 140

fig, ax = plt.subplots(1, figsize=(10, 8))

# head 背景
merged.plot(column=variable, cmap='Blues', linewidth=0.8, ax=ax, edgecolor='0.5',
            vmin=vmin, vmax=vmax, legend=True,
            legend_kwds={'label': 'Head [m asl]', 'shrink': 0.6})

# ============================================================
# 4a. fluxes 流向箭头（gw 之间）
# ============================================================
filter_threshold = 0
net_flows_filter = net_flows[net_flows['net_flow'] > filter_threshold] if len(net_flows) > 0 else net_flows

all_flow_values = []  # 收集所有流量值用于统一图例

if len(net_flows_filter) > 0:
    for _, row in net_flows_filter.iterrows():
        arc = row['direction']
        net_flow = row['net_flow']
        all_flow_values.append(net_flow)
        
        wfdid1 = str(arc.split('-')[0])
        wfdid2 = str(arc.split('-to-')[-1].split('-')[0])
        
        try:
            x1 = cb[cb['wfdid'] == wfdid1].geometry.centroid.iloc[0].x
            y1 = cb[cb['wfdid'] == wfdid1].geometry.centroid.iloc[0].y
            x2 = cb[cb['wfdid'] == wfdid2].geometry.centroid.iloc[0].x
            y2 = cb[cb['wfdid'] == wfdid2].geometry.centroid.iloc[0].y
            
            p = LineString([(x1, y1), (x2, y2)])
            ax.plot(*p.xy, c='red', linewidth=net_flow / max(all_flow_values) * 3 if all_flow_values else 1, 
                    zorder=2, alpha=0.6)
            
            x_center = (x1 + x2) / 2
            y_center = (y1 + y2) / 2
            delta_x = (x2 - x1) * 0.05
            delta_y = (y2 - y1) * 0.05
            ax.annotate('', xy=(x_center + delta_x, y_center + delta_y),
                        xytext=(x_center - delta_x, y_center - delta_y),
                        arrowprops=dict(arrowstyle='->', color='red', lw=1.5), va='center')
        except Exception as e:
            print(f"跳过 gw 箭头 {wfdid1} → {wfdid2}: {e}")

# ============================================================
# 4b. 边界流量
# ============================================================
df_boundary = df_parquet[df_parquet['variable'].str.contains('gw_boundary_flux', na=False)].copy()
df_boundary['time'] = pd.to_datetime(df_boundary['time'])

# 手动指定边界 gw 的延伸方向（单位向量，指向流域外）
boundary_direction = {
    '1823': (-1, 0),      # 西
    '1685': (0, 1),       # 北
    '1684': (-0.7, 0.7),  # 西北
    '1894': (0, 1),       # 北
    '1896': (0, 1),       # 北
    '1893': (0, 1),       # 北
    '1895': (0, 1),       # 北
    '1818': (0, 1),       # 北
    '1821': (0, 1),       # 北
    '1704': (0, 1),       # 北
    '1686': (1, 0),       # 东
    '1822': (1, 0),       # 东
    '1697': (1, 0),       # 东
    '1700': (1, 0),       # 东
    '1892': (1, 0),       # 东
    '1820': (0.7, 1),     # 东北
    '1819': (0.7, 1),     # 东北
    '1702': (1, 0.3),     # 东偏北
    '1701': (-0.3, 0.7),  # 北偏西
    '1683': (-1, 0.2),    # 西偏北
    '1695': (0, -1),      # 南
    '1703': (-0.7, -0.7),  # 东南
    '1694': (0.5, -1),    # 南偏东
}

extension_length = 7000

if len(df_boundary) > 0:
    df_boundary_period = df_boundary[(df_boundary['time'] >= t_start) & (df_boundary['time'] <= t_end)]
    boundary_flows = df_boundary_period.groupby('node')['value'].mean()
    boundary_flows = boundary_flows[boundary_flows.abs() > 1e-6]
    
    for node, flow in boundary_flows.items():
        wfdid = node.replace('-gw', '')
        if wfdid not in cb['wfdid'].values:
            continue
        if wfdid not in boundary_direction:
            continue
        
        try:
            x = cb[cb['wfdid'] == wfdid].geometry.centroid.iloc[0].x
            y = cb[cb['wfdid'] == wfdid].geometry.centroid.iloc[0].y
            
            dx, dy = boundary_direction[wfdid]
            norm = np.sqrt(dx**2 + dy**2)
            dx, dy = dx / norm * extension_length, dy / norm * extension_length
            
            if flow > 0:
                # 流入：箭头从外指向 gw
                x_from, y_from = x + dx, y + dy
                x_to, y_to = x, y
            else:
                # 流出：箭头从 gw 指向外
                x_from, y_from = x, y
                x_to, y_to = x + dx, y + dy
            
            abs_flow = abs(flow)
            all_flow_values.append(abs_flow)
            lw = max(abs_flow / max(all_flow_values) * 3, 0.1) if all_flow_values else 1
            
            p = LineString([(x_from, y_from), (x_to, y_to)])
            ax.plot(*p.xy, c='red', linewidth=lw, zorder=2, alpha=0.6)
            
            x_mid = (x_from + x_to) / 2
            y_mid = (y_from + y_to) / 2
            delta_x = (x_to - x_from) * 0.05
            delta_y = (y_to - y_from) * 0.05
            ax.annotate('', xy=(x_mid + delta_x, y_mid + delta_y),
                        xytext=(x_mid - delta_x, y_mid - delta_y),
                        arrowprops=dict(arrowstyle='->', color='red', lw=1.5), va='center')
        except Exception as e:
            print(f"跳过边界箭头 {wfdid}: {e}")
# ============================================================
# 图例（统一红色）
# ============================================================
if all_flow_values:
    vmax_flow = max(all_flow_values)
    custom_lines = [
        Line2D([0], [0], color='red', lw=0.5 * 3),
        Line2D([0], [0], color='red', lw=1.0 * 3),
    ]
    labels = [f'{vmax_flow/2:.0f}', f'{vmax_flow:.0f}']
    ax.legend(custom_lines, labels, title='Flows (m³/d)', loc='lower left', frameon=False, fontsize=8)
ax.axis('off')
ax.set_title(f'{t_start.date()} to {t_end.date()}')
plt.tight_layout()
plt.show()

# %%
# ============================================================
# 5. SGI 计算与对比
# ============================================================
from scipy.stats import norm
from numpy import linspace
import glob
import re

def sgi(series):
    """计算 Standardized Groundwater Index"""
    series = series.copy()
    for month in range(1, 13):
        data = series[series.index.month == month]
        n = data.size
        if n < 3:
            continue
        pmin = 1 / (2 * n)
        pmax = 1 - pmin
        sgi_values = norm.ppf(linspace(pmin, pmax, n))
        series.loc[data.sort_values().index] = sgi_values
    return series

# 读取观测 gw level 数据
obs_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\additional_data_LL\gw_level'
obs_files = [f for f in glob.glob(os.path.join(obs_dir, "*.csv")) 
             if re.match(r'^\d+\.csv$', os.path.basename(f))]
obs_gw = {}
for file in obs_files:
    wfdid = os.path.basename(file).replace('.csv', '')
    obs = pd.read_csv(file, index_col=0)
    obs.index = pd.to_datetime(obs.index, dayfirst=True)
    obs_gw[wfdid] = obs

sgi_metrics = {'r': []}
sgi_wfdids = []

figs_dir_sgi = os.path.join('plots')

for wfdid, obs in obs_gw.items():
    node = f'{wfdid}-gw'
    
    if node not in df_head['node'].unique():
        print(f"  [WARN] {node} 不在模拟结果中，跳过")
        continue
    
    # 观测：取所有钻孔均值
    obs = obs.loc[t_start:t_end].copy()
    obs = obs.interpolate().dropna()
    if len(obs.columns) > 1:
        obs_mean = obs.mean(axis=1)
    else:
        obs_mean = obs.iloc[:, 0]
    obs_mean.name = 'obs'
    
    # 模拟：提取对应 node
    sim = df_head[(df_head['node'] == node) & 
                      (df_head['time'] >= t_start) & 
                      (df_head['time'] <= t_end)].set_index('time')['value']
    
    # 月均
    sim_monthly = sim.groupby(pd.PeriodIndex(sim.index, freq="M")).mean()
    sim_monthly.index = pd.to_datetime(sim_monthly.index.astype(str))
    sim_monthly = sim_monthly[~sim_monthly.index.duplicated()]
    
    obs_monthly = obs_mean.groupby(pd.PeriodIndex(obs_mean.index, freq="M")).mean()
    obs_monthly.index = pd.to_datetime(obs_monthly.index.astype(str))
    obs_monthly = obs_monthly[~obs_monthly.index.duplicated()]
    
    # 对齐
    common_idx = sim_monthly.index.intersection(obs_monthly.index)
    sim_common = sim_monthly.loc[common_idx].copy()
    obs_common = obs_monthly.loc[common_idx].copy()
    
    if len(common_idx) < 12:
        print(f"  [WARN] {wfdid} 公共月份不足 ({len(common_idx)})，跳过")
        continue
    
    # 计算 SGI
    sim_sgi = sgi(sim_common)
    obs_sgi = sgi(obs_common)
    
    # 绘图
    fig, ax = plt.subplots(1, 1, figsize=(14, 4))
    ax.plot(obs_sgi.index, obs_sgi, 'b--', label='Observed SGI', linewidth=2)
    ax.plot(sim_sgi.index, sim_sgi, 'r-', label='Simulated SGI', linewidth=2)
    ax.axhline(y=0, color='grey', linestyle=':', alpha=0.5)
    ax.set_xlim([t_start, t_end])
    ax.set_ylim([-3, 3])
    ax.set_title(f'{wfdid} (boreholes: {len(obs.columns)})', fontsize=14)
    ax.set_ylabel('SGI', fontsize=12)
    ax.legend(fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.set_frame_on(False)
    plt.tight_layout()
    plt.savefig(os.path.join(figs_dir_sgi, f'sgi_{wfdid}.png'), dpi=150)
    plt.close()
    
    # 指标
    r = np.corrcoef(obs_sgi.values, sim_sgi.values)[0, 1]
    sgi_metrics['r'].append(r)
    sgi_wfdids.append(wfdid)
    
    print(f"  {wfdid}: r={r:.3f}")

# ============================================================
# 6. 相关系数空间分布
# ============================================================
sgi_df = pd.DataFrame(sgi_metrics, index=sgi_wfdids)
sgi_df.index.name = 'wfdid'

# 获取有 head 数据的 wfdid
wfdids_with_head = h_mean['wfdid'].unique()

# 筛选 cb
cb_head = cb[cb['wfdid'].isin(wfdids_with_head)]

# 合并 SGI 指标
cb_sgi = cb_head.merge(sgi_df, on='wfdid', how='left')

fig, ax = plt.subplots(figsize=(10, 8))
cb_sgi.plot(column='r', cmap='RdYlBu', linewidth=0.8, ax=ax, edgecolor='0.5',
            vmin=-1, vmax=1, legend=True,
            legend_kwds={'label': 'Correlation (r)', 'shrink': 0.6})
cb_head[~cb_head['wfdid'].isin(sgi_wfdids)].plot(ax=ax, facecolor='none', edgecolor='lightgrey')
ax.axis('off')
ax.set_title('SGI Correlation Coefficient (r)', fontsize=14)
plt.tight_layout()
plt.savefig(os.path.join(figs_dir_sgi, 'sgi_r_map.png'), dpi=300)
plt.close()
# cb_sgi = cb.merge(sgi_df, on='wfdid', how='left')

# fig, ax = plt.subplots(figsize=(10, 8))
# cb_sgi.plot(column='r', cmap='RdYlBu', linewidth=0.8, ax=ax, edgecolor='0.5',
#             vmin=-1, vmax=1, legend=True,
#             legend_kwds={'label': 'Correlation (r)', 'shrink': 0.6})
# cb[~cb['wfdid'].isin(sgi_wfdids)].plot(ax=ax, facecolor='none', edgecolor='lightgrey')
# ax.axis('off')
# ax.set_title('SGI Correlation Coefficient (r)', fontsize=14)
# plt.tight_layout()
# plt.savefig(os.path.join(figs_dir_sgi, 'sgi_r_map.png'), dpi=300)
# plt.close()

sgi_df.to_csv(os.path.join(figs_dir_sgi, 'sgi_metrics.csv'))
print(f"\nSGI 图表保存在: {figs_dir_sgi}")