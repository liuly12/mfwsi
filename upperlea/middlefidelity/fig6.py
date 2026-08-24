# -*- coding: utf-8 -*-
"""
Created on Thu Aug 20 09:52:35 2026

@author: leyan
"""

import os
import pandas as pd
import geopandas as gpd
from matplotlib import pyplot as plt
import numpy as np
import json
from matplotlib.patches import Patch, Circle
from functools import lru_cache

# ==================== 数据路径 ====================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'
flow_metrics_path = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\plots\generalhead\flow_metrics.csv'

# ==================== 加载共享数据 ====================
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)
cb_upper = cb[cb['wfdid'].isin(upper_lea_wfdid)]

df_parquet = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea.parquet'))
df_sim = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
df_sim['time'] = pd.to_datetime(df_sim['time'])

val_flows = pd.read_parquet(os.path.join(data_dir, "validation_flows.gzip"))
river = gpd.read_file(os.path.join(data_dir, "river.geojson")).set_crs(27700, allow_override=True)
nrfa = gpd.read_file(os.path.join(data_dir, "nrfa.geojson")).set_crs(27700, allow_override=True)

with open(os.path.join(sim_results_dir, 'simulation_results_upper_lea.json'), 'r', encoding='utf-8') as f:
    json_data = json.load(f)

t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2015-12-31')

# ==================== 读取 NSE 指标 ====================
flow_metrics = pd.read_csv(flow_metrics_path, index_col=0)
flow_metrics = flow_metrics.loc[~flow_metrics.index.isin(['Mean', 'Min', 'Median', 'Max'])]

# ==================== 创建画布 ====================
fig = plt.figure(figsize=(11, 12))

gs = fig.add_gridspec(7, 2, height_ratios=[1, 0.25, 0.5, 0.5, 0.25, 0.75, 0.75], width_ratios=[1, 1],
                      hspace=0.0, 
                      wspace=0.15,
                      # left=0.08, right=0.95, top=0.95, bottom=0.05
                      )

ax_a = fig.add_subplot(gs[0, 0])       # 左上：子流域边界
ax_b = fig.add_subplot(gs[2:4, 0])       # 左中：NSE 空间分布图
ax_c1 = fig.add_subplot(gs[2, 1])        # 右中上：流量1695
ax_c2 = fig.add_subplot(gs[3, 1], sharex=ax_c1)  # 右中下：流量1703
ax_d = fig.add_subplot(gs[5:7, 0:2])     # 右下：饼图

# ==================== 图a：子流域边界（左上） ====================
cb_upper.plot(ax=ax_a, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)
ax_a.axis('off')

bounds = cb_upper.total_bounds
x_margin = (bounds[2] - bounds[0]) * 0.02
y_margin = (bounds[3] - bounds[1]) * 0.02
ax_a.set_xlim(bounds[0] - x_margin, bounds[2] + x_margin)
ax_a.set_ylim(bounds[1] - y_margin, bounds[3] + y_margin)

# ==================== 图b：NSE 空间分布图（不画边界） ====================
river.clip(cb_upper).plot(ax=ax_b, color='blue', linewidth=0.5, zorder=1)

nrfa_filtered = nrfa[nrfa['id'].isin(flow_metrics.index)].copy()
nrfa_filtered = nrfa_filtered.set_index('id')
nrfa_filtered['nse'] = flow_metrics['nse'].round(2)
nrfa_filtered = nrfa_filtered.reset_index()

def nse_group(val):
    if pd.isna(val): return '< 0.5'
    if val >= 0.7: return '>= 0.7'
    if val >= 0.6: return '0.6 - 0.7'
    if val >= 0.5: return '0.5 - 0.6'
    return '< 0.5'

group_colors = {
    '>= 0.7': 'darkgreen', '0.6 - 0.7': 'green', '0.5 - 0.6': 'lightgreen',
    '< 0.5': 'yellow',
}
nrfa_filtered['group'] = nrfa_filtered['nse'].apply(nse_group)

for group, color in group_colors.items():
    subset = nrfa_filtered[nrfa_filtered['group'] == group]
    if len(subset) > 0:
        subset.plot(ax=ax_b, edgecolor=color, markersize=80, facecolor=color, label=group, zorder=2)

ax_b.axis('off')
ax_b.legend(title='NSE', loc='lower left', fontsize=8, title_fontsize=9, frameon=False)

# ==================== 图c1/c2：流量对比 ====================
wfdid_to_nrfa = {
    '1695': '38031',
    '1703': '38027',
}

for i, (ax_c, (wfdid, nrfa_id)) in enumerate(zip([ax_c1, ax_c2], wfdid_to_nrfa.items())):
    sim_node = f'{wfdid}-river'
    
    obs_data = val_flows[val_flows['nrfa-id'] == nrfa_id]
    obs_flow = obs_data.set_index('time')['obs_flow']
    sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time').loc[t_start:t_end]
    sim_flow = sim_flow['value'] / 86400
    
    common_idx = obs_flow.index.intersection(sim_flow.index)
    obs = obs_flow.loc[common_idx]
    sim = sim_flow.loc[common_idx]
    
    obs_vals = obs.values.ravel()
    sim_vals = sim.values.ravel()
    nse = 1 - np.sum((obs_vals - sim_vals)**2) / np.sum((obs_vals - obs_vals.mean())**2)
    
    ax_c.scatter(obs.index, obs, s=2, c='blue', label='Observed', zorder=2)
    ax_c.plot(sim.index, sim, 'r-', label='Simulated', linewidth=1, alpha=0.8)
    ax_c.set_xlim([t_start, pd.to_datetime('2016-01-01')])
    ax_c.tick_params(labelsize=8)
    ax_c.grid(True, alpha=0.3, axis='y')
    
    # 去掉上面和右面的边框
    ax_c.spines['top'].set_visible(False)
    ax_c.spines['right'].set_visible(False)
    ax_c.spines['bottom'].set_visible(False)
    ax_c.spines['left'].set_visible(False)
    
    ax_c.text(0.98, 0.95, f'NSE = {nse:.2f}', transform=ax_c.transAxes,
              fontsize=9, ha='right', va='top')

ax_c1.set_ylabel('Flow (m³/s)', fontsize=9)
ax_c1.yaxis.set_label_coords(-0.07, -0.05)

handles, labels = ax_c1.get_legend_handles_labels()
ax_c1.legend(handles, labels, loc='upper left', bbox_to_anchor=(0.5, 1.25), 
             fontsize=8, frameon=False, ncol=2)

plt.setp(ax_c1.get_xticklabels(), visible=False)

# ==================== 图d：组分饼图 ====================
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

river_to_wwtp = {}
for wwtp, river_name in wwtp_discharge.items():
    river_to_wwtp.setdefault(river_name, []).append(wwtp)

up_downstream = [
    ('1823', '1683'), ('1683', '1695'),
    ('1685', '1701'), ('1701', '1695'),
    ('1684', '1818'), ('1893', '1818'), ('1818', '1695'),
    ('1896', '1821'), ('1894', '1821'), ('1821', '1695'),
    ('1892', '1704'), ('1704', '1695'),
    ('1895', '1820'), ('1686', '1820'), ('1820', '1702'),
    ('1819', '1702'), ('1697', '1702'), ('1702', '1703'),
    ('1822', '1703'), ('1700', '1703'), ('1694', '1703'),
]

upstream_map = {}
for up, down in up_downstream:
    upstream_map.setdefault(down, []).append(up)

all_wfdids = set([u for u, d in up_downstream] + [d for u, d in up_downstream])

def extract_component_data(wfdid):
    rural_node = f'{wfdid}-ruralhydro'
    rural = df_parquet[(df_parquet['node'] == rural_node) & 
                       (df_parquet['variable'].isin(['surface_runoff.volume', 'subsurface_runoff.volume']))]
    rural_pivot = rural.pivot_table(index='time', columns='variable', values='value', aggfunc='sum').fillna(0)
    runoffs = rural_pivot.sum(axis=1) if not rural_pivot.empty else pd.Series(0, index=df_sim['time'].unique())
    
    urban_node = f'{wfdid}-urbanhydro'
    urban = df_parquet[(df_parquet['node'] == urban_node) & 
                       (df_parquet['variable'].isin(['storm_discharge.volume', 'cso_overflow.volume']))]
    urban_pivot = urban.pivot_table(index='time', columns='variable', values='value', aggfunc='sum').fillna(0)
    stormwater = urban_pivot.sum(axis=1) if not urban_pivot.empty else pd.Series(0, index=df_sim['time'].unique())
    
    baseflow_series = pd.Series(0.0, index=df_sim['time'].unique())
    gw_node = f'{wfdid}-gw'
    if gw_node in json_data:
        for var_name, time_dict in json_data[gw_node].items():
            if 'external_outflows' in var_name.lower():
                for time_str, flux_dict in time_dict.items():
                    if isinstance(flux_dict, dict):
                        t = pd.to_datetime(time_str)
                        target_key = f'{wfdid}-river'
                        if target_key in flux_dict and t in baseflow_series.index:
                            baseflow_series[t] = float(flux_dict[target_key])
    
    wastewater_series = pd.Series(0.0, index=df_sim['time'].unique())
    for wwtp in river_to_wwtp.get(f'{wfdid}-river', []):
        wwtp_data = df_parquet[(df_parquet['node'] == wwtp) & 
                               (df_parquet['variable'].isin(['treated_effluent.volume', 'bypass.volume']))]
        if not wwtp_data.empty:
            wwtp_pivot = wwtp_data.pivot_table(index='time', columns='variable', values='value', aggfunc='sum').fillna(0)
            wastewater_series = wastewater_series.add(wwtp_pivot.sum(axis=1), fill_value=0)
    
    return runoffs, baseflow_series, stormwater, wastewater_series

@lru_cache(maxsize=None)
def compute_flow_composition(wfdid):
    runoffs, baseflow, stormwater, wastewater = extract_component_data(wfdid)
    for up in upstream_map.get(wfdid, []):
        up_r, up_b, up_s, up_w = compute_flow_composition(up)
        runoffs = runoffs + up_r
        baseflow = baseflow + up_b
        stormwater = stormwater + up_s
        wastewater = wastewater + up_w
    return runoffs, baseflow, stormwater, wastewater

composition_results = {}
for wfdid in all_wfdids:
    runoffs, baseflow, stormwater, wastewater = compute_flow_composition(wfdid)
    total = runoffs + baseflow + stormwater + wastewater
    composition_results[wfdid] = {
        'runoffs': runoffs.sum() / 86400, 'baseflow': baseflow.sum() / 86400,
        'stormwater': stormwater.sum() / 86400, 'wastewater': wastewater.sum() / 86400,
        'total': total.sum() / 86400,
    }

cb_comp = cb[cb['wfdid'].isin(all_wfdids)]

x_min_bounds = cb_comp.geometry.bounds.minx.min()
y_min_bounds = cb_comp.geometry.bounds.miny.min()
cb_translated = cb_comp.copy()
cb_translated['geometry'] = cb_translated.geometry.translate(-x_min_bounds, -y_min_bounds)

x_max_trans = cb_translated.geometry.bounds.maxx.max()
y_max_trans = cb_translated.geometry.bounds.maxy.max()
scale_factor = 100 / max(x_max_trans, y_max_trans)

cb_scaled = cb_translated.copy()
cb_scaled['geometry'] = cb_scaled.geometry.scale(scale_factor, scale_factor, origin=(0, 0))

river_clipped = river.clip(cb_comp)
river_translated = river_clipped.copy()
river_translated['geometry'] = river_translated.geometry.translate(-x_min_bounds, -y_min_bounds)
river_scaled = river_translated.copy()
river_scaled['geometry'] = river_scaled.geometry.scale(scale_factor, scale_factor, origin=(0, 0))

river_scaled.plot(ax=ax_d, color='blue', linewidth=0.6, zorder=1, alpha=0.25)
cb_scaled.plot(ax=ax_d, facecolor='none', edgecolor='gray', linewidth=0.6, zorder=1, alpha=0.25)

cb_centroid = cb_scaled.copy()
cb_centroid['geometry'] = cb_centroid.geometry.centroid

x_coords = cb_centroid.geometry.x
y_coords = cb_centroid.geometry.y
x_min_data, x_max_data = x_coords.min(), x_coords.max()
y_min_data, y_max_data = y_coords.min(), y_coords.max()

max_total = max(v['total'] for v in composition_results.values())

pie_size_min = 1.5
pie_size_max = 5.0

for idx, row in cb_centroid.iterrows():
    wfdid = row['wfdid']
    if wfdid not in composition_results:
        continue
    comp = composition_results[wfdid]
    x, y = row.geometry.x, row.geometry.y
    
    if max_total > 0:
        radius_ratio = np.sqrt(comp['total'] / max_total)
    else:
        radius_ratio = 0
    pie_size = pie_size_min + (pie_size_max - pie_size_min) * radius_ratio
    
    sizes = [comp['runoffs'], comp['baseflow'], comp['stormwater'], comp['wastewater']]
    colors = ['lightgreen', 'blue', 'gray', 'black']
    non_zero = [(s, c) for s, c in zip(sizes, colors) if s > 0]
    if non_zero:
        ax_d.pie([s for s, c in non_zero], colors=[c for s, c in non_zero], 
                 radius=pie_size, center=(x, y))

# 图例
legend_elements = [
    Patch(facecolor='lightgreen', label='Runoff'),
    Patch(facecolor='blue', label='Baseflow'),
    Patch(facecolor='gray', label='Stormwater'),
    Patch(facecolor='black', label='Wastewater'),
]

totals = [v['total'] for v in composition_results.values()]
n_days = len(df_sim['time'].unique())
totals_daily = [t / n_days for t in totals]
min_total = min(totals_daily)
max_total = max(totals_daily)

def round_to_nice(x):
    import math
    if x == 0:
        return 0
    magnitude = 10 ** math.floor(math.log10(x))
    for factor in [1, 2, 5, 10]:
        if x / (factor * magnitude) < 1.5:
            return factor * magnitude
    return 10 * magnitude

min_nice = round_to_nice(min_total)
max_nice = round_to_nice(max_total)
mid_nice = round_to_nice((min_nice + max_nice) / 2)

# 组分图例（最左边）
legend1 = ax_d.legend(handles=legend_elements, loc='upper left', fontsize=8, 
                      frameon=False, bbox_to_anchor=(-0.2, 1.0),
                      labelspacing=1,      # 图例项之间的垂直间距（默认约0.5）
                      # handlelength=1.5,      # 颜色块的长度
                      # handletextpad=0.5,     # 颜色块和文字之间的间距
                      # columnspacing=1.0     # 列间距（如果多列）
                      )
ax_d.add_artist(legend1)

padding = 12
ax_d.set_xlim(x_min_data - padding * 2, x_max_data + padding)
ax_d.set_ylim(y_min_data - padding, y_max_data + padding)
ax_d.set_aspect('equal')

# 大小图例数据
legend_vals = [min_nice, mid_nice, max_nice]
legend_labels = [f'{min_nice:,.0f}', f'{mid_nice:,.0f}', f'{max_nice:,.0f}']

legend_x_data = x_min_data - padding + 2
legend_spacing = pie_size_max * 2.5

for i, (val, label) in enumerate(zip(legend_vals, legend_labels)):
    radius_ratio = np.sqrt(val / max_nice)
    r = pie_size_min + (pie_size_max - pie_size_min) * radius_ratio  # 与图上完全相同的半径
    
    y_pos = y_max_data - i * legend_spacing# - 10
    circle = Circle((legend_x_data, y_pos), radius=r, 
                    facecolor='gray', alpha=0.5, edgecolor='none',
                    transform=ax_d.transData, clip_on=False)  # clip_on=False 允许画在轴外
    ax_d.add_patch(circle)
    ax_d.text(legend_x_data + r + 1, y_pos, label, 
              fontsize=8, va='center', ha='left', clip_on=False)

ax_d.text(legend_x_data, y_max_data,# + legend_spacing * 0.6, 
          'Flow [m³/d]', fontsize=8, va='bottom', ha='left', clip_on=False)

# ==================== 保存 ====================
os.makedirs(figs_dir, exist_ok=True)
plt.savefig(os.path.join(figs_dir, 'combined_figure.png'), dpi=300, bbox_inches='tight')
plt.show()

print(f"\n完成! 图表保存在: {figs_dir}")