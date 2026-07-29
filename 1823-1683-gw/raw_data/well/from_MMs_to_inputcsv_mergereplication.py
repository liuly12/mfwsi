# -*- coding: utf-8 -*-
"""
Created on Tue Jul  7 10:13:25 2026

@author: leyan
"""
import os
import pandas as pd
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt

data_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
# read whole HERT abstraction data
data_full = pd.read_csv('HERT_time_series.csv')
# read upper lee indicating sheet
upperlee_ind = pd.read_excel(open('gw_abstractions.xlsx', 'rb'),
              sheet_name='UpperLee_GWABS')
points_XY1 = upperlee_ind[['Hert_No', 'Easting', 'Northing']].set_index('Hert_No')
upperlee_ind = upperlee_ind[['wfdid', 'wb_id', 'wb_name']].drop_duplicates().set_index('wfdid')
upperlee_ind.index = upperlee_ind.index.astype('str')

# transform into geodataframe - only those unknown points
data_full['Upper_Lee'] = data_full['Upper_Lee'].fillna('Unknown')
points = data_full.groupby('Upper_Lee').get_group('Unknown')
points = points[['Hert_No', 
              'Hert_ID', 
              'Name', 
              'Licence No',	
              'Point ID',	
              'Licence Purpose Code',
              'Owner',	
              'Thames SPZ Code',	
              'Licence Effective Start Where Known',	
              'Licence Effective End (Up to 31 Dec 2015)',	
              'X', 
              'Y',
              'Upper_Lee']]
points_XY2 = points[['Hert_No', 'X', 'Y']].set_index('Hert_No')
points = gpd.GeoDataFrame(
    points, geometry=gpd.points_from_xy(points.X, points.Y), crs="EPSG:27700"
)
# read catchment shapefile
catchment_path = data_path
cb = gpd.read_file(os.path.join(catchment_path, "subcatchments.geojson"))
cb = cb.set_crs(27700, allow_override=True)
cb = cb[['wfdid', 'wb_id', 'geometry']]

# intersect
points = points.sjoin(cb)

# extract only the data
data = data_full[data_full.columns[27:]]
data = data.T
data.columns = data_full['Hert_No'].values
data = data.reset_index()
data['index'] = pd.to_datetime(data['index'], format='%Y/%m/%d')
data['index'] = data['index'].apply(lambda x: x.strftime('%Y-%m'))
data = data.set_index('index')

def calculate_similarities(df):
    cols = df.columns
    df_return = df.copy()
    for i in range(len(cols)):
        col = cols[i]
        series = df[col]
        df_rest = df.drop(col, axis=1)
        no_series = len(series)
        for j in range(i+1, len(cols)):
            col_rest = cols[j]
            series_rest = df_rest[col_rest]
            similarity = 1 - series.compare(series_rest)['other'].count() / no_series
    return df_return

# assemble the dataframe
l = []
disaggregate_abs = {}
data_2000 = data.loc['2000-01':]

for wfdid in cb['wfdid']:
    if wfdid in upperlee_ind.index:
        wb_name = upperlee_ind.loc[wfdid, 'wb_name']
        points_wfdid = data_full.groupby('Upper_Lee').get_group(wb_name).index
        data_wfdid = data_2000[points_wfdid]
        disaggregate_abs[wfdid] = calculate_similarities(data_wfdid)
        data_wfdid = calculate_similarities(data_wfdid).sum(axis=1)
    else:
        data_wfdid = pd.Series(data=0, index=data_2000.index)
        disaggregate_abs[wfdid] = pd.DataFrame()
    l.append(data_wfdid)

abstractions = pd.concat(l, axis=1)
abstractions.columns = cb['wfdid'].to_list()
abstractions *= -1
abstractions.index.name = 'Date'

# %%
# 创建active_boreholes的GeoDataFrame
all_boreholes = []

for wfdid in ['1823', '1683']:
    abs_series = disaggregate_abs[wfdid]
    non_zero_mask = abs_series.any()
    non_zero_cols = abs_series.columns[non_zero_mask].tolist()
    
    active_boreholes = points_XY1[points_XY1.index.isin(non_zero_cols)].copy()
    still_missing = set(non_zero_cols) - set(active_boreholes.index)
    if still_missing:
        active_boreholes2 = points_XY2[points_XY2.index.isin(list(still_missing))].copy()
        active_boreholes2.columns = ['Easting', 'Northing']
        active_boreholes = pd.concat([active_boreholes, active_boreholes2])
    
    active_boreholes['my_wfdid'] = wfdid
    active_boreholes['borehole_id'] = active_boreholes.index
    all_boreholes.append(active_boreholes)

all_boreholes_df = pd.concat(all_boreholes)

all_boreholes_gdf = gpd.GeoDataFrame(
    all_boreholes_df,
    geometry=gpd.points_from_xy(all_boreholes_df.iloc[:, 0], all_boreholes_df.iloc[:, 1]),
    crs="EPSG:27700"
)

# 分别按wfdid过滤
catchments_1823_1683 = cb[cb['wfdid'].isin(['1823', '1683'])]

filtered_list = []
for wfdid in ['1823', '1683']:
    points_wfdid = all_boreholes_gdf[all_boreholes_gdf['my_wfdid'] == wfdid]
    catchment = catchments_1823_1683[catchments_1823_1683['wfdid'] == wfdid]
    if len(points_wfdid) > 0 and len(catchment) > 0:
        points_in = points_wfdid.sjoin(catchment, how='inner', predicate='within')
        filtered_list.append(points_in)

all_boreholes_gdf = pd.concat(filtered_list)
all_boreholes_gdf['wfdid'] = all_boreholes_gdf['my_wfdid']

# 坐标相同则合并为一个井
all_boreholes_gdf['coords'] = all_boreholes_gdf.geometry.apply(lambda p: f"{p.x:.2f}, {p.y:.2f}")
merged_groups = all_boreholes_gdf.groupby(['coords', 'wfdid'])

new_boreholes = []
for (coord, wfdid), group in merged_groups:
    boreholes = group['borehole_id'].tolist()
    
    if len(boreholes) > 1:
        merged_name = '_'.join(str(b) for b in sorted(boreholes))
        print(f"  坐标 ({coord}) WFDID {wfdid}: 合并 {boreholes} → {merged_name}")
        
        if wfdid in disaggregate_abs and all(b in disaggregate_abs[wfdid].columns for b in boreholes):
            disaggregate_abs[wfdid][merged_name] = disaggregate_abs[wfdid][boreholes].sum(axis=1)
            disaggregate_abs[wfdid] = disaggregate_abs[wfdid].drop(columns=boreholes)
        
        new_boreholes.append({
            'borehole_id': merged_name,
            'wfdid': wfdid,
            'Easting': group.iloc[0].iloc[0],
            'Northing': group.iloc[0].iloc[1],
            'geometry': group.iloc[0].geometry,
        })
    else:
        new_boreholes.append({
            'borehole_id': str(boreholes[0]),
            'wfdid': wfdid,
            'Easting': group.iloc[0].iloc[0],
            'Northing': group.iloc[0].iloc[1],
            'geometry': group.iloc[0].geometry,
        })

all_boreholes_gdf = gpd.GeoDataFrame(new_boreholes, crs="EPSG:27700")

# 绘制
fig, ax = plt.subplots(figsize=(10, 8))
catchments_1823_1683.plot(ax=ax, edgecolor='black', facecolor='lightblue', alpha=0.3)
all_boreholes_gdf.plot(ax=ax, column='wfdid', legend=True, markersize=30, alpha=0.5, edgecolor='black', linewidth=0.5)
ax.set_xlabel('Easting')
ax.set_ylabel('Northing')
ax.set_title('Active Boreholes in 1823 and 1683 Catchments (After Merge & Cleanup)')
plt.tight_layout()
plt.show()

# %%
# 保存井位信息（含网格行列号）
grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
active_cells = grid_df[grid_df['active']].copy()

cb_two = cb[cb['wfdid'].isin(['1823', '1683'])]
xmin_cb, ymin_cb, xmax_cb, ymax_cb = cb_two.total_bounds
cell_size = 200
xmin = np.floor(xmin_cb / cell_size) * cell_size
ymin = np.floor(ymin_cb / cell_size) * cell_size

borehole_loc = all_boreholes_gdf[['borehole_id', 'wfdid']].copy()
borehole_loc['x'] = all_boreholes_gdf.geometry.x
borehole_loc['y'] = all_boreholes_gdf.geometry.y

rows, cols = [], []
for _, bh in borehole_loc.iterrows():
    col = int((bh['x'] - xmin) // cell_size)
    row = int((bh['y'] - ymin) // cell_size)
    
    match = active_cells[(active_cells['row'] == row) & (active_cells['col'] == col)]
    if len(match) > 0:
        rows.append(row)
        cols.append(col)
    else:
        active_cells['dist'] = np.sqrt((active_cells['col'] - col)**2 + (active_cells['row'] - row)**2)
        nearest = active_cells.loc[active_cells['dist'].idxmin()]
        rows.append(int(nearest['row']))
        cols.append(int(nearest['col']))

borehole_loc['row'] = rows
borehole_loc['col'] = cols
borehole_loc.to_csv('borehole_locations.csv', index=False)
print(f"保存 {len(borehole_loc)} 个井位（含 row/col）")

# --- 保存每口井的时间序列 ---
for wfdid in ['1823', '1683']:
    if wfdid in disaggregate_abs and not disaggregate_abs[wfdid].empty:
        disagg = disaggregate_abs[wfdid]
        for col in disagg.columns:
            borehole_id = str(col)
            series = disagg[col]
            if series.sum() != 0:
                ts_df = pd.DataFrame({
                    'date': series.index,
                    'abstraction_m3d': series.values
                })
                ts_df.to_csv(f'well_{borehole_id}.csv', index=False)

print("时间序列已保存")

# %%
# 汇总两个流域的总抽水量
total_abs = pd.DataFrame(index=data_2000.index)

for wfdid in ['1823', '1683']:
    if wfdid in disaggregate_abs and not disaggregate_abs[wfdid].empty:
        disagg = disaggregate_abs[wfdid]
        pumping = disagg.sum(axis=1)
        total_abs[wfdid] = pumping

total_abs['total'] = total_abs.sum(axis=1)

fig, axes = plt.subplots(3, 1, figsize=(14, 10), sharex=True)
axes[0].plot(total_abs.index, total_abs['1823'], 'b-', linewidth=0.8)
axes[0].set_ylabel('1823 Abstraction (m³/d)')
axes[0].grid(True, alpha=0.3)

axes[1].plot(total_abs.index, total_abs['1683'], 'r-', linewidth=0.8)
axes[1].set_ylabel('1683 Abstraction (m³/d)')
axes[1].grid(True, alpha=0.3)

axes[2].plot(total_abs.index, total_abs['total'], 'k-', linewidth=1)
axes[2].set_ylabel('Total Abstraction (m³/d)')
axes[2].set_xlabel('Date')
axes[2].grid(True, alpha=0.3)

plt.suptitle('Groundwater Abstraction in 1823 and 1683 Catchments')
plt.tight_layout()
plt.show()

print(f"1823 月均抽水: {total_abs['1823'].mean():.0f} m³/d")
print(f"1683 月均抽水: {total_abs['1683'].mean():.0f} m³/d")
print(f"总计月均抽水: {total_abs['total'].mean():.0f} m³/d")
