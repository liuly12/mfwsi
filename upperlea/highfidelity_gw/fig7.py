# -*- coding: utf-8 -*-
"""
Created on Thu Aug 20 09:52:35 2026

@author: leyan
"""
# plot_gw_comparison.py - 在 geopandas 环境运行
import os
import pandas as pd
import geopandas as gpd
from matplotlib import pyplot as plt
import numpy as np
import json
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

# ==================== 数据路径 ====================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'
figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'
gw_data_dir = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_gw\gw_comparison_data'

# ==================== 加载共享数据 ====================
upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
                   '1701', '1818', '1821', '1892', '1820', '1819', '1822',
                   '1683', '1695', '1704', '1700', '1702', '1697',
                   '1703', '1694']

cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)
cb_upper = cb[cb['wfdid'].isin(upper_lea_wfdid)]

# ==================== 读取提取的数据 ====================
with open(os.path.join(gw_data_dir, 'model_meta.json'), 'r') as f:
    meta = json.load(f)

head_mean_base = np.load(os.path.join(gw_data_dir, 'head_mean_base.npy'))
head_mean_dw = np.load(os.path.join(gw_data_dir, 'head_mean_doublewell.npy'))
head_all_base = np.load(os.path.join(gw_data_dir, 'head_all_base.npy'))
head_all_dw = np.load(os.path.join(gw_data_dir, 'head_all_doublewell.npy'))

riv_data_base = pd.read_csv(os.path.join(gw_data_dir, 'riv_data_base.csv'))
riv_data_dw = pd.read_csv(os.path.join(gw_data_dir, 'riv_data_doublewell.csv'))
top5_wells = pd.read_csv(os.path.join(gw_data_dir, 'top5_wells.csv'))

with open(os.path.join(gw_data_dir, 'well_map.json'), 'r') as f:
    well_map = json.load(f)

models = {
    'base': {'head_mean': head_mean_base, 'head_all': head_all_base, 'riv_data': riv_data_base},
    'doublewell': {'head_mean': head_mean_dw, 'head_all': head_all_dw, 'riv_data': riv_data_dw},
}

# ==================== 创建画布 ====================
fig = plt.figure(figsize=(11, 12))

gs = fig.add_gridspec(6, 4, height_ratios=[1, 0.25, 0.35, 0.25, 0.35, 0.35], width_ratios=[1, 0.15, 0.5, 0.5],
                      hspace=0, wspace=0,
                      # left=0.08, right=0.95, top=0.95, bottom=0.05
                      )

ax_a = fig.add_subplot(gs[0, 0])       # 左上：子流域边界
ax_b1 = fig.add_subplot(gs[2, 0])      # 观测井1
ax_b2 = fig.add_subplot(gs[2, 2:4])    # 观测井2
ax_c = fig.add_subplot(gs[4:6, 0])     # 左下：平面水头对比
ax_d1 = fig.add_subplot(gs[4, 2])      # 井剖面1
ax_d2 = fig.add_subplot(gs[4, 3])      # 井剖面2
ax_e = fig.add_subplot(gs[5, 2:4])     # 河流流量对比柱状图

# ==================== 图a：子流域边界 ====================
cb_upper.plot(ax=ax_a, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)

high_fidelity_wfdids = ['1683', '1823']
cb_hf = cb_upper[cb_upper['wfdid'].isin(high_fidelity_wfdids)]
cb_hf.plot(ax=ax_a, facecolor='red', edgecolor='darkred', linewidth=0.5, alpha=0.4, zorder=2)

ax_a.axis('off')
bounds = cb_upper.total_bounds
x_margin = (bounds[2] - bounds[0]) * 0.02
y_margin = (bounds[3] - bounds[1]) * 0.02
ax_a.set_xlim(bounds[0] - x_margin, bounds[2] + x_margin)
ax_a.set_ylim(bounds[1] - y_margin, bounds[3] + y_margin)

# ==================== 图b1/b2：地下水位时间序列（只画base） ====================
sim_dates = pd.date_range('2000-01-01', periods=head_all_base.shape[0], freq='D')

b_axes = [ax_b1, ax_b2]
well_keys = list(well_map.keys())

for i, key in enumerate(well_keys[:2]):
    ax = b_axes[i]
    r, c = well_map[key]['row'], well_map[key]['col']
    bid = well_map[key]['bid']
    
    obs_file = os.path.join(gw_data_dir, f'obs_well_{key}.csv')
    obs = pd.read_csv(obs_file)
    obs['date'] = pd.to_datetime(obs['date'])
    obs = obs[obs['date'] <= pd.Timestamp('2016-01-01')]
    
    # 只画base模拟
    sim_head = models['base']['head_all'][:, r, c]
    
    ax.scatter(obs['date'], obs['value'], s=8, c='blue', alpha=0.6, label='Observed', zorder=2)
    ax.plot(sim_dates[:len(sim_head)], sim_head, color='green', linewidth=1, label='Base', alpha=0.8)
    
    # 计算NSE
    obs_common = obs[obs['date'].isin(sim_dates)]
    if len(obs_common) > 10:
        sim_series = pd.Series(sim_head, index=sim_dates[:len(sim_head)])
        common_dates = obs_common['date'].values
        obs_vals = obs_common['value'].values
        sim_vals = sim_series.loc[common_dates].values
        nse = 1 - np.sum((obs_vals - sim_vals)**2) / np.sum((obs_vals - obs_vals.mean())**2)
        rmse = np.sqrt(np.mean((obs_vals - sim_vals)**2))
        # 左上角标注
        ax.text(0.02, 0.95, f'NSE={nse:.2f}\nRMSE={rmse:.2f}', transform=ax.transAxes,
                fontsize=7, ha='left', va='top')
    
    ax.set_ylabel('Head (m)', fontsize=8)
    ax.set_title(f'{bid[:20]}...', fontsize=8, loc='left')
    
    # grid只画横线
    ax.grid(True, alpha=0.3, axis='y')
    
    # 去掉四边frame
    for spine in ax.spines.values():
        spine.set_visible(False)
    
    ax.tick_params(labelsize=7, left=True, bottom=False)
    ax.set_xlim([pd.Timestamp('2000-01-01'), pd.Timestamp('2016-01-01')])
    
    # 图例右上角外面
    if i == 1:
        ax.legend(fontsize=8, loc='upper left', bbox_to_anchor=(0.6, 1.0), frameon=False, ncols = 2)

# ==================== 图c：平面水头对比（只画d1/d2井位） ====================
colors_contour = {'base': 'green', 'doublewell': 'red'}

# 取第2和第3个井位
selected_wells = top5_wells.iloc[1:3].copy()
selected_wells = selected_wells.reset_index(drop=True)

for name, model in models.items():
    head_mean = model['head_mean']
    valid = head_mean[~np.isnan(head_mean)]
    hmin = np.floor(np.nanmin(valid) / 10) * 10
    hmax = np.ceil(np.nanmax(valid) / 10) * 10
    if hmax - hmin > 200:
        levels = np.linspace(hmin, hmax, 20)
    else:
        levels = np.arange(hmin, hmax + 10, 10)
    
    cs = ax_c.contour(head_mean, levels=levels, colors=colors_contour[name], 
                      linewidths=0.8, origin='lower', alpha=0.8)
    ax_c.clabel(cs, inline=1, fontsize=6, fmt='%.0f')
    
    riv_rows = model['riv_data']['row'].values
    riv_cols = model['riv_data']['col'].values
    ax_c.scatter(riv_cols, riv_rows, s=1, c='deepskyblue', alpha=0.5)

# # 画选中的2个井位
# for i, (_, row) in enumerate(selected_wells.iterrows()):
#     wr, wc = int(row['row']), int(row['col'])
#     ax_c.plot(wc, wr, 'o', color='red', markersize=8, zorder=10)
#     ax_c.annotate(f'{i+1}', (wc, wr), xytext=(6, 6), textcoords='offset points', 
#                   fontsize=8, color='darkred', fontweight='bold')

# 画横剖面位置（沿列方向的虚线）
for i, (_, row) in enumerate(selected_wells.iterrows()):
    wc = int(row['col'])
    ax_c.axvline(x=wc, color='red', linestyle='--', linewidth=1, alpha=0.6)
    ax_c.text(wc, meta['nrow'] - 2, f'{i+1}-{i+1}', fontsize=7, color='red', ha='center')

# 画边界网格
# 从 head_mean 找 NaN 边界
head_base = models['base']['head_mean']
active_mask = ~np.isnan(head_base)
edge_rows, edge_cols = [], []
for r in range(active_mask.shape[0]):
    for c in range(active_mask.shape[1]):
        if active_mask[r, c]:
            neighbors = [(r-1,c), (r+1,c), (r,c-1), (r,c+1)]
            for nr, nc in neighbors:
                if nr < 0 or nr >= active_mask.shape[0] or nc < 0 or nc >= active_mask.shape[1]:
                    edge_rows.append(r)
                    edge_cols.append(c)
                    break
                elif not active_mask[nr, nc]:
                    edge_rows.append(r)
                    edge_cols.append(c)
                    break

ax_c.scatter(edge_cols, edge_rows, s=0.5, c='grey', alpha=0.5, marker='s', zorder=1)

legend_elements = [
    Line2D([0], [0], color='green', linewidth=1.5, label='Base'),
    Line2D([0], [0], color='red', linewidth=1.5, label='DoubleWell'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor='deepskyblue', 
           markersize=5, label='River'),
]
ax_c.legend(handles=legend_elements, fontsize=7, loc='upper right', frameon=False)
ax_c.set_xlabel('Column', fontsize=8)
ax_c.set_ylabel('Row', fontsize=8)
ax_c.set_title('Mean GW Head', fontsize=9, loc='left')
ax_c.set_aspect('equal')
# ax_c.tick_params(labelsize=7)

# ==================== 图d1/d2：井位横剖面（沿列方向，x从0开始） ====================
d_axes = [ax_d1, ax_d2]

for i, (_, row) in enumerate(selected_wells.iterrows()):
    ax_xs = d_axes[i]
    wr, wc = int(row['row']), int(row['col'])
    
    for name, model in models.items():
        head_col = model['head_mean'][:, wc]
        y_pos_raw = np.arange(meta['nrow']) * meta['delc']
        y_pos = y_pos_raw - y_pos_raw[0]  # 从0开始
        color = 'green' if name == 'base' else 'red'
        ax_xs.plot(y_pos, head_col, color=color, linewidth=1.2, label=name)
    
    # 井位标记线也相应平移
    well_pos = (wr + 0.5) * meta['delc'] - (0.5 * meta['delc'])
    ax_xs.axvline(x=well_pos, color='red', linestyle=':', linewidth=1)
    
    ax_xs.set_title(f'{i+1}-{i+1} (Col {wc})', fontsize=8, loc='left')
    ax_xs.set_xlabel('Distance (m)', fontsize=7)
    ax_xs.set_ylabel('Head (m)', fontsize=7)
    if i == 0:
        ax_xs.legend(fontsize=6, frameon=False)
    ax_xs.grid(True, alpha=0.3)
    ax_xs.tick_params(labelsize=6)

# ==================== 图e：河流流量对比柱状图 ====================
wfdids_to_plot = ['1683', '1701', '1695']
bar_width = 0.35
x_positions = np.arange(len(wfdids_to_plot))

base_means = []
dw_means = []
reductions = []

for wfdid in wfdids_to_plot:
    means = {}
    for name in ['base', 'doublewell']:
        fpath = os.path.join(gw_data_dir, f'river_flow_{name}_{wfdid}.csv')
        if os.path.exists(fpath):
            flow = pd.read_csv(fpath, index_col=0, parse_dates=True)
            means[name] = flow['value'].mean()
        else:
            means[name] = 0
    
    base_means.append(means['base'])
    dw_means.append(means['doublewell'])
    red = (means['base'] - means['doublewell']) / means['base'] * 100 if means['base'] > 0 else 0
    reductions.append(red)

bars1 = ax_e.bar(x_positions - bar_width/2, base_means, bar_width, color='green', alpha=0.7, label='Base')
bars2 = ax_e.bar(x_positions + bar_width/2, dw_means, bar_width, color='red', alpha=0.7, label='DoubleWell')

for i, (b, d, r) in enumerate(zip(base_means, dw_means, reductions)):
    ax_e.text(x_positions[i], max(b, d) + 0.02, f'-{r:.1f}%', ha='center', va='bottom', fontsize=7, color='darkred')

ax_e.set_xticks(x_positions)
ax_e.set_xticklabels([f'{w}-river' for w in wfdids_to_plot], fontsize=8)
ax_e.set_ylabel('Mean Flow (m³/s)', fontsize=8)
ax_e.set_title('River Outflow Reduction', fontsize=9, loc='left')
ax_e.legend(fontsize=7, frameon=False)
ax_e.grid(True, alpha=0.3, axis='y')
ax_e.tick_params(labelsize=7)
ax_e.spines['top'].set_visible(False)
ax_e.spines['right'].set_visible(False)
ax_e.spines['left'].set_visible(False)
ax_e.spines['bottom'].set_visible(False)
# ==================== 保存 ====================
os.makedirs(figs_dir, exist_ok=True)
plt.savefig(os.path.join(figs_dir, 'fig7.png'), dpi=300, bbox_inches='tight')
plt.show()

print(f"\n完成! 图表保存在: {figs_dir}")
# import os
# import pandas as pd
# import geopandas as gpd
# from matplotlib import pyplot as plt
# import numpy as np
# import json
# from matplotlib.patches import Patch, Circle
# from functools import lru_cache

# # ==================== 数据路径 ====================
# data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'
# sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
# figs_dir = r'D:\Huawei\神舟青年\model_paper\figs'
# flow_metrics_path = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\plots\generalhead\flow_metrics.csv'

# # ==================== 加载共享数据 ====================
# upper_lea_wfdid = ['1823', '1685', '1684', '1893', '1896', '1894', '1895', '1686',
#                    '1701', '1818', '1821', '1892', '1820', '1819', '1822',
#                    '1683', '1695', '1704', '1700', '1702', '1697',
#                    '1703', '1694']

# cb = gpd.read_file(os.path.join(data_dir, "subcatchments.geojson")).set_crs(27700, allow_override=True)
# cb_upper = cb[cb['wfdid'].isin(upper_lea_wfdid)]

# df_parquet = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_upper_lea.parquet'))
# df_sim = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
# df_sim['time'] = pd.to_datetime(df_sim['time'])

# val_flows = pd.read_parquet(os.path.join(data_dir, "validation_flows.gzip"))
# river = gpd.read_file(os.path.join(data_dir, "river.geojson")).set_crs(27700, allow_override=True)
# nrfa = gpd.read_file(os.path.join(data_dir, "nrfa.geojson")).set_crs(27700, allow_override=True)

# with open(os.path.join(sim_results_dir, 'simulation_results_upper_lea.json'), 'r', encoding='utf-8') as f:
#     json_data = json.load(f)

# t_start = pd.to_datetime('2000-01-01')
# t_end = pd.to_datetime('2015-12-31')

# # ==================== 创建画布 ====================
# fig = plt.figure(figsize=(11, 12))

# gs = fig.add_gridspec(6, 3, height_ratios=[1, 0.25, 0.25, 0.25, 0.5, 0.5], width_ratios=[1, 0.5, 0.5],
#                       hspace=0.0, 
#                       wspace=0.15,
#                       # left=0.08, right=0.95, top=0.95, bottom=0.05
#                       )

# ax_a = fig.add_subplot(gs[0, 0])       # 左上：子流域边界
# ax_b1 = fig.add_subplot(gs[2, 0])
# ax_b2 = fig.add_subplot(gs[2, 1:3])
# ax_c = fig.add_subplot(gs[4:6, 0])
# ax_d1 = fig.add_subplot(gs[4, 1])
# ax_d2 = fig.add_subplot(gs[4, 2])
# ax_e = fig.add_subplot(gs[5, 1:3])

# # ==================== 图a：子流域边界（左上） ====================
# cb_upper.plot(ax=ax_a, facecolor='none', edgecolor='lightgrey', linewidth=0.8, zorder=1)
# ax_a.axis('off')

# bounds = cb_upper.total_bounds
# x_margin = (bounds[2] - bounds[0]) * 0.02
# y_margin = (bounds[3] - bounds[1]) * 0.02
# ax_a.set_xlim(bounds[0] - x_margin, bounds[2] + x_margin)
# ax_a.set_ylim(bounds[1] - y_margin, bounds[3] + y_margin)

# # 将以下wfdid填充红色
# high_fidelity_wfdids = ['1683', '1823']

# # ==================== 图b1/b2：地下水位对比 （分别占据两列） ====================
# # ── 与观测水头时间序列对比 ──
# obs_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'

# inside_map = {
#     '31ee2d1f-df9f-461c-bb77-2aca294250fe-gw-dipped-i-mAOD-qualified': (103, 30),
#     # '5f1ad9ed-45ff-42fc-b97d-aaff93de1ef0-gw-dipped-i-mAOD-qualified': (100, 25),
#     '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified': (82, 1),
#     # '7fab534d-fd57-4432-8676-aab4e8c066d2-gw-dipped-i-mAOD-qualified': (60, 93),
#     # 'e4b324b5-60f9-48c2-9d64-d89d22a5305e-gw-dipped-i-mAOD-qualified': (76, 60),
# }

# head_all = headobj.get_alldata()
# head_all = head_all[:, 0, :, :]
# head_last_2d = head_all[-1].copy()
# head_last_2d[head_last_2d > 1e10] = np.nan

# sim_dates = pd.date_range('2000-01-01', periods=head_all.shape[0], freq='D')

# n_boreholes = len(inside_map)
# fig, axes = plt.subplots(n_boreholes, 1, figsize=(14, 3*n_boreholes))
# if n_boreholes == 1:
#     axes = [axes]

# for i, (bid, (r, c)) in enumerate(inside_map.items()):
#     sim_head = head_all[:, r, c]
    
#     obs_file = None
#     for f in os.listdir(obs_dir):
#         if bid[:20] in f and f.endswith('.csv'):
#             obs_file = os.path.join(obs_dir, f)
#             break
    
#     if obs_file is None:
#         print(f"  [WARN] {bid[:20]}... 无观测文件")
#         axes[i].text(0.5, 0.5, f'{bid[:30]}...\n无观测数据', ha='center', va='center', transform=axes[i].transAxes)
#         continue
    
#     obs = pd.read_csv(obs_file)
#     obs['date'] = pd.to_datetime(obs['date'])
#     obs = obs[obs['date'].isin(sim_dates)]#obs[obs['date'] >= '2000-01-01']
    
#     if len(obs) == 0:
#         axes[i].text(0.5, 0.5, f'{bid[:30]}...\n2000年后无数据', ha='center', va='center', transform=axes[i].transAxes)
#         continue
    
#     axes[i].scatter(obs['date'], obs['value'], s=10, c='blue', alpha=0.6, label='Observed')
#     axes[i].plot(sim_dates, sim_head, 'r-', linewidth=1, label='Simulated')
    
#     axes[i].set_ylabel('Head (m)')
#     axes[i].set_title(f'{bid[:50]}... (row={r}, col={c})')
#     axes[i].legend(fontsize=8, loc='upper right')
#     axes[i].grid(True, alpha=0.3)
#     # 右上角标注NSE与RMSE

# plt.tight_layout()
# plt.show()

# # ==================== 以下图片均为两个模型结果的对比 ========
# # ==================== 图c：平面地下水位对比（占据第一列） ====================
# fig, ax = plt.subplots(1, 1, figsize=(12, 10))

# colors_contour = {'base': 'green', 'doublewell': 'red'}

# for name, model in models.items():
#     head_mean = np.nanmean(model['head_all'], axis=0)
    
#     # 等值线
#     valid = head_mean[~np.isnan(head_mean)]
#     hmin = np.floor(np.nanmin(valid) / 10) * 10
#     hmax = np.ceil(np.nanmax(valid) / 10) * 10
#     levels = np.arange(hmin, hmax + 10, 10)
    
#     cs = ax.contour(head_mean, levels=levels, colors=colors_contour[name], 
#                     linewidths=1.0, origin='lower', alpha=0.8)
#     ax.clabel(cs, inline=1, fontsize=7, fmt='%.0f')
    
#     # 河流
#     riv_rows = [r['row'] for r in model['riv_data']]
#     riv_cols = [r['col'] for r in model['riv_data']]
#     ax.scatter(riv_cols, riv_rows, s=2, c='deepskyblue', alpha=0.5)
    
#     # 要画出网格边界或者流域边界

# # 横剖面标志线（沿行方向）
# ax_plan.axhline(y=wr, color='red', linestyle='--', linewidth=1))

# # 图例
# from matplotlib.lines import Line2D
# legend_elements = [
#     Line2D([0], [0], color='green', linewidth=1.5, label='Base Model'),
#     Line2D([0], [0], color='red', linewidth=1.5, label='Double Well Model'),
#     Line2D([0], [0], marker='o', color='none', markerfacecolor='deepskyblue', 
#            markersize=5, label='River'),
# ]
# ax.legend(handles=legend_elements, fontsize=10, loc='upper right')

# ax.set_xlabel('Column')
# ax.set_ylabel('Row')
# ax.set_title('Mean Groundwater Head Comparison')
# ax.set_aspect('equal')
# plt.tight_layout()
# plt.show()

# # ==================== 图d1/d2：井位对比（两模型同一图） ====================
# # 加载模型时计算累积抽水量
# cbb = bf.CellBudgetFile(os.path.join(WORKSPACES['base'], "budget.cbc"))
# wel_budget = cbb.get_data(text='WEL')
# wel_flux_by_cell = {}
# for t_step in wel_budget:
#     for j in range(len(t_step['node'])):
#         node_id = t_step['node'][j]
#         key = np.unravel_index(node_id - 1, (gwf.modelgrid.nrow, gwf.modelgrid.ncol))
#         wel_flux_by_cell[key] = wel_flux_by_cell.get(key, 0) + t_step['q'][j]

# # 把累积流量加到 wel_data 里
# for w in wel_data:
#     wr, wc = w['row'], w['col']
#     w['total_q'] = wel_flux_by_cell.get((wr, wc), 0)

# # 按累积量排序
# wel_base_sorted = sorted(wel_data, key=lambda x: abs(x.get('total_q', 0)), reverse=True)
# top5_wells = wel_base_sorted[:5]
# fig, axes = plt.subplots(2, 5, figsize=(20, 8))

# # 找两个井位

# for i, well in enumerate(top5_wells):
#     wr, wc = well['row'], well['col']
    
#     # 横剖面图（沿行方向）
#     ax_xs = axes[1, i]
#     for name, model in models.items():
#         head_mean = np.nanmean(model['head_all'], axis=0)
#         head_mean[(head_mean > 1e10) | (head_mean < -1e10)] = np.nan
#         head_row = head_mean[wr, :]
#         x_pos = np.arange(model['ncol']) * model['delr']
#         color = 'green' if name == 'base' else 'red'
#         ax_xs.plot(x_pos, head_row, color=color, linewidth=1.5, label=name)
    
#     ax_xs.axvline(x=(wc + 0.5) * models['base']['delr'], color='red', linestyle=':', linewidth=1.5)
#     ax_xs.set_title(f'Cross-section at Row {wr}', fontsize=9)
#     ax_xs.set_xlabel('Distance (m)')
#     ax_xs.set_ylabel('Head (m)')
#     if i == 0:
#         ax_xs.legend(fontsize=8)
#     ax_xs.grid(True, alpha=0.3)

# plt.tight_layout()
# plt.show()

# # ==================== 图e：河流流量对比柱状图（两模型同一图） ====================
# # 一张图上绘制1683/1701/1695三组柱子，每一组有两个柱子，分别为两个模型的河流流量，同时标注下降量
# parquet_paths = {
#     'base': os.path.join(results_dir, 'simulation_results_upper_lea_gw.parquet'),
#     'doublewell': os.path.join(results_dir, 'simulation_results_upper_lea_gw_doublewell.parquet')
# }

# fig, axes = plt.subplots(3, 1, figsize=(14, 8), sharex=True)

# results_summary = []

# for i, (wfdid, nrfa_id) in enumerate([('1683', '38018'), ('1701', '*****'), ('1695', '38031')]):
#     ax = axes[i]
#     sim_node = f'{wfdid}-river'
    
#     flow_data = {}
    
#     for name, ppath in parquet_paths.items():
#         df = pd.read_parquet(ppath)
#         df_sim = df[df['variable'] == 'outflow.volume'].copy()
#         df_sim['time'] = pd.to_datetime(df_sim['time'])
        
#         if sim_node in df_sim['node'].unique():
#             sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time')
#             sim_flow = sim_flow['value'] / 86400
#             flow_data[name] = sim_flow
            
#             color = 'green' if name == 'base' else 'red'
#             sim_flow.plot(ax=ax, linewidth=1, alpha=0.8, 
#                          label=f'{name}', color=color)
    
#     ax.set_ylabel('Flow (m³/s)')
#     ax.set_title(f'{wfdid}-river Outflow')
#     ax.legend(fontsize=10)
#     ax.grid(True, alpha=0.3)
    
#     # ===== 计算减少量 =====
#     if 'base' in flow_data and 'doublewell' in flow_data:
#         base = flow_data['base']
#         dw = flow_data['doublewell']
        
#         # 对齐时间
#         common_idx = base.index.intersection(dw.index)
#         base_common = base.loc[common_idx]
#         dw_common = dw.loc[common_idx]
        
#         # 定义干湿季
#         def get_season(ts):
#             month = ts.month
#             if month in [10, 11, 12, 1, 2, 3]:
#                 return 'wet'
#             else:
#                 return 'dry'
        
#         base_mean_all = base_common.mean()
#         dw_mean_all = dw_common.mean()
        
#         base_wet = base_common[[get_season(t) == 'wet' for t in base_common.index]]
#         base_dry = base_common[[get_season(t) == 'dry' for t in base_common.index]]
#         dw_wet = dw_common[[get_season(t) == 'wet' for t in dw_common.index]]
#         dw_dry = dw_common[[get_season(t) == 'dry' for t in dw_common.index]]
        
#         base_mean_wet = base_wet.mean()
#         base_mean_dry = base_dry.mean()
#         dw_mean_wet = dw_wet.mean()
#         dw_mean_dry = dw_dry.mean()
        
#         reduction_all = (base_mean_all - dw_mean_all) / base_mean_all * 100
#         reduction_wet = (base_mean_wet - dw_mean_wet) / base_mean_wet * 100
#         reduction_dry = (base_mean_dry - dw_mean_dry) / base_mean_dry * 100
        
#         results_summary.append({
#             'wfdid': wfdid,
#             'base_mean_all': base_mean_all,
#             'dw_mean_all': dw_mean_all,
#             'reduction_all_pct': reduction_all,
#             'base_mean_wet': base_mean_wet,
#             'dw_mean_wet': dw_mean_wet,
#             'reduction_wet_pct': reduction_wet,
#             'base_mean_dry': base_mean_dry,
#             'dw_mean_dry': dw_mean_dry,
#             'reduction_dry_pct': reduction_dry,
#         })
        
#         print(f"\n{'='*60}")
#         print(f"{wfdid}-river 流量减少分析")
#         print(f"{'='*60}")
#         print(f"  全部: base={base_mean_all:.3f} → dw={dw_mean_all:.3f} m³/s, 减少 {reduction_all:.1f}%")
#         print(f"  湿季: base={base_mean_wet:.3f} → dw={dw_mean_wet:.3f} m³/s, 减少 {reduction_wet:.1f}%")
#         print(f"  干季: base={base_mean_dry:.3f} → dw={dw_mean_dry:.3f} m³/s, 减少 {reduction_dry:.1f}%")

# axes[-1].set_xlabel('Date')
# plt.tight_layout()
# plt.show()

# # 汇总表
# if results_summary:
#     summary_df = pd.DataFrame(results_summary)
#     print(f"\n{'='*80}")
#     print("减少量汇总表")
#     print(f"{'='*80}")
#     print(summary_df.round(3).to_string(index=False))