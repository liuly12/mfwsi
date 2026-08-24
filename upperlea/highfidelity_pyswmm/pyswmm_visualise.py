# -*- coding: utf-8 -*-
"""
Created on Fri Jun  5 12:52:21 2026

@author: leyan
"""

from pyswmm import Output, NodeSeries, LinkSeries, SubcatchSeries
import numpy as np

def load_results_from_out(out_path):
    """
    用官方高层 API 读取所有结果，干净无污染。
    """
    with Output(out_path) as out:
        times = out.times

        sim_start = times[0] - (times[1] - times[0])
        
        time_stamps = [(t - sim_start).total_seconds() / 3600.0 for t in times]

        # ---- 三种 Series 对象 ----
        nodes = NodeSeries(out)
        links = LinkSeries(out)
        subs = SubcatchSeries(out)

        # ---- 节点水深 + 溢流 ----
        node_depth_log = {}
        node_flood_log = {}
        for nid in out.nodes:
            node_depth_log[nid] = list(nodes[nid].invert_depth.values())
            node_flood_log[nid] = list(nodes[nid].flooding_losses.values())

        # ---- 管道流量 ----
        link_flow_log = {}
        for lid in out.links:
            link_flow_log[lid] = list(links[lid].flow_rate.values())

        # ---- 子汇水区径流 ----
        sc_runoff_log = {}
        for sid in out.subcatchments:
            sc_runoff_log[sid] = list(subs[sid].runoff_rate.values())

    return time_stamps, node_depth_log, node_flood_log, link_flow_log, sc_runoff_log

PARENT_DIR = r'bishops_stortford'#'harlow'
# PARENT_DIR = r'D:\Huawei\Independent\swmmanywhere\successful\crankbrook\my_first_swmm\bbox_1\model_1'
OUTPUT_DIR = PARENT_DIR + r'\results\20260801_174658'#'20260729_205540'
output_file = OUTPUT_DIR + r'\model_1_patched.out'
time_stamps, node_depth_log, node_flood_log, link_flow_log, sc_runoff_log = \
    load_results_from_out(output_file)

# ============================================
# 以下统计摘要代码完全不动，原样保留
# ============================================
print("\n" + "=" * 60)
print("统计摘要")
print("=" * 60)

print("\n【节点最大水深 (m)】")
for node_id, depths in node_depth_log.items():
    if depths and max(depths) > 0.01:
        print(f"  {node_id:12s}: max = {max(depths):.3f}")

print("\n【管道最大流量 (m³/s)】")
for link_id, flows in link_flow_log.items():
    if flows and max(flows) > 0.001:
        print(f"  {link_id:12s}: max = {max(flows):.4f}")

print("\n【子汇水区累计产流体积 (10³ m³)】")
for sub_id, runoffs in sc_runoff_log.items():
    if runoffs:
        total_vol = np.trapezoid(runoffs, time_stamps) / 1000
        print(f"  {sub_id:12s}: {total_vol:.2f} ×10³ m³")

print("\n【节点累计溢流体积 (m³)】")
for node_id, floods in node_flood_log.items():
    if floods and any(f > 0 for f in floods):
        total_flood_vol = np.trapezoid(floods, time_stamps)
        print(f"  {node_id:12s}: {total_flood_vol:.2f} m³")


# %%
import geopandas as gpd
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.colors import Normalize
from pathlib import Path
from shapely.geometry import Point

# ============================================
# 0. 读取空间数据
# ============================================
base_dir = Path(PARENT_DIR)

nodes_gdf   = gpd.read_parquet(base_dir / 'nodes.geoparquet')
edges_gdf   = gpd.read_parquet(base_dir / 'edges.geoparquet')
sc_gdf      = gpd.read_parquet(base_dir / 'subcatchments.geoparquet')

# 坐标查找
node_xy = dict(zip(nodes_gdf['id'].astype(str), zip(nodes_gdf['x'], nodes_gdf['y'])))

# ============================================
# 修复 1: outfall 节点 = 只进不出的节点
# ============================================
from_nodes = set(str(row['u']) for _, row in edges_gdf.iterrows())
to_nodes = set(str(row['v']) for _, row in edges_gdf.iterrows())
outfalls = to_nodes - from_nodes
print(f"排放口节点: {len(outfalls)} 个 — {sorted(outfalls)[:10]}...")

# ============================================
# 空间匹配：outfall 属于哪个 wfdid
# ============================================
cb = gpd.read_file(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\subcatchments.geojson')
cb = cb.set_crs(27700, allow_override=True)

outfall_points = []
for of_id in outfalls:
    if of_id in node_xy:
        x, y = node_xy[of_id]
        outfall_points.append({'outfall_id': of_id, 'geometry': Point(x, y)})

outfall_gdf = gpd.GeoDataFrame(outfall_points, crs=edges_gdf.crs)
if outfall_gdf.crs != cb.crs:
    outfall_gdf = outfall_gdf.to_crs(cb.crs)

outfall_gdf = outfall_gdf.sjoin(cb[['wfdid', 'geometry']], how='left', predicate='within')

wfdid_outfalls = {}
for _, row in outfall_gdf.iterrows():
    wfdid = row['wfdid'] if pd.notna(row['wfdid']) else 'unknown'
    wfdid_outfalls.setdefault(wfdid, []).append(row['outfall_id'])

print("Outfall 归属:")
for wfdid, of_list in sorted(wfdid_outfalls.items()):
    print(f"  {wfdid}: {len(of_list)} outfalls")

# ============================================
# 修复 2: edge_list 提取 — 正确拿到 link_id
# ============================================
edge_list = []
for _, row in edges_gdf.iterrows():
    edge_list.append((
        str(row['u']),          # from
        str(row['v']),          # to
        str(row['id']),         # link_id (如 '180-183')
        row['geometry']         # LineString
    ))
edge_ids = set(e for e in edge_list)

# ============================================
# 修复 3: 子汇水区 ID 带 '-sub' 后缀，需要去掉再匹配
# ============================================
sc_geo = {}
for _, row in sc_gdf.iterrows():
    sid = str(row['id'])
    sc_geo[sid] = row['geometry']        # sid 不带后缀

# 做映射：'768-sub' → '768'
sc_runoff_clean = {}
for sid, runoffs in sc_runoff_log.items():
    clean_id = sid.replace('-sub', '')
    sc_runoff_clean[clean_id] = runoffs

print(f"子汇水区匹配: sc_runoff_log 清理后 {len(sc_runoff_clean)} 个, "
      f"sc_gdf {len(sc_geo)} 个, 交集 {len(set(sc_runoff_clean) & set(sc_geo))}")

# ============================================
# 1. Outfall 总径流 — 所有流向 outfall 的管道流量求和
# ============================================
outfall_total = np.zeros(len(time_stamps))
outfall_pipe_count = 0
for from_n, to_n, lid, geom in edge_list:
    if to_n in outfalls and lid in link_flow_log:
        flows = link_flow_log[lid]
        n = min(len(flows), len(time_stamps))
        outfall_total[:n] += np.abs(flows[:n]) # [l]
        outfall_pipe_count += 1

print(f"流向 outfall 的管道: {outfall_pipe_count} 条")
print(f"outfall 总流峰值: {max(outfall_total)/1e3:.1f} m3/s")

# ============================================
# 2. 管道峰值流量 — 用于线宽映射
# ============================================
link_peak = {}
for lid, flows in link_flow_log.items():
    if flows and max(flows) > 1e-6:
        link_peak[lid] = max(flows) / 1e3 # [m3/s]

# 构建 LineCollection：线宽 = 峰值流量，颜色也随流量变化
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
                                        [0.5, 5]))
            flow_values.append(link_peak[lid])

print(f"有流量的管道段: {len(segments)}")

# ============================================
# 3. 子汇水区累计产流体积
# ============================================
sc_total_vol = {}
for sid, runoffs in sc_runoff_clean.items():
    if runoffs and max(runoffs) > 1e-9:
        vol = np.trapezoid(runoffs, np.array(time_stamps[:len(runoffs)]) * 3600) / 1e3 # [m3]
        if vol > 0:
            sc_total_vol[sid] = vol

print(f"产流的子汇水区: {len(sc_total_vol)} / {len(sc_runoff_clean)}")

# ============================================
# 4. 画图
# ============================================
fig, axes = plt.subplots(2, 2, figsize=(18, 14))

# ---------- 左上：Outfall 总径流 ----------
ax1 = axes[0, 0]
time_stamps_full = [0.0] + time_stamps
outfall_full = [0.0] + (outfall_total / 1e3).tolist()
ax1.fill_between(time_stamps_full, outfall_full, alpha=0.3, color='steelblue')
ax1.plot(time_stamps_full, outfall_full, color='steelblue', linewidth=1.5)
ax1.set_xlabel('Time (h)')
ax1.set_ylabel('Total Outfall Flow (m3/s)')
ax1.set_title(f'Total Outfall Discharge — {outfall_pipe_count} pipes → {len(outfalls)} outfalls')
ax1.grid(True, alpha=0.3)

# ---------- 右上：管网流量 — 蓝→红 diverging colormap + 线宽对比加强 ----------
ax2 = axes[0, 1]
if segments:
    norm2 = Normalize(vmin=min(flow_values), vmax=max(flow_values))
    lw_min, lw_max = 0.3, 6
    linewidths = [np.interp(v, [min(flow_values), max(flow_values)], [lw_min, lw_max])
                  for v in flow_values]
    
    lc = LineCollection(segments, linewidths=linewidths, cmap='coolwarm',
                        norm=norm2, alpha=0.85, capstyle='round')
    lc.set_array(np.array(flow_values))
    ax2.add_collection(lc)
    cbar2 = plt.colorbar(lc, ax=ax2, label='Peak Flow (m³/s)', shrink=0.8)
    
    for of_id in outfalls:
        if of_id in node_xy:
            x, y = node_xy[of_id]
            ax2.scatter(x, y, c='#dc143c', s=8, zorder=5, marker='s', edgecolors='none')
ax2.autoscale()
ax2.set_aspect('equal')
ax2.set_xlabel('X (m)')
ax2.set_ylabel('Y (m)')
ax2.set_title('Pipe Network — line width & color ∝ peak flow')

# ---------- 左下：子汇水区 — 加细边框让边界可辨 ----------
ax3 = axes[1, 0]
patches = []
patch_vols = []
for sid, vol in sc_total_vol.items():
    geo = sc_geo.get(sid)
    if geo is None:
        continue
    if geo.geom_type == 'Polygon':
        patches.append(MplPolygon(list(geo.exterior.coords), closed=True))
        patch_vols.append(vol)
    elif geo.geom_type == 'MultiPolygon':
        for sub_poly in geo.geoms:
            patches.append(MplPolygon(list(sub_poly.exterior.coords), closed=True))
            patch_vols.append(vol)

if patches:
    vmin, vmax = min(patch_vols), max(patch_vols)
    nrm3 = Normalize(vmin=vmin, vmax=vmax)
    pc = PatchCollection(patches, cmap='YlOrRd', alpha=0.85, norm=nrm3,
                         edgecolor='#666666', linewidth=0.15)
    pc.set_array(np.array(patch_vols))
    ax3.add_collection(pc)
    cbar3 = plt.colorbar(pc, ax=ax3, label='Total Runoff Volume (m³)', shrink=0.8)
else:
    ax3.text(0.5, 0.5, 'No subcatchment polygons', ha='center', va='center',
             transform=ax3.transAxes, fontsize=12)
ax3.autoscale()
ax3.set_aspect('equal')
ax3.set_xlabel('X (m)')
ax3.set_ylabel('Y (m)')
ax3.set_title(f'Subcatchment Runoff — {len(sc_total_vol)} / {len(sc_geo)} with runoff')

# ---------- 右下：管网背景线加深 ----------
ax4 = axes[1, 1]
bg_segments = []
for from_n, to_n, lid, geom in edge_list:
    coords = list(geom.coords)
    for i in range(len(coords) - 1):
        bg_segments.append([coords[i], coords[i + 1]])

if bg_segments:
    bg_lc = LineCollection(bg_segments, colors='#b0b0b0', linewidths=0.4, alpha=0.6, zorder=1)
    ax4.add_collection(bg_lc)

flood_x, flood_y, flood_v = [], [], []
for nid, floods in node_flood_log.items():
    if floods and max(floods) > 1e-6:
        total_flood = np.trapezoid(floods, np.array(time_stamps[:len(floods)]) * 3600) / 1e3
        if total_flood > 0 and nid in node_xy:
            x, y = node_xy[nid]
            flood_x.append(x)
            flood_y.append(y)
            flood_v.append(total_flood)

if flood_x:
    scat = ax4.scatter(flood_x, flood_y, c=flood_v, s=30, cmap='Reds',
                       alpha=0.9, edgecolors='k', linewidth=0.3, zorder=3)
    plt.colorbar(scat, ax=ax4, label='Total Flood Volume (m³)', shrink=0.8)
    ax4.set_title(f'Flooded Nodes — {len(flood_x)} nodes')
else:
    ax4.text(0.5, 0.5, 'No Flooding', ha='center', va='center',
             transform=ax4.transAxes, fontsize=14, color='gray')
    ax4.set_title('Flooded Nodes')
ax4.set_xlabel('X (m)')
ax4.set_ylabel('Y (m)')
ax4.autoscale()
ax4.set_aspect('equal')

plt.tight_layout()
plt.savefig(OUTPUT_DIR+'\swmm_spatial_results.png', dpi=200)
plt.show()
# %%
############################################
# 与 middlefidelity 的对比

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import geopandas as gpd
from shapely.geometry import Point

# ============================================================
# 1. 空间匹配：outfall 属于哪个 wfdid
# ============================================================
cb = gpd.read_file(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\subcatchments.geojson')
cb = cb.set_crs(27700, allow_override=True)

# outfall 坐标（从 pyswmm 的 node_xy 中取 outfall 节点）
outfall_points = []
for of_id in outfalls:
    if of_id in node_xy:
        x, y = node_xy[of_id]
        outfall_points.append({'outfall_id': of_id, 'geometry': Point(x, y)})

outfall_gdf = gpd.GeoDataFrame(outfall_points, crs=edges_gdf.crs)
if outfall_gdf.crs != cb.crs:
    outfall_gdf = outfall_gdf.to_crs(cb.crs)
outfall_gdf = outfall_gdf.sjoin(cb[['wfdid', 'geometry']], how='left', predicate='within')

# 按 wfdid 分组 outfall
wfdid_outfalls = {}
for _, row in outfall_gdf.iterrows():
    wfdid = row['wfdid'] if pd.notna(row['wfdid']) else 'unknown'
    wfdid_outfalls.setdefault(wfdid, []).append(row['outfall_id'])

print("Outfall 归属:")
for wfdid, of_list in wfdid_outfalls.items():
    print(f"  {wfdid}: {len(of_list)} outfalls")

# ============================================================
# 2. 读取 middlefidelity 模拟结果
# ============================================================
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
df_parquet = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea.parquet'))

target_date = pd.Timestamp('2000-10-29')
variables = ['storm_discharge.volume', 'cso_overflow.volume']

# 根据 PARENT_DIR 选择城市
if 'bishops' in PARENT_DIR.lower():
    wfdid_list = ['1702', '1820']
    city_name = 'Bishop Stortford'
else:
    wfdid_list = ['1694']
    city_name = 'Harlow'

fig, ax = plt.subplots(figsize=(14, 6))

# HF: 汇总该城市所有 outfall
hf_total = np.zeros(len(time_stamps))
for wfdid in wfdid_list:
    of_list = wfdid_outfalls.get(wfdid, [])
    for of_id in of_list:
        for from_n, to_n, lid, geom in edge_list:
            if to_n == of_id and lid in link_flow_log:
                flows = np.array(link_flow_log[lid])
                n = min(len(flows), len(time_stamps))
                hf_total[:n] += flows[:n]
                break

hf_total = hf_total / 1e3
hf_daily_mean = hf_total.mean()

# MF: 汇总该城市所有 wfdid 的 urban 流量
mid_storm_total = 0
mid_cso_total = 0
for wfdid in wfdid_list:
    urban_node = f'{wfdid}-urbanhydro'
    for var in variables:
        df_var = df_parquet[(df_parquet['node'] == urban_node) & 
                            (df_parquet['variable'] == var)]
        if len(df_var) > 0:
            df_var['time'] = pd.to_datetime(df_var['time'])
            match = df_var[df_var['time'].dt.date == target_date.date()]
            if len(match) > 0:
                val = match['value'].iloc[0] / 86400
                if 'storm' in var:
                    mid_storm_total += val
                else:
                    mid_cso_total += val

mid_total = mid_storm_total + mid_cso_total

# 从结果中读取降雨数据
results = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea_swmm.parquet").set_index('time')

rainfall = results.groupby('node').get_group('1702-datastorage_5min').groupby('variable').get_group('rainfall')
rainfall.index = pd.to_datetime(rainfall.index)

# 画图
fig, (ax0, ax1) = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={'height_ratios': [1, 3]})

# ===== 图0: 降雨 =====
ax0.bar(rainfall.index, rainfall['value'], width=1/288, color='navy', alpha=0.8)
ax0.set_ylabel('Rainfall (mm/h)')
ax0.set_title(f'{city_name} — Rainfall ({target_date.date()})')
ax0.grid(True, alpha=0.3)
ax0.set_xlim(pd.Timestamp(f'{target_date.date()} 00:00:00'), pd.Timestamp(f'{target_date.date()} 23:55:00'))

# ===== 图1: 城市出流 =====
time_stamps_full = [0.0] + time_stamps
hf_full = [0.0] + hf_total.tolist()

ax1.fill_between(time_stamps_full, hf_full, alpha=0.3, color='steelblue')
ax1.plot(time_stamps_full, hf_full, color='steelblue', linewidth=1.5, 
         label=f'High-Fidelity (5min)')

ax1.axhline(y=mid_storm_total, color='orange', linestyle='--', linewidth=1.5,
            label=f'MF storm ({mid_storm_total:.3f} m³/s)')
ax1.axhline(y=mid_cso_total, color='red', linestyle='--', linewidth=1.5,
            label=f'MF cso ({mid_cso_total:.3f} m³/s)')
ax1.axhline(y=mid_total, color='black', linestyle='-', linewidth=2,
            label=f'MF Total ({mid_total:.3f} m³/s)')

ax1.annotate(f'HF peak: {hf_total.max():.2f}\nHF mean: {hf_daily_mean:.2f}', 
             xy=(time_stamps[hf_total.argmax()], hf_total.max()),
             xytext=(time_stamps[hf_total.argmax()]+1, hf_total.max()*0.9),
             fontsize=9, color='steelblue')

ax1.set_xlabel('Time (h)')
ax1.set_ylabel('Flow (m³/s)')
ax1.set_title(f'{city_name} — Urban Discharge ({target_date.date()})')
ax1.legend(fontsize=8)
ax1.grid(True, alpha=0.3)
ax1.set_xlim(0, 24)

plt.tight_layout()
plt.show()

print(f"\n{city_name}:")
print(f"  HF peak={hf_total.max():.3f} m³/s, mean={hf_total.mean():.3f} m³/s")
print(f"  MF storm={mid_storm_total:.3f}, cso={mid_cso_total:.3f}, total={mid_total:.3f} m³/s")# # 3. 对每个有 outfall 的 wfdid 画图
# %%
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

results = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea_swmm.parquet").set_index('time')

# 提取数据
river_flow = results[results['variable'] == 'outflow.volume'].groupby('node').get_group('1820-river')['value'] / 3600
bishop = results.groupby('node').get_group('pyswmm_bishop')['value'] / 1000 / 300

# Harlow 数据
river3_flow = results[results['variable'] == 'inflow.volume'].groupby('node').get_group('1703-river')['value'] / 3600
harlow = results.groupby('node').get_group('pyswmm_harlow')['value'] / 1000 / 300

rainfall = results.groupby('node').get_group('1702-datastorage_5min').groupby('variable').get_group('rainfall')
rainfall.index = pd.to_datetime(rainfall.index)

t0 = pd.Timestamp('2000-10-29 00:00:00')
t_end = pd.Timestamp('2000-10-30 00:00:00')
width = 1/24

fig, (ax0, ax1, ax2) = plt.subplots(3, 1, figsize=(14, 12), gridspec_kw={'height_ratios': [1, 3, 3]})

# ===== 图0: 降雨 =====
ax0.bar(rainfall.index, rainfall['value'], width=1/288, color='navy', alpha=0.8)
ax0.set_ylabel('Rainfall (mm/h)')
ax0.set_title('Rainfall — 5min')
ax0.grid(True, alpha=0.3)
ax0.set_xlim(t0, t_end)

# ===== 图1: 1820 River + Bishop CSO =====
river_hourly = river_flow.resample('h').mean()
bishop_hourly = bishop.resample('h').mean()

ax1.bar(river_hourly.index, river_hourly.values, width=width, align='edge', color='steelblue', alpha=0.8, label='1820 River (1h)')
ax1.bar(bishop_hourly.index, bishop_hourly.values, width=width, align='edge', 
        bottom=river_hourly.values, color='red', alpha=0.6, label='Bishop CSO (1h)')

total_base = np.repeat(river_hourly.values, 12)
bishop_on_bar = total_base + bishop.values
ax1.plot(bishop.index, bishop_on_bar, 'r-', linewidth=0.8, alpha=0.9)

total_hourly = river_hourly.values + bishop_hourly.values
ax1.step(bishop_hourly.index, total_hourly, 'k-', linewidth=2, where='post', label='Total')

ax1.set_ylabel('Flow (m³/s)')
ax1.set_title('1820 River + Bishop CSO')
ax1.legend(loc='upper left')
ax1.grid(True, alpha=0.3)
ax1.set_xlim(t0, t_end)

# ===== 图2: 1703 River - Harlow + Harlow CSO =====
river3_hourly = river3_flow.resample('h').mean()
harlow_hourly = harlow.resample('h').mean()

# 河流减去CSO后的基流
baseflow_hourly = river3_hourly.values - harlow_hourly.values
baseflow_hourly = np.maximum(baseflow_hourly, 0)  # 避免负值

ax2.bar(river3_hourly.index, baseflow_hourly, width=width, align='edge', color='steelblue', alpha=0.8, label='1703 River - Harlow CSO (1h)')
ax2.bar(harlow_hourly.index, harlow_hourly.values, width=width, align='edge', 
        bottom=baseflow_hourly, color='orange', alpha=0.6, label='Harlow CSO (1h)')

# Harlow 5min 折线
base_5min = np.repeat(baseflow_hourly, 12)
harlow_on_bar = base_5min + harlow.values
ax2.plot(harlow.index, harlow_on_bar, 'orange', linewidth=0.8, alpha=0.9)

# 总出流线
ax2.step(river3_hourly.index, river3_hourly.values, 'k-', linewidth=2, where='post', label='Total')

ax2.set_ylabel('Flow (m³/s)')
ax2.set_title('1703 River = (River - Harlow) + Harlow CSO')
ax2.legend(loc='upper left')
ax2.grid(True, alpha=0.3)
ax2.set_xlim(t0, t_end)

plt.tight_layout()
plt.show()



df1 = results[results['variable'] == 'outflow.volume'].groupby('node').get_group('1700-river')['value']# / 3600
df2 = results[results['variable'] == 'outflow.volume'].groupby('node').get_group('1694-river')['value']# / 3600
df3 = results[results['variable'] == 'outflow.volume'].groupby('node').get_group('1822-river')['value']# / 3600
df4 = results[results['variable'] == 'outflow.volume'].groupby('node').get_group('1702-river')['value']# / 3600

river3_flow = results[results['variable'] == 'inflow.volume'].groupby('node').get_group('1703-river')['value']# / 3600
rural = results[results['variable'] == 'surface_runoff.volume'].groupby('node').get_group('1703-ruralhydro')['value'] + results[results['variable'] == 'subsurface_runoff.volume'].groupby('node').get_group('1703-ruralhydro')['value']# / 3600
urban = results[results['variable'] == 'storm_discharge.volume'].groupby('node').get_group('1703-urbanhydro')['value'] + results[results['variable'] == 'cso_overflow.volume'].groupby('node').get_group('1703-urbanhydro')['value']# / 3600

harlow = results.groupby('node').get_group('pyswmm_harlow')['value']# / 1000 / 300
