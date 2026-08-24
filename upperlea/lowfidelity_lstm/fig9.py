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
from matplotlib.lines import Line2D

# ==================== 数据路径 ====================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'
mlp_data_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\models'
training_data_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\training_data'

# ==================== 加载共享数据 ====================
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)
cb_upper = cb[cb['wfdid'].isin(upper_lea_wfdid)]

# ==================== 选择的站点 ====================
selected_no3 = ['1818', '1821']
selected_po4 = ['1894', '1704']

# ==================== 读取模拟结果 ====================
results = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea_mlp.parquet')).set_index('time')
grouped = results.groupby('node')
available_nodes = set(grouped.groups.keys())

PREDICT_START = pd.Timestamp('2016-01-01')

wq_data = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\validation_wq_upper_lea.parquet")
wq_data['sample.sampleDateTime'] = pd.to_datetime(wq_data['sample.sampleDateTime'])

# ==================== 创建画布 ====================
fig = plt.figure(figsize=(11, 12))

gs = fig.add_gridspec(4, 2, height_ratios=[0.5, 0.01, 0.3, 0.3], width_ratios=[1, 1],
                      hspace=0.05, wspace=0.15,
                      # left=0.08, right=0.95, top=0.95, bottom=0.05
                      )

ax_a = fig.add_subplot(gs[0, 0])       # 左上：子流域边界+测站
ax_b1 = fig.add_subplot(gs[2, 0])      # 站点1 TON
ax_b2 = fig.add_subplot(gs[3, 0])      # 站点2 TON
ax_c1 = fig.add_subplot(gs[2, 1])      # 站点1 PO4
ax_c2 = fig.add_subplot(gs[3, 1])      # 站点2 PO4

# ==================== 图a：子流域边界 + 水质测站 ====================
cb_upper.plot(ax=ax_a, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)

wims_stations = gpd.read_file(r'D:\Huawei\神舟青年\model_paper\figs\intersected_wims_stations.geojson')
wq_wfdids = ['1684', '1686', '1695', '1704', '1818', '1821', '1894']

stations_filtered = wims_stations[wims_stations['index'].astype(str).isin(wq_wfdids)]

for idx, row in stations_filtered.iterrows():
    centroid = row.geometry.centroid
    ax_a.scatter(centroid.x, centroid.y, marker='s', s=60, c='red', 
                 edgecolors='black', linewidth=0.5, zorder=3)

ax_a.axis('off')
bounds = cb_upper.total_bounds
x_margin = (bounds[2] - bounds[0]) * 0.02
y_margin = (bounds[3] - bounds[1]) * 0.02
ax_a.set_xlim(bounds[0] - x_margin, bounds[2] + x_margin)
ax_a.set_ylim(bounds[1] - y_margin, bounds[3] + y_margin)

# ==================== 绘制时间序列子图 ====================
# 布局：左列no3（2个站点），右列po4（2个站点）
b_axes = [ax_b1, ax_b2]  # no3
c_axes = [ax_c1, ax_c2]  # po4

def plot_series(ax, wfdid, target_var, grouped, available_nodes, 
                wq_data, PREDICT_START, mlp_data_dir, training_data_dir, show_legend=False):
    """在指定轴上绘制单个站点的三期数据"""
    obs_col = f'{target_var}_obs'
    
    # ===== 1. 训练/验证期 =====
    train_csv_data = os.path.join(training_data_dir, f'watershed_{wfdid}_train.csv')
    
    if os.path.exists(train_csv_data):
        data_full = pd.read_csv(train_csv_data)
        dates_train = pd.to_datetime(data_full['date'])
        n_total = len(dates_train)
        n_train = int(n_total * 0.8)
    else:
        dates_train = None
        n_train = 0
    
    train_csv = os.path.join(mlp_data_dir, f'train_data_{wfdid}_{target_var}.csv')
    
    if os.path.exists(train_csv) and dates_train is not None:
        train_df = pd.read_csv(train_csv)
        preds = train_df['predicted'].values
        targs = train_df['observed'].values
        
        n_plot = min(len(preds), len(dates_train))
        plot_dates = dates_train[:n_plot]
        
        ax.scatter(plot_dates, targs[:n_plot], c='black', s=10, marker='o', alpha=0.7, zorder=2)
        # ax.plot(plot_dates[:n_train], preds[:n_train], c='blue', linewidth=1.2, alpha=0.7)
        # ===== 分段绘制，检测大间隔（>540天）断开 =====
        gap_threshold = pd.Timedelta(days=540)
        def plot_segments(ax, dates, values, gap_threshold, **kwargs):
            """分段绘制，遇到大间隔断开"""
            if len(dates) == 0:
                return
            dates = pd.to_datetime(dates)
            values = np.array(values)
            # 找断点
            gaps = np.diff(dates) > gap_threshold
            break_indices = np.where(gaps)[0] + 1
            segments = np.split(np.arange(len(dates)), break_indices)
            for seg in segments:
                if len(seg) > 0:
                    ax.plot(dates[seg], values[seg], **kwargs)
        # 训练期分段
        plot_segments(ax, plot_dates[:n_train], preds[:n_train], gap_threshold, 
                      c='blue', linewidth=1.2, alpha=0.7)
        
        ax.plot(plot_dates[n_train:], preds[n_train:], c='green', linewidth=1.2, alpha=0.8)
        ax.axvline(x=plot_dates[n_train-1], color='red', linestyle='--', alpha=0.4)
    
    # ===== 2. 预测期 =====
    node_name = f'wq_mlp_{wfdid}_{target_var}'
    
    if node_name in available_nodes:
        mlp_results = grouped.get_group(node_name)
        mlp_pivot = mlp_results.pivot_table(index=mlp_results.index, columns='variable', values='value')
        
        mlp_predict = mlp_pivot[mlp_pivot.index >= PREDICT_START]
        
        if len(mlp_predict) > 0 and target_var in mlp_predict.columns:
            ax.plot(mlp_predict.index, mlp_predict[target_var], c='orange', linewidth=1.2, alpha=0.8)
        
        wq_wfdid = wq_data[(wq_data['wfdid'] == wfdid) & 
                           (wq_data['sample.sampleDateTime'] >= PREDICT_START)].copy()
        
        if len(wq_wfdid) > 0:
            wq_wfdid['date'] = pd.to_datetime(wq_wfdid['sample.sampleDateTime'].dt.date)
            wq_daily = wq_wfdid.groupby(['date', 'determinand.definition'])['result'].mean().reset_index()
            wq_daily['date'] = pd.to_datetime(wq_daily['date'])
            wq_obs = wq_daily.pivot_table(index='date', columns='determinand.definition', values='result').reset_index()
            wq_obs.columns.name = None
            wq_obs.rename(columns={
                'Nitrogen, Total Oxidised as N': 'no3_obs',
                'Orthophosphate, reactive as P': 'po4_obs',
            }, inplace=True)
            
            if obs_col in wq_obs.columns:
                valid = wq_obs[['date', obs_col]].dropna()
                ax.scatter(valid['date'], valid[obs_col], c='red', s=20, marker='o', alpha=0.7, zorder=3)
    
    ax.set_ylabel(f'{target_var.upper()}\n(mg/L)', fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(True, alpha=0.3)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.set_title(f'Watershed {wfdid}', fontsize=9, loc='left')
    ax.set_xlim([pd.to_datetime('2000-01-01'), pd.to_datetime('2021-01-01')])
    
    # if show_legend:
    #     legend_elements = [
    #         Line2D([0], [0], marker='o', color='none', markerfacecolor='black', markersize=6, label='Observed (Train/Val)'),
    #         Line2D([0], [0], color='blue', linewidth=1.2, label='Predicted (Train)'),
    #         Line2D([0], [0], color='green', linewidth=1.2, label='Predicted (Val)'),
    #         Line2D([0], [0], color='orange', linewidth=1.2, label='Predicted (Test)'),
    #         Line2D([0], [0], marker='o', color='none', markerfacecolor='red', markersize=6, label='Observed (Test)'),
    #         Line2D([0], [0], color='red', linestyle='--', linewidth=1, label='Train/Val Split'),
    #     ]
    #     ax.legend(handles=legend_elements, fontsize=7, frameon=False, 
    #               loc='upper left', bbox_to_anchor=(0.0, 1.15), ncol=3)

for i, (wfdid, ax) in enumerate(zip(selected_no3, b_axes)):
    plot_series(ax, wfdid, 'no3', grouped, available_nodes, 
                wq_data, PREDICT_START, mlp_data_dir, training_data_dir, show_legend=(i==0))

for i, (wfdid, ax) in enumerate(zip(selected_po4, c_axes)):
    plot_series(ax, wfdid, 'po4', grouped, available_nodes, 
                wq_data, PREDICT_START, mlp_data_dir, training_data_dir, show_legend=False)

# ==================== 保存 ====================
os.makedirs(figs_dir, exist_ok=True)
plt.savefig(os.path.join(figs_dir, 'fig9.png'), dpi=300, bbox_inches='tight')
plt.show()

print(f"\n完成! 图表保存在: {figs_dir}")