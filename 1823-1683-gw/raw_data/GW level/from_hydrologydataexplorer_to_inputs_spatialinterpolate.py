# -*- coding: utf-8 -*-
"""
Created on Mon Jul  6 09:06:26 2026

@author: leyan
"""

import os
import glob
import pandas as pd
import matplotlib.pyplot as plt
import geopandas as gpd

# ============================================================
# 1. 读取所有边界外钻孔的 GW level CSV
# ============================================================
borehole_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'
borehole_files = [f for f in glob.glob(os.path.join(borehole_dir, "*.csv")) 
                  if len(os.path.basename(f)) > 25]

borehole_data = {}
for file in borehole_files:
    borehole_id = os.path.basename(file).replace('.csv', '')
    df = pd.read_csv(file)
    df['date'] = pd.to_datetime(df['date'])
    df = df[df['date'] >= '2000-01-01']
    df = df.set_index('date')
    series = df['value']
    # 去重索引（同一天多个值取平均）
    series = series.groupby(series.index).mean()
    borehole_data[borehole_id] = series

print(f"读取 {len(borehole_data)} 个边界钻孔（2000年以后）")

# ============================================================
# 2. 检查时间范围和数据缺失
# ============================================================
for bid, series in borehole_data.items():
    print(f"\n{bid}:")
    print(f"  时间范围: {series.index.min().date()} ~ {series.index.max().date()}")
    print(f"  记录数: {len(series)}")
    print(f"  NaN 数量: {series.isna().sum()} ({series.isna().sum()/len(series)*100:.1f}%)" if len(series) > 0 else "  无数据")
    print(f"  水位范围: {series.min():.2f} ~ {series.max():.2f} m")

# ============================================================
# 3. 绘制所有钻孔时间序列（检查一致性）
# ============================================================
fig, ax = plt.subplots(figsize=(16, 6))

for bid, series in borehole_data.items():
    if len(series) > 0:
        ax.plot(series.index, series.values, label=bid, alpha=0.7, linewidth=0.8)

ax.set_xlabel('Date')
ax.set_ylabel('Groundwater Level (m asl)')
ax.set_title('Boundary Boreholes - GW Level Time Series (2000+)')
ax.legend(bbox_to_anchor=(1.02, 1), loc='upper left', fontsize=7)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()

# ============================================================
# 4. 单独绘制每个钻孔（检查细节）
# ============================================================
n_cols = 3
n_rows = (len(borehole_data) + n_cols - 1) // n_cols
fig, axes = plt.subplots(n_rows, n_cols, figsize=(18, 4*n_rows))
axes = axes.flatten()

for i, (bid, series) in enumerate(borehole_data.items()):
    if len(series) > 0:
        axes[i].scatter(series.index, series.values, s=5, c='blue', alpha=0.6)
        axes[i].set_title(bid, fontsize=9)
        axes[i].set_ylabel('GW Level (m)')
        axes[i].grid(True, alpha=0.3)
    else:
        axes[i].text(0.5, 0.5, f'{bid}\n无数据', ha='center', va='center', transform=axes[i].transAxes)

# 隐藏多余的子图
for j in range(i+1, len(axes)):
    axes[j].set_visible(False)

plt.tight_layout()
plt.show()

# ============================================================
# 5. 检查数据覆盖情况
# ============================================================
all_dates = pd.date_range('2000-01-01', '2020-12-31', freq='D')

# 每月统计有数据的钻孔数
monthly_count = pd.DataFrame(index=pd.date_range('2000-01-01', '2020-12-31', freq='ME'))

for bid, series in borehole_data.items():
    if len(series) > 0:
        series_clipped = series.loc['2000-01-01':'2020-12-31']
        monthly_count[bid] = series_clipped.resample('ME').count()

total_monthly = monthly_count.sum(axis=1)

fig, ax = plt.subplots(figsize=(16, 4))
ax.plot(total_monthly.index, total_monthly.values, 'b-', linewidth=1)
ax.fill_between(total_monthly.index, 0, total_monthly.values, alpha=0.2)
ax.set_xlabel('Date')
ax.set_ylabel('Number of boreholes with data')
ax.set_title('Monthly Data Coverage (2000-2020)')
ax.grid(True, alpha=0.3)
ax.set_ylim(0, len(borehole_data))
plt.tight_layout()
plt.show()

# 缺失严重的钻孔
print("\n数据缺失统计（2000-2020 月均）:")
for bid in monthly_count.columns:
    missing_months = monthly_count[bid].isna().sum() + (monthly_count[bid] == 0).sum()
    total_months = len(monthly_count)
    if missing_months > total_months * 0.1:
        print(f"  {bid[:20]}...: {missing_months}/{total_months} 个月缺失 ({missing_months/total_months*100:.0f}%)")

# ============================================================
# 6. 手动剔除不合理站点
# ============================================================
# 暂未手动剔除

# ============================================================
# 7. 多年月均气候态 → 日值
# ============================================================
monthly_climatology = {}
for bid, series in borehole_data.items():
    if len(series) > 0:
        monthly_clim = series.groupby(series.index.month).mean()
        monthly_climatology[bid] = monthly_clim

full_dates = pd.date_range('2000-01-01', '2020-12-31', freq='D')
borehole_daily = {}

for bid, clim in monthly_climatology.items():
    daily = pd.Series(index=full_dates, dtype=float)
    for month in range(1, 13):
        if month in clim.index:
            daily[full_dates.month == month] = clim.loc[month]
    borehole_daily[bid] = daily

print(f"borehole_daily: {len(borehole_daily)} 个钻孔")
# %%
# ============================================================
# 第二步：GHB 边界 - 所有钻孔均值 + RBF 空间插值
# ============================================================
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.interpolate import RBFInterpolator
import os

# ============================================================
# 1. 读取钻孔位置 + 日值气候态（沿用第一步结果）
# ============================================================
borehole_gdf = gpd.read_file(r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\additional_data_LL\gw_level\borehole_locations.geojson')
borehole_gdf = borehole_gdf.set_crs(27700, allow_override=True)

def extract_borehole_id(uri):
    return uri.split('/')[-1]

borehole_gdf['borehole_id'] = borehole_gdf['@id'].apply(extract_borehole_id)

valid_bids = []
valid_coords = []
for bid in borehole_daily.keys():
    match = borehole_gdf[borehole_gdf['borehole_id'].str.contains(bid[:30], na=False)]
    if len(match) > 0:
        valid_bids.append(bid)
        valid_coords.append([match.geometry.x.iloc[0], match.geometry.y.iloc[0]])

valid_coords = np.array(valid_coords)
print(f"有位置信息的钻孔: {len(valid_bids)}")

# ============================================================
# 过滤不合理站点
keep_mask = [not bid.startswith('5f1ad9ed') for bid in valid_bids]
valid_bids = [bid for bid, keep in zip(valid_bids, keep_mask) if keep]
valid_coords = valid_coords[keep_mask]
print(f"过滤后钻孔: {len(valid_bids)}")

# ============================================================
# 2. 所有钻孔长期均值
# ============================================================
borehole_means = np.array([borehole_daily[bid].mean() for bid in valid_bids])
print(f"钻孔水头均值范围: {borehole_means.min():.1f} ~ {borehole_means.max():.1f} m")

# ============================================================
# 3. 读取网格，找所有外层活跃网格
# ============================================================
cb = gpd.read_file(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\subcatchments.geojson')
cb = cb.set_crs(27700, allow_override=True)
cb_two = cb[cb['wfdid'].isin(['1823', '1683'])]

grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
active_cells = grid_df[grid_df['active']].copy()

xmin_cb, ymin_cb, xmax_cb, ymax_cb = cb_two.total_bounds
cell_size = 200
xmin = np.floor(xmin_cb / cell_size) * cell_size
ymin = np.floor(ymin_cb / cell_size) * cell_size

active_cells['x'] = active_cells['col'] * cell_size + xmin + cell_size / 2
active_cells['y'] = active_cells['row'] * cell_size + ymin + cell_size / 2

nrow = grid_df['row'].max() + 1
ncol = grid_df['col'].max() + 1

idomain = np.zeros((nrow, ncol), dtype=int)
for _, row in active_cells.iterrows():
    idomain[int(row['row']), int(row['col'])] = 1

boundary_cells = []
for _, cell in active_cells.iterrows():
    r, c = int(cell['row']), int(cell['col'])
    neighbors = [(r-1,c), (r+1,c), (r,c-1), (r,c+1)]
    for nr, nc in neighbors:
        if nr < 0 or nr >= nrow or nc < 0 or nc >= ncol:
            boundary_cells.append({'row': r, 'col': c, 'x': cell['x'], 'y': cell['y']})
            break
        if idomain[nr, nc] == 0:
            boundary_cells.append({'row': r, 'col': c, 'x': cell['x'], 'y': cell['y']})
            break

boundary_df = pd.DataFrame(boundary_cells)
print(f"外层活跃网格（边界）: {len(boundary_df)}")

# ============================================================
# 4. RBF 空间插值
# ============================================================
boundary_coords = np.column_stack([boundary_df['x'].values, boundary_df['y'].values])

rbf = RBFInterpolator(valid_coords, borehole_means, kernel='thin_plate_spline')
interpolated_heads = rbf(boundary_coords)

# 确保水头不低于 0
interpolated_heads = np.maximum(interpolated_heads, 0.0)

boundary_df['ghb_head'] = interpolated_heads
print(f"插值水头范围: {interpolated_heads.min():.1f} ~ {interpolated_heads.max():.1f} m")

# ============================================================
# 5. 检查边界水头连续性
# ============================================================
center_x = boundary_df['x'].mean()
center_y = boundary_df['y'].mean()
boundary_df['angle'] = np.arctan2(boundary_df['y'] - center_y, boundary_df['x'] - center_x)
boundary_df_sorted = boundary_df.sort_values('angle')

heads_sorted = boundary_df_sorted['ghb_head'].values
diffs = np.abs(np.diff(heads_sorted))
print(f"\n相邻边界网格水头差异: mean={diffs.mean():.1f}m, max={diffs.max():.1f}m, "
      f"99%分位={np.percentile(diffs, 99):.1f}m")

# ============================================================
# 6. 估算 GHB conductance
# ============================================================
K = 1.0
cell_width = 200
aquifer_thickness = 100
boundary_distance = 2000
ghb_cond = K * cell_width * aquifer_thickness / boundary_distance
print(f"GHB conductance: {ghb_cond:.4f} m²/d")

# ============================================================
# 7. 导出
# ============================================================
output_dir = ''

boundary_df[['row', 'col', 'ghb_head']].to_csv(
    os.path.join(output_dir, 'boundary_cells_ghb.csv'), index=False)

with open(os.path.join(output_dir, 'ghb_parameters.csv'), 'w') as f:
    f.write(f"conductance,{ghb_cond}\n")

print(f"GHB 数据已保存到 {output_dir}/")

# ============================================================
# 8. 可视化
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(16, 6))

ax = axes[0]
ax.scatter(active_cells['x'], active_cells['y'], s=0.5, c='lightgrey', alpha=0.5)
sc = ax.scatter(boundary_df_sorted['x'], boundary_df_sorted['y'], 
                c=heads_sorted, cmap='RdYlBu', s=10)
ax.scatter(valid_coords[:, 0], valid_coords[:, 1], s=40, c='black', marker='^', 
           label=f'Boreholes ({len(valid_bids)})')
cb_two.plot(ax=ax, facecolor='none', edgecolor='red', linewidth=1)
plt.colorbar(sc, ax=ax, label='GHB Head (m)')
ax.set_xlabel('Easting')
ax.set_ylabel('Northing')
ax.set_title('GHB Boundary - RBF Interpolated Mean Head')
ax.legend()
ax.set_aspect('equal')

ax = axes[1]
ax.plot(range(len(heads_sorted)), heads_sorted, 'b-', linewidth=0.8)
ax.set_xlabel('Boundary Cell Index (angle-sorted)')
ax.set_ylabel('GW Head (m asl)')
ax.set_title('RBF Interpolated Mean Head along Boundary')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# %%
# 对于界内的borehole，匹配网格位置
from shapely import Point
# ============================================================
# 2. 区分网格内/外钻孔
# ============================================================
cb = gpd.read_file(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\subcatchments.geojson')
cb = cb.set_crs(27700, allow_override=True)
cb_two = cb[cb['wfdid'].isin(['1823', '1683'])]
cb_two_geom = cb_two.unary_union

inside_bids = []
outside_bids = []
for bid, (x, y) in zip(valid_bids, valid_coords):
    pt = Point(x, y)
    if cb_two_geom.contains(pt):
        inside_bids.append(bid)
    else:
        outside_bids.append(bid)

outside_coords = np.array([valid_coords[valid_bids.index(bid)] for bid in outside_bids])
print(f"网格内钻孔: {len(inside_bids)}, 网格外钻孔: {len(outside_bids)}")

print(f"\n界内钻孔: {len(inside_bids)} 个")

inside_coords_list = []
for bid in inside_bids:
    idx = valid_bids.index(bid)
    inside_coords_list.append(valid_coords[idx])
inside_coords_arr = np.array(inside_coords_list)

inside_matches = []
for i, (bid, (x, y)) in enumerate(zip(inside_bids, inside_coords_arr)):
    col = int((x - xmin) // cell_size)
    row = int((y - ymin) // cell_size)
    
    match = active_cells[(active_cells['row'] == row) & (active_cells['col'] == col)]
    if len(match) > 0:
        matched_row, matched_col = row, col
    else:
        active_cells['dist'] = np.sqrt((active_cells['col'] - col)**2 + (active_cells['row'] - row)**2)
        nearest = active_cells.loc[active_cells['dist'].idxmin()]
        matched_row, matched_col = int(nearest['row']), int(nearest['col'])
    
    inside_matches.append({
        'borehole_id': bid,
        'x': x,
        'y': y,
        'row': matched_row,
        'col': matched_col,
    })

inside_df = pd.DataFrame(inside_matches)

print("\n界内钻孔 → 网格位置映射:")
print("  borehole_id → (row, col)")
for _, row in inside_df.iterrows():
    print(f"  {row['borehole_id']} → ({int(row['row'])}, {int(row['col'])})")
