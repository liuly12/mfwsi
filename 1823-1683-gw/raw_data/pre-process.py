# -*- coding: utf-8 -*-
"""
Created on Fri Jun 19 10:59:10 2026

@author: leyan
"""
import geopandas as gpd
import pandas as pd
import numpy as np
import rasterio
from rasterio.mask import mask
from shapely.ops import unary_union
from shapely.geometry import box
import matplotlib.pyplot as plt
import xarray as xr
# ═══════════════════════════════════════════
# 1. 合并子流域并划分网格（优化版）
# ═══════════════════════════════════════════
def create_grid_from_subcatchments(geojson_path, subcatchment_ids, cell_size):
    """
    合并子流域并划分结构化网格
    
    Returns:
        grid_gdf: GeoDataFrame，包含 row, col, geometry, active
    """
    subcatchments = gpd.read_file(geojson_path)
    
    # 合并指定子流域
    merged_geom = unary_union(
        subcatchments[subcatchments['wfdid'].isin(subcatchment_ids)]['geometry']
    )
    
    # 对齐网格边界到 cell_size 整数倍
    bounds = merged_geom.bounds
    xmin = np.floor(bounds[0] / cell_size) * cell_size
    ymin = np.floor(bounds[1] / cell_size) * cell_size
    xmax = np.ceil(bounds[2] / cell_size) * cell_size
    ymax = np.ceil(bounds[3] / cell_size) * cell_size
    
    ncols = int((xmax - xmin) / cell_size)
    nrows = int((ymax - ymin) / cell_size)
    
    # 批量创建网格
    grid_cells = [
        {'row': i, 'col': j, 'geometry': box(
            xmin + j * cell_size, ymin + i * cell_size,
            xmin + (j+1) * cell_size, ymin + (i+1) * cell_size
        )}
        for i in range(nrows) for j in range(ncols)
    ]
    
    grid_gdf = gpd.GeoDataFrame(grid_cells, crs=subcatchments.crs)
    
    # 计算覆盖面积占比
    grid_gdf['coverage'] = grid_gdf['geometry'].intersection(merged_geom).area / (cell_size ** 2)
    grid_gdf['active'] = grid_gdf['coverage'] > 0.5
    
    # ✅ 判断每个网格属于哪个子流域（面积大者）
    sub_geoms = {
        sub_id: subcatchments[subcatchments['wfdid'] == sub_id]['geometry'].iloc[0]
        for sub_id in subcatchment_ids
    }
    
    wfdid_list = []
    for geom in grid_gdf['geometry']:
        areas = {sid: geom.intersection(sgeom).area for sid, sgeom in sub_geoms.items()}
        wfdid_list.append(max(areas, key=areas.get) if max(areas.values()) > 0 else 'none')
    
    grid_gdf['wfdid'] = wfdid_list
    
    print(f"网格: {nrows} × {ncols} = {nrows * ncols} 个单元, "
          f"活跃: {grid_gdf['active'].sum()}")
    
    return grid_gdf


# ═══════════════════════════════════════════
# 2. 提取高程信息（优化版）
# ═══════════════════════════════════════════
def extract_elevation(grid_gdf, dem_path):
    """
    从 DEM 中提取每个网格的平均高程和最小高程（河流用）
    """
    with rasterio.open(dem_path) as src:
        # 对齐 CRS
        if grid_gdf.crs != src.crs:
            grid_gdf = grid_gdf.to_crs(src.crs)
        
        avg_elev, min_elev = [], []
        
        for geom in grid_gdf['geometry']:
            try:
                data, _ = mask(src, [geom], crop=True, filled=False)
                vals = data[0][~np.isnan(data[0])]
                
                avg_elev.append(np.mean(vals) if vals.size > 0 else np.nan)
                min_elev.append(np.min(vals) if vals.size > 0 else np.nan)
            except Exception:
                avg_elev.append(np.nan)
                min_elev.append(np.nan)
    
    grid_gdf['avg_elevation'] = avg_elev
    grid_gdf['riv_elevation'] = min_elev
    
    return grid_gdf


# ═══════════════════════════════════════════
# 3. 合并河流线（优化版）
# ═══════════════════════════════════════════
def merge_river_lines(path1, path2, crs_metric=27700, tol=10):
    """合并两条河流线为一条"""
    g1 = gpd.read_file(path1)
    g2 = gpd.read_file(path2)
    
    # 统一 CRS
    if g1.crs != g2.crs:
        g2 = g2.to_crs(g1.crs)
    
    # 合并几何
    combined = gpd.GeoDataFrame(
        {'geometry': list(g1['geometry']) + list(g2['geometry'])},
        crs=g1.crs
    )
    
    # 在米制 CRS 下做吸附和合并
    combined_metric = combined.to_crs(crs_metric)
    u = unary_union(combined_metric['geometry'])
    merged = u  # shapely 2.0+ unary_union 已足够好
    
    return gpd.GeoDataFrame({'id': [1]}, geometry=[merged], crs=crs_metric).to_crs(g1.crs)


# ═══════════════════════════════════════════
# 4. 提取河流网格（优化版）
# ═══════════════════════════════════════════
# 从 river.geojson 中提取指定 wfdid 的河流
def extract_rivers_by_wfdid(river_path, wfdids, out_path=None):
    """
    从河流 GeoJSON 中筛选指定 wfdid 的河流段
    
    Parameters:
        river_path: river.geojson 路径
        wfdids: 要筛选的 wfdid 列表，如 ['1823', '1683']
        out_path: 可选，导出路径
    
    Returns:
        rivers_gdf: 筛选后的河流 GeoDataFrame
    """
    rivers = gpd.read_file(river_path)
    rivers_filtered = rivers[rivers['wfdid'].isin(wfdids)].copy()
    
    print(f"原始河流段数: {len(rivers)}")
    print(f"筛选后段数: {len(rivers_filtered)} (wfdid={wfdids})")
    
    if out_path:
        rivers_filtered.to_file(out_path, driver='GeoJSON')
    
    return rivers_filtered

def extract_river_cells(grid_gdf, rivers_gdf):
    """提取与河流相交的网格"""
    # ✅ 统一 CRS
    if grid_gdf.crs != rivers_gdf.crs:
        rivers_gdf = rivers_gdf.to_crs(grid_gdf.crs)
    
    # 裁剪河流到网格范围
    rivers_clipped = gpd.clip(rivers_gdf, grid_gdf)
    
    if len(rivers_clipped) == 0:
        print("警告: 河流不在网格范围内，检查 CRS 和坐标范围")
        return gpd.GeoDataFrame(columns=['row', 'col', 'geometry', 'riv_elevation', 'layer'], crs=grid_gdf.crs)
    
    # 空间连接
    riv_cells = gpd.sjoin(
        grid_gdf[['geometry', 'row', 'col', 'riv_elevation']],
        rivers_clipped[['geometry']],
        how='inner',
        predicate='intersects'
    )
    
    # 去重
    riv_cells = riv_cells.drop_duplicates(subset=['row', 'col'])
    riv_cells['layer'] = 0
    
    return riv_cells.reset_index(drop=True)

# 为河流网格分配归属
def classify_river_cells(riv_cells, rivers_gdf):
    """
    根据河流网格与原始河段的相交关系，分配 river_name。
    
    Parameters:
        riv_cells: 河流网格 GeoDataFrame
        rivers_gdf: 原始河流 GeoDataFrame（含 wfdid 字段）
    
    Returns:
        riv_cells: 增加 'river_name' 列
    """
    # 统一 CRS
    if riv_cells.crs != rivers_gdf.crs:
        rivers_gdf = rivers_gdf.to_crs(riv_cells.crs)
    
    # 按 wfdid 分别合并河段
    rivers_by_id = {}
    for wfdid in rivers_gdf['wfdid'].unique():
        geom = unary_union(rivers_gdf[rivers_gdf['wfdid'] == wfdid]['geometry'])
        rivers_by_id[wfdid] = geom
    
    # 判断每个河流网格与哪条河相交
    river_names = []
    for cell_geom in riv_cells['geometry']:
        names = []
        for wfdid, river_geom in rivers_by_id.items():
            if cell_geom.intersects(river_geom):
                names.append(f"{wfdid}-river")
        
        # 如果同时相交两条河，选交集面积更大的
        if len(names) == 2:
            areas = {
                names[0]: cell_geom.intersection(rivers_by_id[list(rivers_by_id.keys())[0]]).area,
                names[1]: cell_geom.intersection(rivers_by_id[list(rivers_by_id.keys())[1]]).area,
            }
            river_names.append(max(areas, key=areas.get))
        elif len(names) == 1:
            river_names.append(names[0])
        else:
            river_names.append('unknown')
    
    riv_cells['river_name'] = river_names
    
    # 统计
    print("河流网格归属:")
    for name in riv_cells['river_name'].unique():
        count = (riv_cells['river_name'] == name).sum()
        print(f"  {name}: {count} 个")
    
    return riv_cells

# ═══════════════════════════════════════════
# 5. 计算河流网格几何尺寸
# ═══════════════════════════════════════════
# 长度
def calculate_river_length(riv_cells, rivers_gdf):
    """计算每个河流网格内河段的长度"""
    # ✅ 转为投影坐标系
    proj_crs = 'EPSG:27700'
    riv_cells_proj = riv_cells.to_crs(proj_crs)
    rivers_gdf_proj = rivers_gdf.to_crs(proj_crs)
    
    lengths = []
    for geom in riv_cells_proj['geometry']:
        river_in_cell = gpd.clip(rivers_gdf_proj, geom)
        lengths.append(river_in_cell.length.sum())
    
    riv_cells['river_length'] = lengths
    print(f"河流总长度: {sum(lengths):.0f} m")
    return riv_cells

# 从 NetCDF 提取河流深度和宽度
def extract_river_dimensions(riv_cells, depth_nc_path, width_nc_path):
    """从 NetCDF 提取深度和宽度"""
    
    ds_depth = xr.open_dataset(depth_nc_path)
    ds_width = xr.open_dataset(width_nc_path)
    
    # ✅ 转为投影坐标系取质心
    riv_cells_proj = riv_cells.to_crs('EPSG:27700')
    centroids = riv_cells_proj['geometry'].centroid
    x_coords = centroids.x.values
    y_coords = centroids.y.values
    
    depths, widths = [], []
    for x, y in zip(x_coords, y_coords):
        d = ds_depth["river_depths"].sel(x=x, y=y, method="nearest").values
        w = ds_width["river_widths"].sel(x=x, y=y, method="nearest").values
        depths.append(float(d))
        widths.append(float(w))
    
    riv_cells['depth'] = depths
    riv_cells['width'] = widths
    
    if 'riv_elevation' in riv_cells.columns:
        riv_cells['riverbed'] = riv_cells['riv_elevation'] - riv_cells['depth']
    
    print(f"深度范围: {min(depths):.2f} - {max(depths):.2f} m")
    print(f"宽度范围: {min(widths):.2f} - {max(widths):.2f} m")
    
    ds_depth.close()
    ds_width.close()
    return riv_cells

# 计算河床传导系数
def calculate_river_conductance(riv_cells, hk=1.0):
    """
    计算每个河流网格的河床传导系数。
    cond = hk * width * length / thickness
    如果无 thickness 数据，默认为 1m。
    """
    thickness = 1.0  # 河床厚度，默认 1m
    
    riv_cells['riv_cond'] = (
        hk * riv_cells['width'] * riv_cells['river_length'] / thickness
    )
    
    print(f"传导系数范围: {riv_cells['riv_cond'].min():.1f} - {riv_cells['riv_cond'].max():.1f} m²/d")
    return riv_cells

# ═══════════════════════════════════════════
# 修正主流程 - 确保 CRS 统一
# ═══════════════════════════════════════════
# 1. 创建网格（EPSG:27700）
grid_gdf = create_grid_from_subcatchments(
    geojson_path='subcatchments.geojson',
    subcatchment_ids=['1823', '1683'],
    cell_size=200
)
print(f"网格 CRS: {grid_gdf.crs}")

# 2. 提取高程
grid_gdf = extract_elevation(grid_gdf, 'elevation_data.tif')

# 3. 提取河流并转为 EPSG:27700
rivers_gdf = extract_rivers_by_wfdid('river.geojson', ['1823', '1683'])
print(f"河流原始 CRS: {rivers_gdf.crs}")

# ✅ 转换为与网格一致的 CRS
rivers_gdf = rivers_gdf.to_crs(grid_gdf.crs)

# 合并为一条线
rivers_merged = gpd.GeoDataFrame(
    geometry=[unary_union(rivers_gdf['geometry'])],
    crs=grid_gdf.crs
)

# 4. 提取河流网格
riv_cells = extract_river_cells(grid_gdf, rivers_merged)

# 5. 归属关系用于设置riv包的boundnames
riv_cells = classify_river_cells(riv_cells, rivers_gdf)

# 6. 计算河流尺寸参数
# 计算河流长度
riv_cells = calculate_river_length(riv_cells, rivers_gdf)

# 提取深度和宽度
riv_cells = extract_river_dimensions(
    riv_cells,
    'uk_bankfull_river_depths_1km.nc',
    'uk_bankfull_river_widths_1km.nc'
)

# 计算河床传导系数
riv_cells = calculate_river_conductance(riv_cells, hk=1.0)

# 查看结果
print(riv_cells[['row', 'col', 'river_name', 'river_length', 'width', 'depth', 'riv_cond']].head(10))

# %%
# ═══════════════════════════════════════════
# 修正可视化 - 使用实际坐标
# ═══════════════════════════════════════════
def visualize_grid_result(grid_gdf, subcatchments, subcatchment_ids, riv_cells=None):
    """可视化网格划分结果"""
    fig, ax = plt.subplots(figsize=(12, 10))
    
    if subcatchments.crs != grid_gdf.crs:
        subcatchments = subcatchments.to_crs(grid_gdf.crs)
    
    merged_geom = unary_union(
        subcatchments[subcatchments['wfdid'].isin(subcatchment_ids)]['geometry']
    )
    
    # 子流域
    subcatchments.plot(ax=ax, color='lightgray', edgecolor='black', alpha=0.3, linewidth=0.5)
    
    # 合并边界
    gpd.GeoSeries([merged_geom]).plot(ax=ax, color='none', edgecolor='red', linewidth=2)
    
    # ✅ 所有网格
    grid_gdf.plot(ax=ax, facecolor='none', edgecolor='lightgray', linewidth=0.3)
    
    # ✅ 活跃网格叠加在上面
    grid_gdf[grid_gdf['active']].plot(ax=ax, facecolor='green', alpha=0.3, edgecolor='darkgreen', linewidth=0.3)
    
    # 河流网格
    if riv_cells is not None and len(riv_cells) > 0:
        riv_cells.plot(ax=ax, facecolor='blue', alpha=0.5, edgecolor='darkblue', linewidth=0.5)
    
    ax.set_title('Grid Classification', fontsize=14)
    ax.set_xlabel('Easting (m)')
    ax.set_ylabel('Northing (m)')
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()

def visualize_elevation(grid_gdf):
    """可视化高程分布"""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    
    grid_gdf.plot('avg_elevation', ax=axes[0], legend=True, cmap='terrain')
    axes[0].set_title('Average Elevation')
    
    grid_gdf.plot('riv_elevation', ax=axes[1], legend=True, cmap='Blues')
    axes[1].set_title('River (Min) Elevation')
    
    plt.tight_layout()
    plt.show()

# 使用
subcatchments = gpd.read_file('subcatchments.geojson')
visualize_grid_result(grid_gdf, subcatchments, ['1823', '1683'], riv_cells)
visualize_elevation(grid_gdf)

print(f"Active: {grid_gdf['active'].sum()}, Inactive: {(~grid_gdf['active']).sum()}")
print(f"River cells: {len(riv_cells)}")

# 河流几何尺寸分布
fig, axes = plt.subplots(1, 3, figsize=(15, 4))

axes[0].hist(riv_cells['width'], bins=20, color='steelblue', edgecolor='white')
axes[0].set_title('River Width')
axes[0].set_xlabel('Width (m)')
axes[0].set_ylabel('Count')
axes[0].axvline(riv_cells['width'].mean(), color='red', linestyle='--', label=f"Mean: {riv_cells['width'].mean():.2f}")
axes[0].legend()

axes[1].hist(riv_cells['depth'], bins=20, color='darkorange', edgecolor='white')
axes[1].set_title('River Depth')
axes[1].set_xlabel('Depth (m)')
axes[1].axvline(riv_cells['depth'].mean(), color='red', linestyle='--', label=f"Mean: {riv_cells['depth'].mean():.2f}")
axes[1].legend()

axes[2].hist(riv_cells['river_length'], bins=20, color='forestgreen', edgecolor='white')
axes[2].set_title('River Length per Cell')
axes[2].set_xlabel('Length (m)')
axes[2].axvline(riv_cells['river_length'].mean(), color='red', linestyle='--', label=f"Mean: {riv_cells['river_length'].mean():.0f}")
axes[2].legend()

plt.tight_layout()
plt.show()

print(riv_cells[['width', 'depth', 'river_length', 'riv_cond']].describe())

# %%
# 保存
# ═══════════════════════════════════════════
# 保存网格和河流数据（供 flopy 环境读取）
# ═══════════════════════════════════════════

# 保存为 CSV（flopy 读取更方便）
grid_gdf[['row', 'col', 'active', 'avg_elevation', 'riv_elevation', 'wfdid']].to_csv('grid_cells.csv', index=False)

riv_cols = ['row', 'col', 'layer', 'riverbed', 'riv_cond', 'river_length', 'depth', 'width', 'river_name']
riv_cells[riv_cols].to_csv('river_cells.csv', index=False)

print("网格和河流数据已保存")

# %%
# ═══════════════════════════════════════════
# 识别边界类型：基于 cb 的流域拓扑关系
# ═══════════════════════════════════════════
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import box, Point

# 读取 cb（所有子流域）
cb = gpd.read_file('subcatchments.geojson')
cb = cb.set_crs(27700, allow_override=True)

# 读取 grid_cells
grid_df = pd.read_csv('grid_cells.csv')
active_cells = grid_df[grid_df['active']].copy()

# 把 grid_gdf 转到 EPSG:27700 获取正确的米制坐标
grid_gdf_27700 = grid_gdf.to_crs('EPSG:27700')
xmin, ymin, xmax, ymax = grid_gdf_27700.total_bounds
cell_size_m = 200
nrow = grid_df['row'].max() + 1
ncol = grid_df['col'].max() + 1

# 构建 idomain 和 wfdid 矩阵
idomain = np.zeros((nrow, ncol), dtype=int)
wfdid_grid = np.full((nrow, ncol), '', dtype=object)

for _, row in active_cells.iterrows():
    r, c = int(row['row']), int(row['col'])
    idomain[r, c] = 1
    wfdid_grid[r, c] = row['wfdid']

# ── 建立 cb 中流域的邻接关系 ──
cb_adjacency = {}
for i, row1 in cb.iterrows():
    w1 = row1['wfdid']
    geom1 = row1['geometry']
    for j, row2 in cb.iterrows():
        if i >= j:
            continue
        w2 = row2['wfdid']
        geom2 = row2['geometry']
        if geom1.touches(geom2):
            cb_adjacency.setdefault(w1, set()).add(w2)
            cb_adjacency.setdefault(w2, set()).add(w1)

print("cb 邻接关系（涉及 1823/1683 的）:")
for w in ['1823', '1683']:
    if w in cb_adjacency:
        print(f"  {w}: {sorted(cb_adjacency[w])}")

# ── 为所有网格（含 inactive）分配 cb wfdid ──
grid_geoms = []
for r in range(nrow):
    for c in range(ncol):
        x0 = xmin + c * cell_size_m
        y0 = ymin + r * cell_size_m
        grid_geoms.append({'row': r, 'col': c, 'geometry': box(x0, y0, x0 + cell_size_m, y0 + cell_size_m)})

grid_geoms_gdf = gpd.GeoDataFrame(grid_geoms, crs='EPSG:27700')
grid_cb_join = gpd.sjoin(grid_geoms_gdf, cb[['wfdid', 'geometry']], how='left', predicate='intersects')
grid_cb_join = grid_cb_join.sort_values('row').drop_duplicates(subset=['row', 'col'], keep='first')
grid_cb_map = {}
for _, row in grid_cb_join.iterrows():
    grid_cb_map[(row['row'], row['col'])] = row['wfdid'] if pd.notna(row['wfdid']) else None

# ── cb 几何字典（用于最近邻匹配）──
cb_geoms = {wfdid: cb[cb['wfdid'] == wfdid].geometry.iloc[0] for wfdid in cb['wfdid'].unique()}

# ── 识别边界网格 ──
boundary_cells = []

for _, cell in active_cells.iterrows():
    r, c = int(cell['row']), int(cell['col'])
    my_wfdid = str(cell['wfdid'])
    
    is_boundary = False
    assigned_types = set()
    
    neighbors_coords = [(r-1,c), (r+1,c), (r,c-1), (r,c+1)]
    for nr, nc in neighbors_coords:
        # 网格外部
        if nr < 0 or nr >= nrow or nc < 0 or nc >= ncol:
            is_boundary = True
            assigned_types.add(f'{my_wfdid}-external')
            break
        
        # inactive 邻居
        if idomain[nr, nc] == 0:
            is_boundary = True
            neighbor_cb = grid_cb_map.get((nr, nc))
            if neighbor_cb is not None and str(neighbor_cb) != my_wfdid:
                pair = tuple(sorted([my_wfdid, str(neighbor_cb)]))
                assigned_types.add(f'{pair[0]}-{pair[1]}')
            elif neighbor_cb is not None and str(neighbor_cb) == my_wfdid:
                # 继续往外找一层
                nnr, nnc = nr + (nr - r), nc + (nc - c)
                if 0 <= nnr < nrow and 0 <= nnc < ncol:
                    nn_cb = grid_cb_map.get((nnr, nnc))
                    if nn_cb is not None and str(nn_cb) != my_wfdid:
                        pair = tuple(sorted([my_wfdid, str(nn_cb)]))
                        assigned_types.add(f'{pair[0]}-{pair[1]}')
                    else:
                        assigned_types.add(f'{my_wfdid}-external')
                else:
                    assigned_types.add(f'{my_wfdid}-external')
            else:
                assigned_types.add(f'{my_wfdid}-external')
            break
        
        # active 邻居不同 wfdid
        neighbor_wfdid = str(wfdid_grid[nr, nc])
        if neighbor_wfdid != '' and neighbor_wfdid != my_wfdid:
            is_boundary = True
            pair = tuple(sorted([my_wfdid, neighbor_wfdid]))
            assigned_types.add(f'{pair[0]}-{pair[1]}')
    
    if is_boundary:
        for btype in assigned_types:
            boundary_cells.append({'row': r, 'col': c, 'type': btype})

# ── 修正 external：用最近邻匹配到相邻流域 ──
updated_boundary = []
for item in boundary_cells:
    if 'external' not in item['type']:
        updated_boundary.append(item)
        continue
    
    r, c = item['row'], item['col']
    my_wfdid = item['type'].split('-')[0]
    
    x_center = xmin + (c + 0.5) * cell_size_m
    y_center = ymin + (r + 0.5) * cell_size_m
    pt = Point(x_center, y_center)
    
    min_dist = float('inf')
    best_wfdid = None
    for wfdid, geom in cb_geoms.items():
        if wfdid == my_wfdid:
            continue
        if wfdid not in cb_adjacency.get(my_wfdid, set()):
            continue
        dist = pt.distance(geom)
        if dist < min_dist:
            min_dist = dist
            best_wfdid = wfdid
    
    if best_wfdid is not None and min_dist < 170:
        pair = tuple(sorted([my_wfdid, best_wfdid]))
        item['type'] = f'{pair[0]}-{pair[1]}'
    updated_boundary.append(item)

boundary_df = pd.DataFrame(updated_boundary).drop_duplicates(subset=['row', 'col', 'type'])

# 统计
print(f"\n边界网格总数: {len(boundary_df.drop_duplicates(subset=['row', 'col']))}")
for btype in sorted(boundary_df['type'].unique()):
    subset = boundary_df[boundary_df['type'] == btype]
    print(f"  {btype}: {len(subset)} 个")

# 可视化
fig, ax = plt.subplots(figsize=(14, 12))
ax.scatter(active_cells['col'], active_cells['row'], s=0.3, c='lightgrey', alpha=0.3)

types = sorted(boundary_df['type'].unique())
colors = plt.cm.tab20(np.linspace(0, 1, len(types)))
for btype, color in zip(types, colors):
    subset = boundary_df[boundary_df['type'] == btype]
    ax.scatter(subset['col'], subset['row'], s=8, c=[color], alpha=0.7, label=f'{btype} ({len(subset)})')

ax.set_xlabel('Column')
ax.set_ylabel('Row')
ax.set_title('Grid Boundary Classification')
ax.legend(fontsize=6, loc='upper right', ncol=2)
ax.set_aspect('equal')
ax.invert_yaxis()
plt.tight_layout()
plt.show()

# 保存
boundary_df[['row', 'col', 'type']].to_csv('boundary_classification.csv', index=False)
