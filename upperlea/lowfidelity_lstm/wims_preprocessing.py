# -*- coding: utf-8 -*-
"""
Created on Mon Jul 20 09:37:00 2026

@author: leyan
"""
import pandas as pd
import os
import geopandas as gpd

data_path = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1'
wims_path = os.path.join(data_path, "additional_data_LL", "wims")
# 读取wims_stations.geojson（已定义index是wfdid，包含sample.samplingPoint.notation站点名称）
nearest_stations = gpd.read_file(os.path.join(wims_path, "wims_stations.geojson"))

# 确保 nearest_stations 有正确的索引
if 'wfdid' in nearest_stations.columns:
    nearest_stations = nearest_stations.set_index('wfdid')
elif nearest_stations.index.name != 'wfdid':
    # 如果geojson的索引是index或其他名字，尝试修正
    if 'index' in nearest_stations.columns:
        nearest_stations = nearest_stations.set_index('index')
        nearest_stations.index.name = 'wfdid'
    else:
        print("警告：nearest_stations 没有明确的 wfdid 索引，当前索引名为:", nearest_stations.index.name)

# 定义 Upper Lea 流域列表
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

# 筛选 Upper Lea 流域的站点
nearest_stations_upper_lea = nearest_stations[nearest_stations.index.isin(upper_lea_wfdid)]

# 提取这些站点的站点ID列表（用于在WIMS数据中查找）
station_notations = nearest_stations_upper_lea['sample.samplingPoint.notation'].tolist()

print(f"Upper Lea 流域站点数量: {len(nearest_stations_upper_lea)}")
print(f"站点ID列表: {station_notations}")

# 获取所有CSV文件
wims_path = os.path.join(data_path, "additional_data_LL", "wims")
fids = os.listdir(wims_path)
fids = list(filter(lambda f: f.endswith('.csv'), fids))

# target variables
target_wq_variables = ['Nitrogen, Total Oxidised as N',
                        'Orthophosphate, reactive as P',
                        'Solids, Suspended at 105 C']

l = []
for fid in fids:
    try:
        # read csv
        wims = pd.read_csv(os.path.join(wims_path, fid))
        
        # 检查必要的列是否存在
        if 'determinand.definition' not in wims.columns or 'sample.samplingPoint.notation' not in wims.columns:
            continue
            
        # 筛选目标水质指标
        wims = wims[wims['determinand.definition'].isin(target_wq_variables)]
        
        # 按站点ID筛选（只选择Upper Lea流域的站点）
        ll = wims[wims['sample.samplingPoint.notation'].isin(station_notations)]
        
        if len(ll) > 0:
            # 为每条数据匹配流域代码（wfdid）
            wb_id = pd.Series([nearest_stations_upper_lea[nearest_stations_upper_lea['sample.samplingPoint.notation'] == x].index[0] 
                             for x in ll['sample.samplingPoint.notation']], index=ll.index)
            wb_id.name = 'wfdid'
            ll = pd.concat([ll, wb_id], axis=1)
            l.append(ll)
            
    except Exception as e:
        print(f"处理文件 {fid} 时出错: {e}")
        continue

# 合并所有数据
if l:
    wims_upper_lea = pd.concat(l, ignore_index=True)
    
    # 转换日期列为datetime类型
    if 'sample.sampleDateTime' in wims_upper_lea.columns:
        wims_upper_lea['sample.sampleDateTime'] = pd.to_datetime(wims_upper_lea['sample.sampleDateTime'])
    
    # 显示基本信息
    print(f"\n提取了 {len(wims_upper_lea)} 条 Upper Lea 水质观测数据")
    print(f"涵盖 {len(wims_upper_lea['wfdid'].unique())} 个流域")
    print(f"涵盖 {len(wims_upper_lea['sample.samplingPoint.notation'].unique())} 个站点")
    print(f"涵盖 {len(wims_upper_lea['determinand.definition'].unique())} 个水质指标")
    if 'sample.sampleDateTime' in wims_upper_lea.columns:
        print(f"时间范围: {wims_upper_lea['sample.sampleDateTime'].min()} 到 {wims_upper_lea['sample.sampleDateTime'].max()}")
    
    # 显示各流域数据量
    print("\n各流域（wfdid）观测数据量:")
    wfdid_counts = wims_upper_lea.groupby('wfdid').size().sort_values(ascending=False)
    print(wfdid_counts)
    
    # ===== 新增：筛选样本数量足够的流域 =====
    # 保留样本数量 >= 100 的流域
    wfdid_to_keep = wfdid_counts[wfdid_counts >= 100].index
    wims_upper_lea_filtered = wims_upper_lea[wims_upper_lea['wfdid'].isin(wfdid_to_keep)]
    
    # 显示被移除的流域
    wfdid_removed = set(wfdid_counts.index) - set(wfdid_to_keep)
    if wfdid_removed:
        print(f"\n移除的流域（样本数 < 100）: {wfdid_removed}")
        for wfdid_removed_item in wfdid_removed:
            print(f"  {wfdid_removed_item}: {wfdid_counts[wfdid_removed_item]} 个样本")
    
    # 更新数据为筛选后的
    wims_upper_lea = wims_upper_lea_filtered
    
    print(f"\n筛选后：涵盖 {len(wims_upper_lea['wfdid'].unique())} 个流域，共 {len(wims_upper_lea)} 条记录")
    
    # 显示各站点数据量
    print("\n各站点观测数据量:")
    station_counts = wims_upper_lea.groupby(['wfdid', 'sample.samplingPoint.notation']).size()
    print(station_counts)
    
    # 显示各水质指标数据量
    print("\n各水质指标观测数据量:")
    variable_counts = wims_upper_lea.groupby('determinand.definition').size()
    print(variable_counts)
    
    # 检查缺失的流域
    missing_wfdid = set(upper_lea_wfdid) - set(wims_upper_lea['wfdid'].unique())
    if missing_wfdid:
        print(f"\n警告：以下 Upper Lea 流域没有找到水质数据: {missing_wfdid}")
    
    # 保存输出文件
    output_path = os.path.join('validation_wq_upper_lea')

    # 2. Parquet格式
    wims_upper_lea.to_parquet(output_path + '.parquet', index=False)
    print(f"数据已保存为 Parquet: {output_path}.parquet")
else:
    print("没有找到匹配的 Upper Lea 水质数据！")
    wims_upper_lea = pd.DataFrame()