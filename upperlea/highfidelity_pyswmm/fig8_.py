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
from matplotlib.collections import LineCollection
from matplotlib.colors import Normalize
from pyswmm import Output, NodeSeries, LinkSeries, SubcatchSeries
from pathlib import Path

# ==================== 数据路径 ====================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'

# ==================== 加载共享数据 ====================
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)
cb_upper = cb[cb['wfdid'].isin(upper_lea_wfdid)]
river = gpd.read_file(os.path.join(data_dir, "river.geojson")).set_crs(27700, allow_override=True)

# ==================== 读取 SWMM 结果函数 ====================
def load_results_from_out(out_path):
    with Output(out_path) as out:
        times = out.times
        sim_start = times[0] - (times[1] - times[0])
        time_stamps = [(t - sim_start).total_seconds() / 3600.0 for t in times]
        nodes = NodeSeries(out)
        links = LinkSeries(out)
        subs = SubcatchSeries(out)
        node_depth_log = {}
        node_flood_log = {}
        for nid in out.nodes:
            node_depth_log[nid] = list(nodes[nid].invert_depth.values())
            node_flood_log[nid] = list(nodes[nid].flooding_losses.values())
        link_flow_log = {}
        for lid in out.links:
            link_flow_log[lid] = list(links[lid].flow_rate.values())
        sc_runoff_log = {}
        for sid in out.subcatchments:
            sc_runoff_log[sid] = list(subs[sid].runoff_rate.values())
    return time_stamps, node_depth_log, node_flood_log, link_flow_log, sc_runoff_log

# ==================== 加载两个城市的 SWMM 结果 ====================
swmm_data = {}

for city in ['bishops_stortford', 'harlow']:
    PARENT_DIR = city
    OUTPUT_DIR = PARENT_DIR + r'\results\20260823_083542' if city == 'bishops_stortford' else PARENT_DIR + r'\results\20260823_083636'
    output_file = OUTPUT_DIR + r'\model_1_patched.out'
    time_stamps, node_depth_log, node_flood_log, link_flow_log, sc_runoff_log = load_results_from_out(output_file)
    
    base_dir = Path(PARENT_DIR)
    nodes_gdf = gpd.read_parquet(base_dir / 'nodes.geoparquet')
    edges_gdf = gpd.read_parquet(base_dir / 'edges.geoparquet')
    sc_gdf = gpd.read_parquet(base_dir / 'subcatchments.geoparquet')
    node_xy = dict(zip(nodes_gdf['id'].astype(str), zip(nodes_gdf['x'], nodes_gdf['y'])))
    
    from_nodes = set(str(row['u']) for _, row in edges_gdf.iterrows())
    to_nodes = set(str(row['v']) for _, row in edges_gdf.iterrows())
    outfalls = to_nodes - from_nodes
    
    edge_list = []
    for _, row in edges_gdf.iterrows():
        edge_list.append((str(row['u']), str(row['v']), str(row['id']), row['geometry']))
    
    link_peak = {}
    for lid, flows in link_flow_log.items():
        if flows and max(flows) > 1e-6:
            link_peak[lid] = max(flows) / 1e3
    
    segments = []
    linewidths = []
    flow_values = []
    for from_n, to_n, lid, geom in edge_list:
        if lid in link_peak and link_peak[lid] > 1e-6:
            coords = list(geom.coords)
            for i in range(len(coords) - 1):
                segments.append([coords[i], coords[i + 1]])
                linewidths.append(np.interp(link_peak[lid], 
                                            [min(link_peak.values()), max(link_peak.values())],
                                            [0.3, 6]))
                flow_values.append(link_peak[lid])
    
    flood_x, flood_y, flood_v = [], [], []
    for nid, floods in node_flood_log.items():
        if floods and max(floods) > 1e-6:
            total_flood = np.trapezoid(floods, np.array(time_stamps[:len(floods)]) * 3600) / 1e3
            if total_flood > 0 and nid in node_xy:
                x, y = node_xy[nid]
                flood_x.append(x)
                flood_y.append(y)
                flood_v.append(total_flood)
    
    bg_segments = []
    for from_n, to_n, lid, geom in edge_list:
        coords = list(geom.coords)
        for i in range(len(coords) - 1):
            bg_segments.append([coords[i], coords[i + 1]])
    
    swmm_data[city] = {
        'node_xy': node_xy,
        'outfalls': outfalls,
        'segments': segments,
        'linewidths': linewidths,
        'flow_values': flow_values,
        'flood_x': flood_x,
        'flood_y': flood_y,
        'flood_v': flood_v,
        'bg_segments': bg_segments,
    }

# ==================== 读取城市范围 ====================
urban_extent = gpd.read_file(os.path.join(figs_dir, 'intersected_urban_extent.geojson'))
bishop_extent = urban_extent.iloc[[-3]].copy()
harlow_extent = urban_extent.iloc[[0, 2, 3, 4]].copy()

# ==================== 读取河流与 SWMM 对比数据 ====================
results_swmm = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea_swmm.parquet").set_index('time')

river_flow = results_swmm[results_swmm['variable'] == 'outflow.volume'].groupby('node').get_group('1820-river')['value'] / 3600
bishop = results_swmm.groupby('node').get_group('pyswmm_bishop')['value'] / 1000 / 300

river3_flow = results_swmm[results_swmm['variable'] == 'inflow.volume'].groupby('node').get_group('1703-river')['value'] / 3600
harlow = results_swmm.groupby('node').get_group('pyswmm_harlow')['value'] / 1000 / 300

rainfall = results_swmm.groupby('node').get_group('1702-datastorage_5min').groupby('variable').get_group('rainfall')
rainfall.index = pd.to_datetime(rainfall.index)

t0 = pd.Timestamp('2000-10-29 00:00:00')
t1 = pd.Timestamp('2000-10-30 00:00:00')

# ==================== 创建画布 ====================
fig = plt.figure(figsize=(11, 12))

gs = fig.add_gridspec(7, 12, height_ratios=[0.5, 0.15, 0.15, 0.3, 0.3, 0.15, 0.75], width_ratios=[1/12]*12,
                      hspace=0, wspace=0,
                      # left=0.08, right=0.95, top=0.95, bottom=0.05
                      )

ax_a = fig.add_subplot(gs[0, 0:6])          # 左上：子流域边界+城市
ax_b = fig.add_subplot(gs[2:7, 0:3])          # 左下：子流域边界+城市
ax_rain = fig.add_subplot(gs[2, 4:12])     # 降雨（横跨4列）
ax_flow1 = fig.add_subplot(gs[3, 4:12], sharex=ax_rain)  # 1820 River + Bishop CSO
ax_flow2 = fig.add_subplot(gs[4, 4:12], sharex=ax_rain)  # 1703 River + Harlow CSO
ax_d1 = fig.add_subplot(gs[6, 4:7])         # bishop 管道流量
ax_d2 = fig.add_subplot(gs[6, 9:12])         # bishop flood volume
# ax_d3 = fig.add_subplot(gs[6, 2])         # harlow 管道流量
# ax_d4 = fig.add_subplot(gs[6, 3])         # harlow flood volume

# 隐藏前两个的x轴标签
plt.setp(ax_rain.get_xticklabels(), visible=False)
plt.setp(ax_flow1.get_xticklabels(), visible=False)

# ==================== 图a：子流域边界 + 城市 ====================
cb_upper.plot(ax=ax_a, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)

high_fidelity_wfdids = ['1895', '1686', '1820', '1819', '1697', '1702', '1822', '1700', '1694', '1703']
cb_hf = cb_upper[cb_upper['wfdid'].isin(high_fidelity_wfdids)]
cb_hf.plot(ax=ax_a, facecolor='red', edgecolor='darkred', linewidth=0.5, alpha=0.4, zorder=2)

ax_a.axis('off')
bounds = cb_upper.total_bounds
x_margin = (bounds[2] - bounds[0]) * 0.02
y_margin = (bounds[3] - bounds[1]) * 0.02
ax_a.set_xlim(bounds[0] - x_margin, bounds[2] + x_margin)
ax_a.set_ylim(bounds[1] - y_margin, bounds[3] + y_margin)

# ==================== 图b：河流 + 城市 ====================
river.clip(cb_hf).plot(ax=ax_b, color='blue', linewidth=0.5, zorder=1)

if len(bishop_extent) > 0:
    bishop_extent.plot(ax=ax_b, facecolor='red', edgecolor='darkred', linewidth=0.5, alpha=0.7, zorder=2)
if len(harlow_extent) > 0:
    harlow_extent.plot(ax=ax_b, facecolor='red', edgecolor='darkred', linewidth=0.5, alpha=0.7, zorder=2)
ax_b.set_aspect('equal')
ax_b.axis('off')
# ==================== 中1：降雨 ====================
ax_rain.bar(rainfall.index, rainfall['value'], width=1/288, color='navy', alpha=0.8)
ax_rain.set_ylabel('Rainfall\n(mm/h)', fontsize=8)
ax_rain.grid(True, alpha=0.3)
ax_rain.tick_params(labelsize=7)
ax_rain.set_xlim(t0, t1)

# ==================== 中2：1820 River + Bishop CSO ====================
river_hourly = river_flow.resample('h').mean()
bishop_hourly = bishop.resample('h').mean()

ax_flow1.bar(river_hourly.index, river_hourly.values, width=1/24, align='edge', 
             color='steelblue', alpha=0.8, label='1820 River')
ax_flow1.bar(bishop_hourly.index, bishop_hourly.values, width=1/24, align='edge', 
             bottom=river_hourly.values, color='red', alpha=0.6, label='Bishop CSO')

total_base = np.repeat(river_hourly.values, 12)
bishop_on_bar = total_base + bishop.values[:len(total_base)]
ax_flow1.plot(bishop.index[:len(total_base)], bishop_on_bar, 'r-', linewidth=0.8, alpha=0.9)

total_hourly = river_hourly.values[:len(bishop_hourly)] + bishop_hourly.values[:len(river_hourly)]
ax_flow1.step(river_hourly.index[:len(total_hourly)], total_hourly, 'k-', linewidth=1.5, 
              where='post', label='Total')

ax_flow1.set_ylabel('Flow (m³/s)', fontsize=8)
ax_flow1.legend(loc='upper right', fontsize=7, frameon=False, ncol=3)
ax_flow1.grid(True, alpha=0.3)
ax_flow1.tick_params(labelsize=7)
ax_flow1.set_ylim([0, max(bishop_on_bar) * 1.25])
# ==================== 中3：1703 River + Harlow CSO ====================
river3_hourly = river3_flow.resample('h').mean()
harlow_hourly = harlow.resample('h').mean()

baseflow_hourly = river3_hourly.values - harlow_hourly.values
baseflow_hourly = np.maximum(baseflow_hourly, 0)

ax_flow2.bar(river3_hourly.index, baseflow_hourly, width=1/24, align='edge', 
             color='steelblue', alpha=0.8, label='1703 River - Harlow CSO')
ax_flow2.bar(harlow_hourly.index, harlow_hourly.values, width=1/24, align='edge', 
             bottom=baseflow_hourly, color='orange', alpha=0.6, label='Harlow CSO')

base_5min = np.repeat(baseflow_hourly, 12)
harlow_on_bar = base_5min + harlow.values[:len(base_5min)]
ax_flow2.plot(harlow.index[:len(base_5min)], harlow_on_bar, 'orange', linewidth=0.8, alpha=0.9)

ax_flow2.step(river3_hourly.index, river3_hourly.values, 'k-', linewidth=1.5, 
              where='post', label='Total')

ax_flow2.set_ylabel('Flow (m³/s)', fontsize=8)
ax_flow2.legend(loc='upper right', fontsize=7, frameon=False, ncol=3)
ax_flow2.grid(True, alpha=0.3)
ax_flow2.tick_params(labelsize=7)
ax_flow2.set_ylim([0, max(harlow_on_bar) * 1.25])
# ==================== 下：四列图 ====================
# d1: bishop 管道流量
# d2: bishop flood volume
# d3: harlow 管道流量
# d4: harlow flood volume

def plot_pipe_flow(ax, city_data, title):
    """画管道流量图"""
    if city_data['bg_segments']:
        bg_lc = LineCollection(city_data['bg_segments'], colors='#b0b0b0', linewidths=0.4, alpha=0.6, zorder=1)
        ax.add_collection(bg_lc)
    
    if city_data['segments']:
        norm = Normalize(vmin=min(city_data['flow_values']), vmax=max(city_data['flow_values']))
        lc = LineCollection(city_data['segments'], linewidths=city_data['linewidths'], cmap='coolwarm',
                            norm=norm, alpha=0.85, capstyle='round', zorder=2)
        lc.set_array(np.array(city_data['flow_values']))
        ax.add_collection(lc)
        cbar = plt.colorbar(lc, ax=ax, shrink=0.8, pad=0.02)
        cbar.ax.tick_params(labelsize=6)
        cbar.set_label('')
    
    # for of_id in city_data['outfalls']:
    #     if of_id in city_data['node_xy']:
    #         x, y = city_data['node_xy'][of_id]
    #         ax.scatter(x, y, c='#dc143c', s=6, zorder=5, marker='s', edgecolors='none')
    
    ax.autoscale()
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, fontsize=8, loc='left')

def plot_flood(ax, city_data, title):
    """画洪水节点图"""
    if city_data['bg_segments']:
        bg_lc = LineCollection(city_data['bg_segments'], colors='#b0b0b0', linewidths=0.4, alpha=0.6, zorder=1)
        ax.add_collection(bg_lc)
        all_coords = np.array(city_data['bg_segments']).reshape(-1, 2)
        ax.set_xlim(all_coords[:, 0].min(), all_coords[:, 0].max())
        ax.set_ylim(all_coords[:, 1].min(), all_coords[:, 1].max())
    
    if city_data['flood_x'] and len(city_data['flood_x']) > 0:
        x = np.array(city_data['flood_x'])
        y = np.array(city_data['flood_y'])
        v = np.array(city_data['flood_v'])
        
        mask = v > 0.01
        x_f, y_f, v_f = x[mask], y[mask], v[mask]
        
        # 按体积从小到大排序
        sort_idx = np.argsort(v_f)
        x_sorted = x_f[sort_idx]
        y_sorted = y_f[sort_idx]
        v_sorted = v_f[sort_idx]
        
        norm = Normalize(vmin=v_f.min(), vmax=v_f.max())
        sizes = np.interp(v_sorted, [v_f.min(), v_f.max()], [10, 200])
        
        # 单个 scatter 调用，matplotlib 按数据顺序绘制
        scat = ax.scatter(x_sorted, y_sorted, s=sizes, c=v_sorted, cmap='Reds',
                          alpha=1.0, edgecolors='none', zorder=3, norm=norm)
        
        cbar = plt.colorbar(scat, ax=ax, shrink=0.8, pad=0.02)
        cbar.ax.tick_params(labelsize=6)
        cbar.set_label('')
    
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(title, fontsize=8, loc='left')

plot_pipe_flow(ax_d1, swmm_data['bishops_stortford'], 'Bishop Pipe Flow')
plot_flood(ax_d2, swmm_data['bishops_stortford'], 'Bishop Flood Volume')
# plot_pipe_flow(ax_d3, swmm_data['harlow'], 'Harlow Pipe Flow')
# plot_flood(ax_d4, swmm_data['harlow'], 'Harlow Flood Volume')

# ==================== 保存 ====================
os.makedirs(figs_dir, exist_ok=True)
plt.savefig(os.path.join(figs_dir, 'figure8.png'), dpi=300, bbox_inches='tight')
plt.show()

# %%
