# -*- coding: utf-8 -*-
"""
Created on Sun Aug 23 15:46:41 2026

@author: leyan
"""
import os
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

# ==================== 数据路径 ====================
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
mlp_data_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\models'
training_data_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\training_data'
figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'

# ==================== 所有站点 ====================
all_wfdids = ['1684', '1686', '1695', '1704', '1818', '1821', '1894']
selected_n = ['1818', '1821']
selected_p = ['1894', '1704']
# ==================== 读取模拟结果 ====================
results = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea_mlp.parquet')).set_index('time')
grouped = results.groupby('node')
available_nodes = set(grouped.groups.keys())

PREDICT_START = pd.Timestamp('2016-01-01')

wq_data = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\validation_wq_upper_lea.parquet")
wq_data['sample.sampleDateTime'] = pd.to_datetime(wq_data['sample.sampleDateTime'])

# ==================== 创建画布 ====================
n_wfdids = len(all_wfdids)

fig, axes = plt.subplots(n_wfdids, 2, figsize=(20, 3 * n_wfdids))

for i, wfdid in enumerate(all_wfdids):
    train_csv_data = os.path.join(training_data_dir, f'watershed_{wfdid}_train.csv')
    
    if os.path.exists(train_csv_data):
        data_full = pd.read_csv(train_csv_data)
        dates_train = pd.to_datetime(data_full['date'])
        n_total = len(dates_train)
        n_train = int(n_total * 0.8)
    else:
        dates_train = None
        n_train = 0
    
    for j, target_var in enumerate(['no3', 'po4']):
        ax = axes[i, j]
        obs_col = f'{target_var}_obs'
        
        # ===== 1. 训练/验证期 =====
        train_csv = os.path.join(mlp_data_dir, f'train_data_{wfdid}_{target_var}.csv')
        
        if os.path.exists(train_csv) and dates_train is not None:
            train_df = pd.read_csv(train_csv)
            preds = train_df['predicted'].values
            targs = train_df['observed'].values
            
            n_plot = min(len(preds), len(dates_train))
            plot_dates = dates_train[:n_plot]
            
            ax.scatter(plot_dates, targs[:n_plot], c='black', s=10, marker='o', alpha=0.7, zorder=2)
            ax.plot(plot_dates[:n_train], preds[:n_train], c='blue', linewidth=1.2, alpha=0.7)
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
        
        if j == 0:
            ax.set_title(f'Watershed {wfdid}', fontsize=9, loc='left')
        
        if i == 0 and j == 0:
            legend_elements = [
                Line2D([0], [0], marker='o', color='none', markerfacecolor='black', markersize=6, label='Observed (Train/Val)'),
                Line2D([0], [0], color='blue', linewidth=1.2, label='Predicted (Train)'),
                Line2D([0], [0], color='green', linewidth=1.2, label='Predicted (Val)'),
                Line2D([0], [0], color='orange', linewidth=1.2, label='Predicted (Test)'),
                Line2D([0], [0], marker='o', color='none', markerfacecolor='red', markersize=6, label='Observed (Test)'),
                Line2D([0], [0], color='red', linestyle='--', linewidth=1, label='Train/Val Split'),
            ]
            ax.legend(handles=legend_elements, fontsize=7, frameon=False, 
                      loc='upper left', bbox_to_anchor=(0.0, 1.15), ncol=3)

axes[0, 0].set_title('TON (NO3)', fontsize=12, loc='center', pad=30)
axes[0, 1].set_title('PO4', fontsize=12, loc='center', pad=30)

plt.tight_layout()
plt.show()
