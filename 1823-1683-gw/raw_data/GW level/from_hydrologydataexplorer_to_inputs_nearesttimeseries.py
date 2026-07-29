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
# 第二步：GHB 边界 - 只用网格外钻孔 + 最近邻赋值
# ============================================================
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import Point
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

# ============================================================
# 3. 计算多年月均气候态（12个值）- 只用外部钻孔
# ============================================================
monthly_clim = {}
for bid in outside_bids:
    monthly = borehole_daily[bid].groupby(borehole_daily[bid].index.month).mean()
    monthly_clim[bid] = monthly

print(f"月均气候态: {len(monthly_clim)} 个外部钻孔")

# ============================================================
# 4. 读取网格，找所有外层活跃网格
# ============================================================
grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
active_cells = grid_df[grid_df['active']].copy()

# 用 cb_two（1823+1683）的坐标范围
xmin_cb, ymin_cb, xmax_cb, ymax_cb = cb_two.total_bounds
cell_size = 200
xmin = np.floor(xmin_cb / cell_size) * cell_size
ymin = np.floor(ymin_cb / cell_size) * cell_size

active_cells['x'] = active_cells['col'] * cell_size + xmin + cell_size / 2
active_cells['y'] = active_cells['row'] * cell_size + ymin + cell_size / 2

nrow = grid_df['row'].max() + 1
ncol = grid_df['col'].max() + 1

# 构建 idomain
idomain = np.zeros((nrow, ncol), dtype=int)
for _, row in active_cells.iterrows():
    idomain[int(row['row']), int(row['col'])] = 1

# 找边界网格：有 inactive 邻居的 active 网格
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
# 5. 每个边界网格匹配最近的外部钻孔
# ============================================================
boundary_coords = np.column_stack([boundary_df['x'].values, boundary_df['y'].values])

nearest_bids = []
nearest_distances = []
for bx, by in boundary_coords:
    distances = np.sqrt((outside_coords[:, 0] - bx)**2 + (outside_coords[:, 1] - by)**2)
    nearest_idx = np.argmin(distances)
    nearest_bids.append(outside_bids[nearest_idx])
    nearest_distances.append(distances[nearest_idx])

boundary_df['borehole'] = nearest_bids
boundary_df['distance'] = nearest_distances

print(f"最近钻孔距离: min={min(nearest_distances):.0f}m, "
      f"max={max(nearest_distances):.0f}m, "
      f"mean={np.mean(nearest_distances):.0f}m")

# ============================================================
# 6. 检查边界水头连续性
# ============================================================
# 按角度排序检查
center_x = boundary_df['x'].mean()
center_y = boundary_df['y'].mean()
boundary_df['angle'] = np.arctan2(boundary_df['y'] - center_y, boundary_df['x'] - center_x)
boundary_df_sorted = boundary_df.sort_values('angle')

jan_heads_sorted = np.array([monthly_clim[bid].loc[1] for bid in boundary_df_sorted['borehole']])

diffs = np.abs(np.diff(jan_heads_sorted))
print(f"\n相邻边界网格水头差异: mean={diffs.mean():.1f}m, max={diffs.max():.1f}m, "
      f"99%分位={np.percentile(diffs, 99):.1f}m")

# ============================================================
# 7. 生成 Time Series（21年，每年12个月）
# ============================================================
days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
days_per_year = sum(days_in_month)
n_years = 21
total_days = days_per_year * n_years

ts_records = []
ts_names = []

for i, (_, cell) in enumerate(boundary_df.iterrows()):
    ts_name = f'ghb_bc_{cell["row"]}_{cell["col"]}'
    ts_names.append(ts_name)
    
    for year in range(n_years):
        cum_time = year * days_per_year
        for month in range(1, 13):
            cum_time += days_in_month[month - 1]
            head = monthly_clim[cell['borehole']].loc[month]
            ts_records.append((ts_name, cum_time, head))

unique_ts = list(set(ts_names))
print(f"Time Series 数: {len(unique_ts)}, 记录数: {len(ts_records)}, 总天数: {total_days}")

# ============================================================
# 8. 估算 GHB conductance
# ============================================================
K = 1.0
cell_width = 200
aquifer_thickness = 50
boundary_distance = 2000
ghb_cond = K * cell_width * aquifer_thickness / boundary_distance
print(f"GHB conductance: {ghb_cond:.4f} m²/d")

# ============================================================
# 9. 导出（CSV 格式，flopy 直接读）
# ============================================================
output_dir = ''

# TS 数据
ts_df = pd.DataFrame(ts_records, columns=['ts_name', 'time', 'head'])
ts_df.to_csv(os.path.join(output_dir, 'ghb_timeseries.csv'), index=False)

# 参数
with open(os.path.join(output_dir, 'ghb_parameters.csv'), 'w') as f:
    f.write(f"conductance,{ghb_cond}\n")
    f.write(f"total_days,{total_days}\n")

# 边界网格信息
boundary_df[['row', 'col', 'borehole', 'distance']].to_csv(
    os.path.join(output_dir, 'boundary_cells.csv'), index=False)

print(f"GHB 数据已保存到 {output_dir}/")

# ============================================================
# 10. 可视化
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(16, 6))

# 空间分布
ax = axes[0]
ax.scatter(active_cells['x'], active_cells['y'], s=0.5, c='lightgrey', alpha=0.5)
sc = ax.scatter(boundary_df_sorted['x'], boundary_df_sorted['y'], 
                c=jan_heads_sorted, cmap='RdYlBu', s=10)
ax.scatter(outside_coords[:, 0], outside_coords[:, 1], s=60, c='black', marker='^', 
           label=f'Outside BH ({len(outside_bids)})')
if len(inside_bids) > 0:
    inside_coords = np.array([valid_coords[valid_bids.index(bid)] for bid in inside_bids])
    ax.scatter(inside_coords[:, 0], inside_coords[:, 1], s=40, c='green', marker='o', 
               label=f'Inside BH ({len(inside_bids)})')
cb_two.plot(ax=ax, facecolor='none', edgecolor='red', linewidth=1)
plt.colorbar(sc, ax=ax, label='Jan Head (m)')
ax.set_xlabel('Easting')
ax.set_ylabel('Northing')
ax.set_title('GHB Boundary - January Head')
ax.legend()
ax.set_aspect('equal')

# 剖面（按角度排序）
ax = axes[1]
ax.plot(range(len(jan_heads_sorted)), jan_heads_sorted, 'b-', linewidth=0.8)
ax.set_xlabel('Boundary Cell Index (angle-sorted)')
ax.set_ylabel('GW Head (m asl)')
ax.set_title('January Mean Head along Boundary')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# ── 单独：所有外部钻孔月均气候态 ──
months = range(1, 13)
fig, ax = plt.subplots(figsize=(14, 6))
for bid in outside_bids:
    ax.plot(months, [monthly_clim[bid].loc[m] for m in months], 
            'o-', markersize=3, linewidth=0.8, alpha=0.6, label=bid[:30])
ax.set_xlabel('Month')
ax.set_ylabel('GW Head (m asl)')
ax.set_title(f'Monthly Climatology - All {len(outside_bids)} Outside Boreholes')
ax.set_xticks(months)
ax.legend(fontsize=6, ncol=2, loc='upper right')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()

# %%
# 对于界内的borehole，匹配网格位置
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

# # 可视化界内钻孔位置
# fig, ax = plt.subplots(figsize=(10, 8))
# cb_two.plot(ax=ax, facecolor='lightblue', edgecolor='black', alpha=0.3)
# ax.scatter(active_cells['x'], active_cells['y'], s=0.5, c='lightgrey', alpha=0.3)
# ax.scatter(inside_coords_arr[:, 0], inside_coords_arr[:, 1], s=50, c='green', marker='o', 
#            label=f'Inside BH ({len(inside_bids)})')
# ax.scatter(outside_coords[:, 0], outside_coords[:, 1], s=30, c='black', marker='^', 
#            label=f'Outside BH ({len(outside_bids)})', alpha=0.5)
# ax.set_xlabel('Easting')
# ax.set_ylabel('Northing')
# ax.set_title(f'Boreholes: {len(inside_bids)} Inside + {len(outside_bids)} Outside')
# ax.legend()
# ax.set_aspect('equal')
# plt.tight_layout()
# plt.show()