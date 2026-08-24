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
import json
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from functools import lru_cache

# ==================== 数据路径 ====================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'

# ==================== 加载共享数据 ====================
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)
cb_upper = cb[cb['wfdid'].isin(upper_lea_wfdid)]

df_parquet = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea.parquet'))
df_sim = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
df_sim['time'] = pd.to_datetime(df_sim['time'])

val_flows = pd.read_parquet(os.path.join(data_dir, "validation_flows.gzip"))

with open(os.path.join(sim_results_dir, 'simulation_results_upper_lea.json'), 'r', encoding='utf-8') as f:
    json_data = json.load(f)

t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2015-12-31')

# ==================== 创建画布 ====================
fig = plt.figure(figsize=(11, 10))

gs = fig.add_gridspec(5, 2, height_ratios=[0.35, 0.35, 0.5, 0.5, 0.5], width_ratios=[1.5, 2.5],
                      # left=0.08, right=0.95, top=0.95, bottom=0.05,
                      hspace=0, wspace=0.15)

ax_a = fig.add_subplot(gs[0:2, 0])    # 左上：子流域边界（占2行）
ax_c1 = fig.add_subplot(gs[0, 1])     # 右上：流量1695（占1行）
ax_c2 = fig.add_subplot(gs[1, 1], sharex=ax_c1)  # 右中上：流量1703（占1行，共享x轴）
ax_d = fig.add_subplot(gs[2:5, 1])    # 右下：饼图（占3行）
# 左下半 gs[2:5, 0] 留白

# ==================== 图a：子流域边界（左上） ====================
cb_upper.plot(ax=ax_a, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)
ax_a.axis('off')

# 放大内容：调整边界范围使子流域更居中
bounds = cb_upper.total_bounds
x_margin = (bounds[2] - bounds[0]) * 0.02
y_margin = (bounds[3] - bounds[1]) * 0.02
ax_a.set_xlim(bounds[0] - x_margin, bounds[2] + x_margin)
ax_a.set_ylim(bounds[1] - y_margin, bounds[3] + y_margin)

# 将以下wfdid填充红色
high_fidelity_wfdids = ['1683', '1823']




# ==================== 图c1/c2：地下水位对比 ====================
# 只绘制的井位
wells_to_plot = ['31ee2d1f-df9f-461c-bb77-2aca294250fe-gw-dipped-i-mAOD-qualified',
                 '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified'
                 ]

# ── 与观测水头时间序列对比 ──
obs_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'

inside_map = {
    '31ee2d1f-df9f-461c-bb77-2aca294250fe-gw-dipped-i-mAOD-qualified': (103, 30),
    '5f1ad9ed-45ff-42fc-b97d-aaff93de1ef0-gw-dipped-i-mAOD-qualified': (100, 25),
    '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified': (82, 1),
    '7fab534d-fd57-4432-8676-aab4e8c066d2-gw-dipped-i-mAOD-qualified': (60, 93),
    'e4b324b5-60f9-48c2-9d64-d89d22a5305e-gw-dipped-i-mAOD-qualified': (76, 60),
}

head_all = headobj.get_alldata()
head_all = head_all[:, 0, :, :]
head_last_2d = head_all[-1].copy()
head_last_2d[head_last_2d > 1e10] = np.nan

fig, ax = plt.subplots(figsize=(10, 8))
im = ax.imshow(head_last_2d, cmap='Blues', origin='lower', alpha=0.6)
plt.colorbar(im, ax=ax, label='Head (m)', shrink=0.7)
for bid, (r, c) in inside_map.items():
    ax.scatter(c, r, s=100, c='red', marker='o', edgecolors='black', linewidth=1, zorder=5)
    ax.annotate(bid[:5], (c, r), xytext=(8, 8), textcoords='offset points', 
                fontsize=8, color='red', fontweight='bold')
ax.set_xlabel('Column')
ax.set_ylabel('Row')
ax.set_title('Observation Wells (inside boreholes)')
plt.tight_layout()
plt.show()

sim_dates = pd.date_range('2000-01-01', periods=head_all.shape[0], freq='D')

n_boreholes = len(inside_map)
fig, axes = plt.subplots(n_boreholes, 1, figsize=(14, 3*n_boreholes))
if n_boreholes == 1:
    axes = [axes]

for i, (bid, (r, c)) in enumerate(inside_map.items()):
    sim_head = head_all[:, r, c]
    
    obs_file = None
    for f in os.listdir(obs_dir):
        if bid[:20] in f and f.endswith('.csv'):
            obs_file = os.path.join(obs_dir, f)
            break
    
    if obs_file is None:
        print(f"  [WARN] {bid[:20]}... 无观测文件")
        axes[i].text(0.5, 0.5, f'{bid[:30]}...\n无观测数据', ha='center', va='center', transform=axes[i].transAxes)
        continue
    
    obs = pd.read_csv(obs_file)
    obs['date'] = pd.to_datetime(obs['date'])
    obs = obs[obs['date'].isin(sim_dates)]#obs[obs['date'] >= '2000-01-01']
    
    if len(obs) == 0:
        axes[i].text(0.5, 0.5, f'{bid[:30]}...\n2000年后无数据', ha='center', va='center', transform=axes[i].transAxes)
        continue
    
    axes[i].scatter(obs['date'], obs['value'], s=10, c='blue', alpha=0.6, label='Observed')
    axes[i].plot(sim_dates, sim_head, 'r-', linewidth=1, label='Simulated')
    
    axes[i].set_ylabel('Head (m)')
    axes[i].set_title(f'{bid[:50]}... (row={r}, col={c})')
    axes[i].legend(fontsize=8, loc='upper right')
    axes[i].grid(True, alpha=0.3)

plt.tight_layout()
plt.show()


    # 右上角标注 NSE
    ax_c.text(0.98, 0.95, f'NSE = {nse:.2f}', transform=ax_c.transAxes,
              fontsize=9, ha='right', va='top', 
              # bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7, edgecolor='none')
              )

# 共享 ylabel，放在两个流量子图中间
ax_c1.set_ylabel('Flow (m³/s)', fontsize=9)
ax_c1.yaxis.set_label_coords(-0.05, -0.05)

# 共享图例（放在第二个子图底部外侧居中）
handles, labels = ax_c1.get_legend_handles_labels()
ax_c1.legend(handles, labels, loc='upper left', bbox_to_anchor=(0.6, 1.2), 
             fontsize=8, frameon=False, ncol=2)

# 隐藏第一个子图的x轴标签
plt.setp(ax_c1.get_xticklabels(), visible=False)

#
