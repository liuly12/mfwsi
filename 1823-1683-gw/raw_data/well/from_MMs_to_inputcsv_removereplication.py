# -*- coding: utf-8 -*-
"""
Created on Wed Aug  2 09:13:36 2023

@author: leyan
"""

import os
import pandas as pd
import geopandas as gpd
import numpy as np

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
points = points.sjoin(cb) # actually no 'Unknown' points found in the region 

# extract only the data
data = data_full[data_full.columns[27:]]
data = data.T # transpose: now index = time, columns = borehole record index
# transform index into str '%Y-%m'
data = data.reset_index()
data['index'] = pd.to_datetime(data['index'], format='%Y/%m/%d')
data['index'] = data['index'].apply(lambda x: x.strftime('%Y-%m'))
data = data.set_index('index')
data = data.loc['2000-01':] # only analyse the values after 2000

# iterate all columns and see calculate the similarity
def calculate_similarities(df):
    cols = df.columns
    df_return = df.copy()
    #l = {} # a dict summarising similar boreholes (e.g., {465: 466})
    # iterate all columns
    for i in range(len(cols)):
        col = cols[i]
        series = df[col] # pd.series of the col
        df_rest = df.drop(col, axis = 1) # rest columns without the current col
        # iterate the rest columns
        no_series = len(series) # number of total values for the series
        for j in range(i+1, len(cols)):
            col_rest = cols[j]
            series_rest = df_rest[col_rest]
            similarity = 1 - series.compare(series_rest)['other'].count() / no_series # [0-1]
            # if similarity >= 16/21 and col_rest in df_return.columns: # as long as the similarity > 0.75, the column is deemed as repetitive and removed
            #     df_return = df_return.drop(col_rest, axis = 1)
    return df_return

# assemble the dataframe
l = []
disaggregate_abs = {}  # 新增：存储不sum的版本

for wfdid in cb['wfdid']:
    # filter those ones with the upper lee classification
    if wfdid in upperlee_ind.index:
        wb_name = upperlee_ind.loc[wfdid, 'wb_name']
        points_wfdid = data_full.groupby('Upper_Lee').get_group(wb_name).index # all the borhole record indices in the wfdid catchment
        data_wfdid = data[points_wfdid] # all the abstraction series in the wfdid catchment
        # # for those not having upper lea classification, use (X, Y) - but actually there are no 'Unknown/#NA' points in the region
        # if wfdid in points['wfdid'].values:
        #     points_wfdid = points.groupby('wfdid').get_group(wfdid).index 
        #     data_wfdid = data[points_wfdid]
        # remove the similar boreholes and sum
        disaggregate_abs[wfdid] = calculate_similarities(data_wfdid)
        
        data_wfdid = calculate_similarities(data_wfdid).sum(axis = 1)
    else:
        data_wfdid = pd.Series(data = 0, index = data.index)
        
        disaggregate_abs[wfdid] = pd.DataFrame()  # 空DataFrame
    l.append(data_wfdid) # sum of all the abstractions for each month [the unit is still in m3/day]
abstractions = pd.concat(l, axis = 1)
abstractions.columns = cb['wfdid'].to_list()
abstractions *= -1 # - = recharge; + = abstraction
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
    
    active_boreholes['my_wfdid'] = wfdid  # 改用不会被覆盖的列名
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

# sjoin后wfdid列被覆盖，用my_wfdid作为wfdid
all_boreholes_gdf['wfdid'] = all_boreholes_gdf['my_wfdid']

# 检查重复坐标并对比序列
all_boreholes_gdf['coords'] = all_boreholes_gdf.geometry.apply(lambda p: f"{p.x:.2f}, {p.y:.2f}")
duplicates = all_boreholes_gdf[all_boreholes_gdf.duplicated(subset='coords', keep=False)]

to_remove = []

if len(duplicates) > 0:
    print(f"\n⚠️ 发现重复坐标钻孔:")
    
    for coord, group in duplicates.groupby('coords'):
        print(f"\n坐标 ({coord}):")
        
        # 按wfdid分组处理
        for wfdid, wfdid_group in group.groupby('wfdid'):
            boreholes = wfdid_group['borehole_id'].tolist()
            
            if len(boreholes) < 2:
                continue  # 该wfdid下只有一个点，跳过
            
            print(f"  WFDID {wfdid}: {boreholes}")
            
            if wfdid in disaggregate_abs and all(b in disaggregate_abs[wfdid].columns for b in boreholes):
                series_subset = disaggregate_abs[wfdid][boreholes]
                first_col = boreholes[0]
                all_identical = True
                
                for col in boreholes[1:]:
                    if not series_subset[first_col].equals(series_subset[col]):
                        all_identical = False
                        print(f"    ❌ 序列不同，画图对比")
                        
                        import matplotlib.pyplot as plt
                        fig, ax = plt.subplots(figsize=(10, 4))
                        for b in boreholes:
                            ax.plot(disaggregate_abs[wfdid][b].index, 
                                   disaggregate_abs[wfdid][b].values, 
                                   label=str(b), alpha=0.7)
                        ax.set_title(f'WFDID {wfdid} - 重复坐标 ({coord})')
                        ax.legend()
                        ax.set_xlabel('Date')
                        plt.tight_layout()
                        plt.show()
                        break
                
                if all_identical:
                    print(f"    ✅ 序列完全相同，去除 {boreholes[1:]}")
                    to_remove.extend(boreholes[1:])

# 去除重复
if to_remove:
    all_boreholes_gdf = all_boreholes_gdf[~all_boreholes_gdf['borehole_id'].isin(to_remove)]
    print(f"\n共去除 {len(to_remove)} 个重复钻孔: {to_remove}")

# 可视化后，人工识别做以下处理
borehole_wfdid_map = dict(zip(all_boreholes_gdf['borehole_id'], all_boreholes_gdf['wfdid']))

# 457与458相加合并为名称457_458
# 剔除464/446/469/467/483/484/486/487/491

# 人工剔除列表
manual_remove = [464, 446, 469, 467, 483, 484, 486, 487, 491, 451, 499]

# 从GeoDataFrame中剔除
all_boreholes_gdf = all_boreholes_gdf[~all_boreholes_gdf['borehole_id'].isin(manual_remove)]
print(f"\n人工剔除 {len(manual_remove)} 个钻孔: {manual_remove}")

# 处理457和458合并
# 在两个wfdid的disaggregate_abs中合并
for wfdid in ['1823', '1683']:
    if wfdid in disaggregate_abs and 457 in disaggregate_abs[wfdid].columns and 458 in disaggregate_abs[wfdid].columns:
        # 合并为新列
        disaggregate_abs[wfdid]['457_458'] = disaggregate_abs[wfdid][457] + disaggregate_abs[wfdid][458]
        # 删除旧列
        disaggregate_abs[wfdid] = disaggregate_abs[wfdid].drop(columns=[457, 458])
        print(f"{wfdid}: 457与458已合并为457_458")

# 同时更新all_boreholes_gdf，删除457和458，添加457_458
all_boreholes_gdf = all_boreholes_gdf[~all_boreholes_gdf['borehole_id'].isin([457, 458])]

# 获取457的坐标信息（取第一个存在的）
if 457 in borehole_wfdid_map:
    ref_wfdid = borehole_wfdid_map[457]
    # 从原始数据获取457的坐标
    if 457 in points_XY1.index:
        easting, northing = points_XY1.loc[457, 'Easting'], points_XY1.loc[457, 'Northing']
    elif 457 in points_XY2.index:
        easting, northing = points_XY2.loc[457, 'X'], points_XY2.loc[457, 'Y']
    
    # 添加合并后的新行
    new_row = gpd.GeoDataFrame({
        'Easting': [easting],
        'Northing': [northing],
        'wfdid': [ref_wfdid],
        'borehole_id': ['457_458'],
        'geometry': gpd.points_from_xy([easting], [northing], crs="EPSG:27700")
    })
    all_boreholes_gdf = pd.concat([all_boreholes_gdf, new_row], ignore_index=True)
    print(f"GeoDataFrame中: 457与458已替换为457_458")

# 绘制
fig, ax = plt.subplots(figsize=(10, 8))
catchments_1823_1683.plot(ax=ax, edgecolor='black', facecolor='lightblue', alpha=0.3)
all_boreholes_gdf.plot(ax=ax, column='wfdid', legend=True, markersize=30, alpha=0.5, edgecolor='black', linewidth=0.5)
ax.set_xlabel('Easting')
ax.set_ylabel('Northing')
ax.set_title('Active Boreholes in 1823 and 1683 Catchments (After Manual Cleanup)')
plt.tight_layout()
plt.show()

# %%
# 保存井位信息（含网格行列号）
# 读取 grid_cells 计算每个网格的 bounding box
grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
active_cells = grid_df[grid_df['active']].copy()

# 用 cb_two 的真实坐标
cb_two = cb[cb['wfdid'].isin(['1823', '1683'])]
xmin_cb, ymin_cb, xmax_cb, ymax_cb = cb_two.total_bounds
cell_size = 200
xmin = np.floor(xmin_cb / cell_size) * cell_size
ymin = np.floor(ymin_cb / cell_size) * cell_size

# 为每个井匹配 row/col
borehole_loc = all_boreholes_gdf[['borehole_id', 'wfdid']].copy()
borehole_loc['x'] = all_boreholes_gdf.geometry.x
borehole_loc['y'] = all_boreholes_gdf.geometry.y

rows, cols = [], []
for _, bh in borehole_loc.iterrows():
    col = int((bh['x'] - xmin) // cell_size)
    row = int((bh['y'] - ymin) // cell_size)
    
    # 检查是否在活跃网格内
    match = active_cells[(active_cells['row'] == row) & (active_cells['col'] == col)]
    if len(match) > 0:
        rows.append(row)
        cols.append(col)
    else:
        # 找最近的活跃网格
        active_cells['dist'] = np.sqrt((active_cells['col'] - col)**2 + (active_cells['row'] - row)**2)
        nearest = active_cells.loc[active_cells['dist'].idxmin()]
        rows.append(int(nearest['row']))
        cols.append(int(nearest['col']))

borehole_loc['row'] = rows
borehole_loc['col'] = cols
borehole_loc.to_csv('borehole_locations.csv', index=False)
print(f"保存 {len(borehole_loc)} 个井位（含 row/col）")

# --- 2. 保存每口井的时间序列 ---

for wfdid in ['1823', '1683']:
    if wfdid in disaggregate_abs and not disaggregate_abs[wfdid].empty:
        disagg = disaggregate_abs[wfdid]
        
        for col in disagg.columns:
            borehole_id = str(col)
            series = disagg[col]
            
            # 只保存非零的序列
            if series.sum() != 0:
                ts_df = pd.DataFrame({
                    'date': series.index,
                    'abstraction_m3d': series.values  # 正值=抽出
                })
                ts_df.to_csv(f'well_{borehole_id}.csv', index=False)

print("时间序列已保存")

