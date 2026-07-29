# -*- coding: utf-8 -*-
"""
Created on Mon Jul 20 11:10:47 2026

@author: leyan
"""
import pandas as pd
import os
import numpy as np
from datetime import datetime
import json
# ==================== 0. 设置时间分割点 ====================
TRAIN_END_DATE = '2015-12-31'

print(f"训练数据截止日期: {TRAIN_END_DATE}")

# ==================== 1. 读取水质数据 ====================
wq_data = pd.read_parquet("validation_wq_upper_lea.parquet")
wq_data['sample.sampleDateTime'] = pd.to_datetime(wq_data['sample.sampleDateTime'])

wq_train = wq_data[wq_data['sample.sampleDateTime'] <= TRAIN_END_DATE].copy()

print(f"训练期水质数据: {len(wq_train)} 条记录")
print(f"训练期流域数量: {len(wq_train['wfdid'].unique())}")

wq_wfdids = wq_train['wfdid'].unique().tolist()

# ==================== 2. 读取气候数据 ====================
climate_data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0\model'

def load_climate_data(wfdid, climate_dir):
    file_path = os.path.join(climate_dir, f"{wfdid}-land-inputs.csv.gz")
    if not os.path.exists(file_path):
        print(f"警告：流域 {wfdid} 的气候数据文件不存在")
        return None
    
    climate_df = pd.read_csv(file_path)
    climate_df['time'] = pd.to_datetime(climate_df['time'])
    climate_train = climate_df[climate_df['time'] <= TRAIN_END_DATE].copy()
    
    climate_pivot = climate_train.pivot_table(
        index='time', columns='variable', values='value', aggfunc='first'
    ).reset_index()
    
    climate_pivot.rename(columns={'time': 'date', 'precipitation': 'rainfall'}, inplace=True)
    climate_pivot['date'] = pd.to_datetime(climate_pivot['date'].dt.date)
    climate_pivot['rainfall'] = climate_pivot['rainfall'] * 1000  # 转换为 mm
    
    print(f"流域 {wfdid}: 气候数据 {len(climate_pivot)} 天")
    return climate_pivot

climate_data_dict = {}
for wfdid in wq_wfdids:
    climate_data = load_climate_data(wfdid, climate_data_dir)
    if climate_data is not None:
        climate_data_dict[wfdid] = climate_data

print(f"成功加载 {len(climate_data_dict)} 个流域的气候数据")

# ==================== 3. 读取观测流量数据 ====================
wfdid_to_nrfa = {
    '1823': '38033', '1685': '38017', '1683': '38018',
    '1701': '38003', '1684': '38012', '1818': '38030',
    '1821': '38004', '1894': '38029', '1704': '38002',
    '1695': '38031', '1703': '38027', '1694': '38007',
    '1822': '38026', '1686': '38028', '1895': '38016',
}

val_flows = pd.read_parquet(r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0\validation_flows.gzip')
val_flows.rename(columns={'nrfa-id': 'nrfa_id'}, inplace=True)
val_flows['time'] = pd.to_datetime(val_flows['time'])
val_flows['nrfa_id'] = val_flows['nrfa_id'].astype(str)

def get_flow_data(wfdid, wfdid_to_nrfa, val_flows):
    nrfa_id = wfdid_to_nrfa.get(wfdid)
    if nrfa_id is None:
        print(f"警告：流域 {wfdid} 没有对应的NRFA站点映射")
        return None
    
    flow_data = val_flows[val_flows['nrfa_id'] == nrfa_id].copy()
    if len(flow_data) == 0:
        print(f"警告：NRFA站点 {nrfa_id} (wfdid={wfdid}) 无流量数据")
        return None
    
    flow_train = flow_data[flow_data['time'] <= TRAIN_END_DATE].copy()
    flow_train['date'] = pd.to_datetime(flow_train['time'].dt.date)
    flow_train = flow_train[['date', 'obs_flow']].rename(columns={'obs_flow': 'flow'})
    
    print(f"流域 {wfdid} (NRFA={nrfa_id}): 观测流量 {len(flow_train)} 天")
    return flow_train

flow_data_dict = {}
for wfdid in wq_wfdids:
    flow_data = get_flow_data(wfdid, wfdid_to_nrfa, val_flows)
    if flow_data is not None:
        flow_data_dict[wfdid] = flow_data

print(f"\n成功加载 {len(flow_data_dict)} 个流域的观测流量数据")

# ==================== 4. 读取模拟流量分量数据 ====================
sim_results_path = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\simulation_results_upper_lea.parquet'
sim_results = pd.read_parquet(sim_results_path)

print(f"\n模拟结果: {len(sim_results)} 条记录")

# wwtp - river 映射（反向：river → wwtp列表）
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
for wwtp, river in wwtp_discharge.items():
    wfdid = river.replace('-river', '')
    if wfdid not in river_to_wwtp:
        river_to_wwtp[wfdid] = []
    river_to_wwtp[wfdid].append(wwtp)


def get_sim_flow_components(wfdid, sim_results, river_to_wwtp):
    """获取模拟流量的各个分量"""
    
    result_dfs = []
    
    # 1. ruralhydro: surface_runoff + subsurface_runoff
    rural_node = f'{wfdid}-ruralhydro'
    rural_data = sim_results[sim_results['node'] == rural_node].copy()
    
    if len(rural_data) > 0:
        rural_data = rural_data[rural_data['variable'].isin(['surface_runoff.volume', 'subsurface_runoff.volume'])]
        rural_pivot = rural_data.pivot_table(
            index='time', columns='variable', values='value', aggfunc='sum'
        ).reset_index()
        rural_pivot['time'] = pd.to_datetime(rural_pivot['time'])
        rural_pivot = rural_pivot[rural_pivot['time'] <= TRAIN_END_DATE].copy()
        rural_pivot['date'] = pd.to_datetime(rural_pivot['time'].dt.date)
        
        value_cols = [c for c in rural_pivot.columns if c not in ['time', 'date']]
        rural_daily = rural_pivot.groupby('date')[value_cols].sum().reset_index()
        
        rename_map = {
            'surface_runoff.volume': 'surface_runoff',
            'subsurface_runoff.volume': 'subsurface_runoff'
        }
        rural_daily.rename(columns={k: v for k, v in rename_map.items() if k in rural_daily.columns}, inplace=True)
        result_dfs.append(rural_daily)
    else:
        print(f"  警告：未找到 {rural_node}")
    
    # 2. urbanhydro: storm_discharge + cso_overflow
    urban_node = f'{wfdid}-urbanhydro'
    urban_data = sim_results[sim_results['node'] == urban_node].copy()
    
    if len(urban_data) > 0:
        urban_data = urban_data[urban_data['variable'].isin(['storm_discharge.volume', 'cso_overflow.volume'])]
        urban_pivot = urban_data.pivot_table(
            index='time', columns='variable', values='value', aggfunc='sum'
        ).reset_index()
        urban_pivot['time'] = pd.to_datetime(urban_pivot['time'])
        urban_pivot = urban_pivot[urban_pivot['time'] <= TRAIN_END_DATE].copy()
        urban_pivot['date'] = pd.to_datetime(urban_pivot['time'].dt.date)
        
        value_cols = [c for c in urban_pivot.columns if c not in ['time', 'date']]
        urban_daily = urban_pivot.groupby('date')[value_cols].sum().reset_index()
        
        rename_map = {
            'storm_discharge.volume': 'storm_discharge',
            'cso_overflow.volume': 'cso_overflow'
        }
        urban_daily.rename(columns={k: v for k, v in rename_map.items() if k in urban_daily.columns}, inplace=True)
        result_dfs.append(urban_daily)
    else:
        print(f"  警告：未找到 {urban_node}")
    
    # 3. wwtp: treated_effluent + bypass
    wwtp_list = river_to_wwtp.get(wfdid, [])
    wwtp_daily_list = []
    
    for wwtp in wwtp_list:
        wwtp_data = sim_results[sim_results['node'] == wwtp].copy()
        if len(wwtp_data) > 0:
            wwtp_data = wwtp_data[wwtp_data['variable'].isin(['treated_effluent.volume', 'bypass.volume'])]
            wwtp_pivot = wwtp_data.pivot_table(
                index='time', columns='variable', values='value', aggfunc='sum'
            ).reset_index()
            wwtp_pivot['time'] = pd.to_datetime(wwtp_pivot['time'])
            wwtp_pivot = wwtp_pivot[wwtp_pivot['time'] <= TRAIN_END_DATE].copy()
            wwtp_pivot['date'] = pd.to_datetime(wwtp_pivot['time'].dt.date)
            
            value_cols = [c for c in wwtp_pivot.columns if c not in ['time', 'date']]
            wwtp_daily = wwtp_pivot.groupby('date')[value_cols].sum().reset_index()
            wwtp_daily_list.append(wwtp_daily)
    
    if wwtp_daily_list:
        wwtp_total = pd.concat(wwtp_daily_list).groupby('date').sum().reset_index()
    else:
        wwtp_total = pd.DataFrame(columns=['date'])
    
    for col in ['treated_effluent.volume', 'bypass.volume']:
        if col not in wwtp_total.columns:
            wwtp_total[col] = 0
    
    rename_map = {
        'treated_effluent.volume': 'treated_effluent',
        'bypass.volume': 'bypass'
    }
    wwtp_total.rename(columns={k: v for k, v in rename_map.items() if k in wwtp_total.columns}, inplace=True)
    result_dfs.append(wwtp_total[['date', 'treated_effluent', 'bypass']])
    
    # 4. gw: baseflow + seepage
    json_path = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\simulation_results_upper_lea.json'
    
    baseflow_records = []
    seepage_records = []
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            json_data = json.load(f)
        
        gw_node = f'{wfdid}-gw'
        target_key = f'{wfdid}-river'
        
        if gw_node in json_data:
            gw_variables = json_data[gw_node]
            for var_name, time_dict in gw_variables.items():
                for time_str, flux_dict in time_dict.items():
                    if isinstance(flux_dict, dict) and target_key in flux_dict:
                        flow_value = float(flux_dict[target_key])
                        
                        # baseflow: external_outflows → {wfdid}-river
                        if 'external_outflows' in var_name.lower():
                            baseflow_records.append({
                                'time': pd.to_datetime(time_str),
                                'baseflow': flow_value
                            })
                        # seepage: external_inflows → {wfdid}-river
                        elif 'external_inflows' in var_name.lower():
                            seepage_records.append({
                                'time': pd.to_datetime(time_str),
                                'seepage': flow_value
                            })
    except FileNotFoundError:
        print(f"  警告：JSON文件不存在 {json_path}")
    except Exception as e:
        print(f"  警告：读取JSON出错 {e}")
    
    # baseflow
    if baseflow_records:
        baseflow_df = pd.DataFrame(baseflow_records)
        baseflow_df['date'] = pd.to_datetime(baseflow_df['time'].dt.date)
        baseflow_daily = baseflow_df.groupby('date')['baseflow'].sum().reset_index()
        baseflow_daily = baseflow_daily[baseflow_daily['date'] <= pd.Timestamp(TRAIN_END_DATE)]
    else:
        baseflow_daily = pd.DataFrame({'date': pd.Series(dtype='datetime64[ns]'), 'baseflow': pd.Series(dtype='float64')})
    
    result_dfs.append(baseflow_daily[['date', 'baseflow']])
    
    # seepage
    if seepage_records:
        seepage_df = pd.DataFrame(seepage_records)
        seepage_df['date'] = pd.to_datetime(seepage_df['time'].dt.date)
        seepage_daily = seepage_df.groupby('date')['seepage'].sum().reset_index()
        seepage_daily = seepage_daily[seepage_daily['date'] <= pd.Timestamp(TRAIN_END_DATE)]
    else:
        seepage_daily = pd.DataFrame({'date': pd.Series(dtype='datetime64[ns]'), 'seepage': pd.Series(dtype='float64')})
    
    result_dfs.append(seepage_daily[['date', 'seepage']])
    
    # 6. 合并所有分量
    if not result_dfs:
        return None
    
    merged = result_dfs[0]
    for df in result_dfs[1:]:
        merged = pd.merge(merged, df, on='date', how='outer')
    
    merged = merged.fillna(0)
    
    print(f"流域 {wfdid}: 模拟流量分量 {len(merged)} 天")
    print(f"  变量: {[c for c in merged.columns if c != 'date']}")
    return merged


# 加载所有流域的模拟流量分量
sim_flow_dict = {}
for wfdid in wq_wfdids:
    sim_flow = get_sim_flow_components(wfdid, sim_results, river_to_wwtp)
    if sim_flow is not None:
        sim_flow_dict[wfdid] = sim_flow

print(f"\n成功加载 {len(sim_flow_dict)} 个流域的模拟流量分量")

# ==================== 5. 整合训练数据 ====================
def create_training_data(wfdid, wq_train, climate_data_dict, flow_data_dict, sim_flow_dict):
    """创建训练数据"""
    
    # 水质数据 - 只筛选需要的指标
    TARGET_VARS = ['Nitrogen, Total Oxidised as N', 'Orthophosphate, reactive as P']
    
    wq_wfdid = wq_train[(wq_train['wfdid'] == wfdid) & 
                         (wq_train['determinand.definition'].isin(TARGET_VARS))].copy()
    if len(wq_wfdid) == 0:
        return None
    
    wq_wfdid['date'] = pd.to_datetime(wq_wfdid['sample.sampleDateTime'].dt.date)
    wq_daily = wq_wfdid.groupby(['date', 'determinand.definition'])['result'].mean().reset_index()
    
    wq_pivot = wq_daily.pivot_table(
        index='date', columns='determinand.definition', values='result'
    ).reset_index()
    
    wq_pivot.rename(columns={
        'Nitrogen, Total Oxidised as N': 'no3',
        'Orthophosphate, reactive as P': 'po4',
    }, inplace=True)
    
    # 获取各类数据
    climate_data = climate_data_dict.get(wfdid)
    flow_data = flow_data_dict.get(wfdid)
    sim_flow = sim_flow_dict.get(wfdid)
    
    if climate_data is None or flow_data is None:
        return None
    
    # 合并
    merged = pd.merge(climate_data[['date', 'temperature', 'rainfall']], 
                     flow_data, on='date', how='inner')
    
    if sim_flow is not None:
        merged = pd.merge(merged, sim_flow, on='date', how='left')
    
    merged = pd.merge(merged, wq_pivot, on='date', how='left')
    
    # 只保留有水质数据的日期
    wq_cols = ['no3', 'po4']
    merged = merged.dropna(subset=wq_cols, how='all')
    
    # 填充缺失值
    for col in merged.columns:
        if col not in ['date', 'wfdid'] + wq_cols:
            merged[col] = merged[col].fillna(0)
    
    # 确定列
    base_cols = ['date', 'temperature', 'rainfall', 'flow']
    extra_cols = [c for c in merged.columns if c not in base_cols + wq_cols + ['wfdid']]
    cols = base_cols + extra_cols + wq_cols
    
    training_data = merged[cols].copy()
    training_data['wfdid'] = wfdid
    training_data = training_data.sort_values('date').reset_index(drop=True)
    
    print(f"流域 {wfdid}: {len(training_data)} 天训练数据")
    print(f"  特征: {[c for c in (base_cols + extra_cols) if c != 'date']}")
    print(f"  目标: {wq_cols}")
    
    return training_data


# 生成训练数据
training_data_dict = {}
for wfdid in wq_wfdids:
    training_data = create_training_data(wfdid, wq_train, climate_data_dict, flow_data_dict, sim_flow_dict)
    if training_data is not None and len(training_data) >= 100:
        training_data_dict[wfdid] = training_data

print(f"\n成功创建 {len(training_data_dict)} 个流域的训练数据")
# ==================== 6. 保存 ====================
output_dir = 'training_data'
os.makedirs(output_dir, exist_ok=True)

for wfdid, data in training_data_dict.items():
    file_path = os.path.join(output_dir, f"watershed_{wfdid}_train.csv")
    data.to_csv(file_path, index=False)
    print(f"保存: {file_path}")

# 统计摘要
summary_list = []
for wfdid, data in training_data_dict.items():
    wq_cols = [col for col in ['no3', 'po4'] if col in data.columns]
    feature_cols = [c for c in data.columns if c not in ['date', 'wfdid'] + wq_cols]
    stats = {
        'wfdid': wfdid,
        'records': len(data),
        'date_start': data['date'].min().strftime('%Y-%m-%d'),
        'date_end': data['date'].max().strftime('%Y-%m-%d'),
        'n_features': len(feature_cols),
        'features': ', '.join(feature_cols),
    }
    for col in wq_cols:
        valid = data[col].dropna()
        if len(valid) > 0:
            stats[f'{col}_count'] = len(valid)
            stats[f'{col}_mean'] = round(valid.mean(), 3)
    
    summary_list.append(stats)

summary_df = pd.DataFrame(summary_list)
summary_df.to_csv(os.path.join(output_dir, "training_summary.csv"), index=False)

print(f"\n完成！训练数据保存在: {os.path.abspath(output_dir)}")
print(summary_df[['wfdid', 'records', 'n_features', 'features']].to_string())

# 打印特征列名，方便后续配置
sample_wfdid = list(training_data_dict.keys())[0]
sample_cols = list(training_data_dict[sample_wfdid].columns)
feature_cols = [c for c in sample_cols if c not in ['date', 'wfdid', 'no3', 'po4']]
print(f"\n训练数据列名（以{sample_wfdid}为例）: {sample_cols}")
print(f"输入特征({len(feature_cols)}个): {feature_cols}")

# 生成MLP配置模板
print(f"\n# MLP var_config 模板:")
print("'var_config': {")
for col in feature_cols:
    print(f"    '{col}': {{'type': 'input', 'default': 0.0}},")
print(f"    'no3': {{'type': 'output', 'default': 0.0}},  # 或 'po4'")
print(f"}}")