# -*- coding: utf-8 -*-
"""
Created on Thu Jun 25 13:40:24 2026

@author: leyan
"""
import os
import pandas as pd
from matplotlib import pyplot as plt
import json
import numpy as np
import flopy
import flopy.utils.binaryfile as bf

# %%
results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
json_results_dir = results_dir + '\simulation_results_upper_lea_gw.json'
parquet_results_dir = results_dir + '\simulation_results_upper_lea_gw.parquet'
WORKSPACE = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw'

# 加载 flopy 模型
sim = flopy.mf6.MFSimulation.load(sim_ws=WORKSPACE, verbosity_level=0)
gwf = sim.get_model('gwf1')

# ═══ 数据读取 ═══
nrow = gwf.modelgrid.nrow
ncol = gwf.modelgrid.ncol
delr_val = float(gwf.modelgrid.delr[0])
delc_val = float(gwf.modelgrid.delc[0])

headobj = bf.HeadFile(WORKSPACE + "\\head.hds")
times = headobj.get_times()
cbb = bf.CellBudgetFile(WORKSPACE + "\\budget.cbc")

# 河流：从 flopy 读取 riv_data
riv_pkg = gwf.get_package('riv')
riv_spd = riv_pkg.stress_period_data.array[0]
riv_data = []
for i in range(len(riv_spd)):
    cellid = riv_spd['cellid'][i]
    riv_data.append((
        (0, cellid[1], cellid[2]),
        riv_spd['stage'][i],
        riv_spd['cond'][i],
        riv_spd['rbot'][i],
        riv_spd['boundname'][i] if 'boundname' in riv_spd.dtype.names else ''
    ))

riv_rows = [r[0][1] for r in riv_data]
riv_cols = [r[0][2] for r in riv_data]

# idomain
idomain = gwf.dis.idomain.array[0]

# WEL 数据
wel_pkg = gwf.get_package('wel')
wel_spd = wel_pkg.stress_period_data.array[0]
wel_data_all = []
for i in range(len(wel_spd)):
    cellid = wel_spd['cellid'][i]
    q_val = wel_spd['q'][i]
    # 可能是数值或 TS 名称
    wel_data_all.append(((0, cellid[1], cellid[2]), q_val, ''))

# ═══ active 边界 ═══
active_edges = []
for r in range(idomain.shape[0]):
    for c in range(idomain.shape[1]):
        if idomain[r, c] == 1:
            neighbors = [(r-1,c), (r+1,c), (r,c-1), (r,c+1)]
            for nr, nc in neighbors:
                if nr < 0 or nr >= idomain.shape[0] or nc < 0 or nc >= idomain.shape[1]:
                    active_edges.append((c, r))
                    break
                if idomain[nr, nc] == 0:
                    active_edges.append((c, r))
                    break
edge_cols, edge_rows = zip(*active_edges) if active_edges else ([], [])

# ═══ 前五抽水井 ═══
head_last = headobj.get_data(totim=times[-1])
head_last_2d = head_last[0] if head_last.ndim == 3 else head_last
head_last_2d[head_last_2d > 1e10] = np.nan

wel_budget = cbb.get_data(text='WEL')
wel_flux_by_cell = {}
for t_step in wel_budget:
    for i in range(len(t_step['node'])):
        node_id = t_step['node'][i]
        key = np.unravel_index(node_id - 1, (nrow, ncol))
        wel_flux_by_cell[key] = wel_flux_by_cell.get(key, 0) + t_step['q'][i]

wel_fluxes = []
for w in wel_data_all:
    wr, wc = w[0][1], w[0][2]
    q = wel_flux_by_cell.get((wr, wc), 0)
    wel_fluxes.append((w, q))
wel_fluxes.sort(key=lambda x: abs(x[1]), reverse=True)
top5_wells = wel_fluxes[:5]
top5_rows = [w[0][1] for w, _ in top5_wells]
top5_cols = [w[0][2] for w, _ in top5_wells]

# ═══ 时间序列平面图 ═══
mytimes = [times[0], times[len(times)//2], times[-1]]
labels = ["Start", "Middle", "End"]

valid_heads = head_last_2d[(head_last_2d < 1e10) & (head_last_2d > -1e10) & (~np.isnan(head_last_2d))]
hmin = np.floor(np.nanmin(valid_heads) / 10) * 10
hmax = np.ceil(np.nanmax(valid_heads) / 10) * 10
levels = np.arange(hmin, hmax + 10, 10)

fig, axes = plt.subplots(1, 3, figsize=(18, 6))

for iplot, (totim, ax) in enumerate(zip(mytimes, axes)):
    head = headobj.get_data(totim=totim)
    head_2d = head[0] if head.ndim == 3 else head
    head_2d[(head_2d > 1e10) | (head_2d < -1e10)] = np.nan
    
    ax.scatter(edge_cols, edge_rows, s=0.5, c='grey', alpha=0.5, marker='s')
    cs = ax.contour(head_2d, levels=levels, colors='black', linewidths=0.8, origin='lower')
    ax.clabel(cs, inline=1, fontsize=7, fmt='%.0f')
    ax.scatter(riv_cols, riv_rows, s=2, c='deepskyblue', alpha=0.6, label='River')
    
    ax.scatter(top5_cols, top5_rows, s=30, c='red', marker='o', zorder=10,
               edgecolors='black', linewidth=0.5, label='Top 5 Wells')
    for wr, wc, q in zip(top5_rows, top5_cols, [wq[1] for wq in top5_wells]):
        ax.annotate(f'{q:.0f}', (wc, wr), xytext=(5, 5), textcoords='offset points',
                    fontsize=6, color='darkred')
    
    ax.set_xlabel('Column')
    ax.set_ylabel('Row')
    ax.set_title(labels[iplot], fontweight='bold')
    ax.set_aspect('equal')
    if iplot == 0:
        ax.legend(fontsize=7, loc='upper right')

plt.tight_layout()
plt.show()

# ── 河流剖面 ──
river_profile = [408, 409, 410, 411, 412, 395, 396, 397, 398, 399, 413, 414, 415, 416, 417, 418, 401, 402, 403, 404, 405, 420, 421,
                 422, 406, 407, 391, 392, 393, 394, 387, 388, 389, 386, 384, 385, 383, 382, 381, 379, 376, 374, 373, 372, 370, 371,
                 368, 369, 366, 362, 363, 364, 365, 360, 361, 359, 358, 355, 356, 357, 353, 354, 352, 349, 350, 351, 347, 346, 344,
                 345, 342, 343, 340, 341, 338, 339, 336, 337, 335, 333, 334, 331, 332, 329, 330, 327, 328, 325, 326, 322, 323, 321,
                 318, 319, 317, 315, 316, 313, 314, 311, 312, 310, 308, 309, 306, 307, 304, 305, 301, 302, 303, 296, 297, 298, 299,
                 291, 292, 293, 294, 295, 280, 281, 282, 283, 284, 268, 269, 270, 285, 286, 287, 271, 272, 273, 274, 275, 276, 277,
                 278, 265, 266, 267, 261, 262, 259, 260, 257, 258, 255, 256, 253, 254, 251, 252, 247, 242, 243, 244, 245, 246, 239,
                 236, 231, 232, 227, 228, 221, 213, 206, 207, 197, 188, 177, 178, 156, 131, 115, 103, 104, 105, 116, 117, 118, 119,
                 120, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 126, 127, 128,
                 152, 169, 182, 193, 210, 209, 215, 216, 217, 223, 229, 234, 237, 241]

ordered_rows = [riv_data[i][0][1] for i in river_profile]
ordered_cols = [riv_data[i][0][2] for i in river_profile]
ordered_stages = [riv_data[i][1] for i in river_profile]
ordered_bots = [riv_data[i][3] for i in river_profile]
ordered_gw = [head_last_2d[r, c] for (r, c) in zip(ordered_rows, ordered_cols)]

dists = []
cum_dist = 0
for i in range(len(ordered_rows)):
    if i == 0:
        dists.append(0)
    else:
        dr = ordered_rows[i] - ordered_rows[i-1]
        dc = ordered_cols[i] - ordered_cols[i-1]
        cum_dist += np.sqrt((dr * delc_val)**2 + (dc * delr_val)**2)
        dists.append(cum_dist)

fig, ax = plt.subplots(1, 1, figsize=(18, 6))
ax.fill_between(dists, ordered_bots, ordered_stages, alpha=0.2, color='cyan')
ax.plot(dists, ordered_bots, 'k--', linewidth=1.5, label='River Bottom')
ax.plot(dists, ordered_stages, 'b-', linewidth=1.5, label='River Stage')
ax.fill_between(dists, 0, ordered_gw, alpha=0.3, color='green', label='GW Head')
ax.plot(dists, ordered_gw, 'g-', linewidth=1.5)

prev_col = ordered_cols[0]
for i in range(1, len(ordered_cols)):
    if ordered_cols[i] != prev_col:
        ax.axvline(x=dists[i], color='grey', linestyle=':', alpha=0.5)
        prev_col = ordered_cols[i]

ax.set_ylim([0, 160])
ax.set_xlabel('Distance along river (m)')
ax.set_ylabel('Elevation (m)')
ax.set_title('River Profile with Groundwater Head')
ax.legend(loc='upper right', fontsize=10)
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()

# ── 前五抽水井横剖面 ──
fig, axes = plt.subplots(2, 5, figsize=(20, 8))

for i, (w, q) in enumerate(top5_wells):
    wr, wc = w[0][1], w[0][2]
    
    ax_plan = axes[0, i]
    head_2d_plot = head_last_2d.copy()
    head_2d_plot[np.isnan(head_2d_plot)] = 0
    ax_plan.contour(head_2d_plot, levels=levels, colors='black', linewidths=0.5, origin='lower')
    ax_plan.scatter(edge_cols, edge_rows, s=0.3, c='grey', alpha=0.3, marker='s')
    ax_plan.scatter(riv_cols, riv_rows, s=1, c='deepskyblue', alpha=0.4)
    ax_plan.axhline(y=wr, color='red', linestyle='--', linewidth=1)
    ax_plan.plot(wc, wr, 'o', color='red', markersize=6, zorder=10)
    ax_plan.set_title(f'Well ({wr},{wc})', fontsize=9)
    ax_plan.set_aspect('equal')
    ax_plan.set_xticks([])
    ax_plan.set_yticks([])
    
    ax_xs = axes[1, i]
    pxs = flopy.plot.PlotCrossSection(model=gwf, line={"row": wr}, ax=ax_xs)
    pxs.plot_array(head_last_2d)
    ax_xs.axvline(x=(wc+0.5)*delr_val, color='red', linestyle=':', linewidth=1.5)
    ax_xs.set_title(f'Q={q/len(wel_budget):.0f} m³', fontsize=9)

plt.tight_layout()
plt.show()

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

# ── GW-GW 交换量 ──
boundary_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\boundary_classification.csv')
ghb_bud = cbb.get_data(text='GHB')
grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
nrow = grid_df['row'].max() + 1
ncol = grid_df['col'].max() + 1

flux_records = []
for t_idx, t_step in enumerate(ghb_bud):
    for i in range(len(t_step['node'])):
        node_id = t_step['node'][i]
        r, c = np.unravel_index(node_id - 1, (nrow, ncol))
        q = t_step['q'][i]
        flux_records.append({'t': t_idx, 'row': r, 'col': c, 'q': q})

flux_df = pd.DataFrame(flux_records)
flux_df = flux_df.merge(boundary_df, on=['row', 'col'], how='inner')

summary = flux_df.groupby('type').agg(
    mean_flux=('q', 'mean'),
    total_flux=('q', 'sum'),
    std_flux=('q', 'std'),
    n_timesteps=('t', 'nunique')
).reset_index()

n_cells_by_type = flux_df.groupby('type')[['row', 'col']].apply(
    lambda g: g.drop_duplicates().shape[0], include_groups=False
)
summary['n_cells'] = summary['type'].map(n_cells_by_type)
summary['total_flux_per_day'] = summary['total_flux'] / summary['n_timesteps']

print("GHB 边界交换通量汇总 (m³/d):")
print("="*100)
print(f"{'边界类型':<18s} {'单元均值':>10s} {'边界日均':>12s} {'总通量':>12s} {'网格数':>6s}")
print("-"*100)
for _, row in summary.iterrows():
    if row['type'] != '1683-1823':
        print(f"{row['type']:<18s} {row['mean_flux']:>10.2f} {row['total_flux_per_day']:>12.2f} "
              f"{row['total_flux']:>12.2f} {row['n_cells']:>6d}")

print(f"\n各 type 网格数之和: {summary['n_cells'].sum()}")

fig, ax = plt.subplots(figsize=(14, 6))
for btype in sorted(summary['type'].unique()):
    if 'external' not in btype:
        subset = flux_df[flux_df['type'] == btype]
        ts = subset.groupby('t')['q'].sum()
        ax.plot(ts.index, ts.values, label=btype, alpha=0.7, linewidth=1)

ax.set_xlabel('Time step')
ax.set_ylabel('Total flux (m³/d)')
ax.set_title('GHB Exchange Flux between Subcatchments')
ax.legend(fontsize=7, loc='upper right')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()
# %%
# ============================================================
# 1. 读取数据
# ============================================================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'

# 观测流量
val_flows = pd.read_parquet(os.path.join(data_dir, "validation_flows.gzip"))

# 模拟结果
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
df_parquet = pd.read_parquet(parquet_results_dir)
df_sim = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
df_sim['time'] = pd.to_datetime(df_sim['time'])

# wfdid → nrfa_id 映射
wfdid_to_nrfa = {
    '1823': '38033', '1683': '38018',
}

# ============================================================
# 2. 筛选时间范围
# ============================================================
t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2020-12-31')

# ============================================================
# 3. 逐个站点绘图 + 计算指标
# ============================================================
metric_df = pd.DataFrame(index=wfdid_to_nrfa.values(), 
                          columns=['nse', 'rmse', 'r', 'ksg', 'mape', 'pbias'])

figs_dir = os.path.join('plots')

for wfdid, nrfa_id in wfdid_to_nrfa.items():
    sim_node = f'{wfdid}-river'
    
    # 检查模拟数据
    if sim_node not in df_sim['node'].unique():
        print(f"  [WARN] {sim_node} 不在模拟结果中，跳过 {nrfa_id}")
        continue
    
    # 获取观测数据
    obs_data = val_flows[val_flows['nrfa-id'] == nrfa_id]
    if len(obs_data) == 0:
        print(f"  [WARN] {nrfa_id} 不在观测数据中，跳过")
        continue
    
    obs_flow = obs_data.set_index('time')['obs_flow']  # m³/s
    
    # 获取模拟流量 (m³/d → m³/s)
    sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time').loc[t_start:t_end]
    sim_flow = sim_flow['value'] / 86400
    
    # 对齐时间
    common_idx = obs_flow.index.intersection(sim_flow.index)
    obs = obs_flow.loc[common_idx]
    sim = sim_flow.loc[common_idx]
    
    if len(common_idx) < 10:
        print(f"  [WARN] {nrfa_id} ({wfdid}) 公共时间点不足 ({len(common_idx)})，跳过")
        continue
    
    obs_vals = obs.values.ravel()
    sim_vals = sim.values.ravel()
    
    # 计算指标
    nse = 1 - np.sum((obs_vals - sim_vals)**2) / np.sum((obs_vals - obs_vals.mean())**2)
    rmse = np.sqrt(np.mean((obs_vals - sim_vals)**2))
    r = np.corrcoef(obs_vals, sim_vals)[0, 1]
    std_ratio = sim_vals.std() / obs_vals.std() if obs_vals.std() > 0 else 0
    mean_ratio = sim_vals.mean() / obs_vals.mean() if obs_vals.mean() != 0 else 0
    kge = 1 - np.sqrt((r - 1)**2 + (std_ratio - 1)**2 + (mean_ratio - 1)**2)
    mape = np.mean(np.abs((sim_vals - obs_vals) / np.maximum(obs_vals, 1e-6))) * 100
    pbias = np.sum(sim_vals - obs_vals) / np.sum(obs_vals) * 100 if np.sum(obs_vals) != 0 else np.nan
    
    metric_df.loc[nrfa_id] = [nse, rmse, r, kge, mape, pbias]
    
    # 绘图
    fig, ax = plt.subplots(1, 1, figsize=(18, 5))
    ax.scatter(obs.index, obs, s=3, c='blue', label='Observed', zorder=2)    # ← 点
    ax.plot(sim.index, sim, 'r-', label='Simulated', linewidth=1.5, alpha=0.8)
    ax.set_xlim([t_start, t_end])
    ymax = max(obs.max(), sim.max()) * 1.3
    ax.set_ylim([0, ymax])
    ax.set_title(f'{nrfa_id} ({wfdid}-river)  NSE={nse:.3f}  KGE={kge:.3f}  PBIAS={pbias:.1f}%', fontsize=14)
    ax.set_ylabel('Flow (m³/s)', fontsize=12)
    ax.legend(fontsize=12)
    ax.tick_params(labelsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_frame_on(False)
    plt.tight_layout()
    
    print(f"  {nrfa_id} ({wfdid}): NSE={nse:.3f}, KGE={kge:.3f}, PBIAS={pbias:.1f}%")
###################################################
# %%
import json

json_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0\simulation_results_upper_lea_gw.json'
with open(json_results_dir, 'r') as f:
    json_data = json.load(f)

# ── 1. 提取 baseflow ──
baseflow_records = []

for node, node_data in json_data.items():
    for sub_key, daily_dict in node_data.items():
        if 'external_outflows' in sub_key:
            for date_str, outflow_dict in daily_dict.items():
                for target_node, volume in outflow_dict.items():
                    if 'river' in target_node:
                        baseflow_records.append({
                            'time': pd.to_datetime(date_str),
                            'node': target_node,
                            'value': volume
                        })

if 'gw_mf6' in json_data and 'baseflow' in json_data['gw_mf6']:
    for date_str, flow_dict in json_data['gw_mf6']['baseflow'].items():
        for target_node, volume in flow_dict.items():
            baseflow_records.append({
                'time': pd.to_datetime(date_str),
                'node': target_node,
                'value': volume
            })

df_baseflow = pd.DataFrame(baseflow_records)

# ── 2. 读取 parquet 中的 outflow ──
df_parquet = pd.read_parquet(parquet_results_dir)
df_sim_outflow = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
df_sim_outflow['time'] = pd.to_datetime(df_sim_outflow['time'])

# wfdid → nrfa_id 映射
wfdid_to_nrfa = {
    '1823': '38033', '1683': '38018',
}

# ── 3. 筛选时间范围 ──
t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2020-12-31')

# ── 4. 逐个站点绘图 + 计算指标 ──
metric_df = pd.DataFrame(index=wfdid_to_nrfa.values(), 
                          columns=['nse', 'rmse', 'r', 'kge', 'mape', 'pbias'])

for wfdid, nrfa_id in wfdid_to_nrfa.items():
    sim_node = f'{wfdid}-river'
    
    if sim_node not in df_sim_outflow['node'].unique():
        print(f"  [WARN] {sim_node} 不在模拟结果中，跳过 {nrfa_id}")
        continue
    
    # 获取模拟总流量
    sim_flow = df_sim_outflow[df_sim_outflow['node'] == sim_node].set_index('time').loc[t_start:t_end]
    sim_flow = sim_flow['value'] / 86400
    
    # baseflow
    if sim_node in df_baseflow['node'].unique():
        sim_bf = df_baseflow[df_baseflow['node'] == sim_node].set_index('time').loc[t_start:t_end]
        sim_bf = sim_bf['value'] / 86400
    else:
        sim_bf = None
    
    # ── 观测数据（可选） ──
    has_obs = True
    obs_data = val_flows[val_flows['nrfa-id'] == nrfa_id]
    if len(obs_data) == 0:
        print(f"  [INFO] {nrfa_id} 不在观测数据中，仅绘制模拟结果")
        has_obs = False
        obs = None
        common_idx = sim_flow.index
        if sim_bf is not None:
            common_idx = common_idx.intersection(sim_bf.index)
        sim = sim_flow.loc[common_idx]
        if sim_bf is not None:
            sim_bf = sim_bf.loc[common_idx]
    else:
        obs_flow = obs_data.set_index('time')['obs_flow']
        common_idx = obs_flow.index.intersection(sim_flow.index)
        
        # ✅ 即使无交集也不跳过
        if len(common_idx) < 10:
            print(f"  [INFO] {nrfa_id} ({wfdid}) 与观测交集不足 ({len(common_idx)})，仅绘制模拟结果")
            has_obs = False
            obs = None
            common_idx = sim_flow.index
            if sim_bf is not None:
                common_idx = common_idx.intersection(sim_bf.index)
        else:
            obs = obs_flow.loc[common_idx]
        
        sim = sim_flow.loc[common_idx]
        if sim_bf is not None:
            sim_bf = sim_bf.loc[common_idx]
    
    # ✅ 只要有模拟数据就继续（不再检查 common_idx 最小长度）
    if len(sim) == 0:
        print(f"  [WARN] {nrfa_id} ({wfdid}) 无模拟数据，跳过")
        continue
    
    # ── 计算指标（仅当有观测且交集足够时） ──
    if has_obs and obs is not None and len(common_idx) >= 10:
        obs_vals = obs.values.ravel()
        sim_vals = sim.values.ravel()
        
        nse = 1 - np.sum((obs_vals - sim_vals)**2) / np.sum((obs_vals - obs_vals.mean())**2)
        rmse = np.sqrt(np.mean((obs_vals - sim_vals)**2))
        r = np.corrcoef(obs_vals, sim_vals)[0, 1]
        std_ratio = sim_vals.std() / obs_vals.std() if obs_vals.std() > 0 else 0
        mean_ratio = sim_vals.mean() / obs_vals.mean() if obs_vals.mean() != 0 else 0
        kge = 1 - np.sqrt((r - 1)**2 + (std_ratio - 1)**2 + (mean_ratio - 1)**2)
        mape = np.mean(np.abs((sim_vals - obs_vals) / np.maximum(obs_vals, 1e-6))) * 100
        pbias = np.sum(sim_vals - obs_vals) / np.sum(obs_vals) * 100 if np.sum(obs_vals) != 0 else np.nan
        
        metric_df.loc[nrfa_id] = [nse, rmse, r, kge, mape, pbias]
        title_str = f'{nrfa_id} ({wfdid}-river)  NSE={nse:.3f}  KGE={kge:.3f}  PBIAS={pbias:.1f}%'
        ymax = max(obs.max(), obs.max()) * 1.3
    else:
        title_str = f'{nrfa_id} ({wfdid}-river)  (无观测数据)'
        ymax = sim.max() * 1.3
    
    # ── 绘图 ──
    fig, ax = plt.subplots(1, 1, figsize=(18, 5))
    
    if has_obs and obs is not None:
        ax.scatter(obs.index, obs, s=3, c='blue', label='Observed', zorder=2)
    
    ax.plot(sim.index, sim, 'r-', label='Simulated (Total)', linewidth=1.5, alpha=0.8)
    
    if sim_bf is not None:
        ax.plot(sim_bf.index, sim_bf, 'g-', label='Simulated (Baseflow)', linewidth=1.5, alpha=0.8)
    
    ax.set_xlim([t_start, t_end])
    ax.set_ylim([0, ymax])
    ax.set_title(title_str, fontsize=14)
    ax.set_ylabel('Flow (m³/s)', fontsize=12)
    ax.legend(fontsize=12)
    ax.tick_params(labelsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_frame_on(False)
    plt.tight_layout()
    
    if has_obs and obs is not None and len(common_idx) >= 10:
        print(f"  {nrfa_id} ({wfdid}): NSE={nse:.3f}, KGE={kge:.3f}, PBIAS={pbias:.1f}%")
    else:
        print(f"  {nrfa_id} ({wfdid}): 仅模拟，无观测")
# %%
import flopy
import numpy as np
import os
import pandas as pd

sim_ws = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw'

cbc_file = os.path.join(sim_ws, 'budget.cbc')
bud = flopy.utils.CellBudgetFile(cbc_file, precision='double')

unique_records = bud.get_unique_record_names()

# ── 累积流量汇总 ──
cumulative_flows = {}

for rec_name in unique_records:
    rec_name_str = rec_name.decode() if isinstance(rec_name, bytes) else rec_name
    
    if rec_name_str in ['FLOW-JA-FACE', 'DATA-SPDIS']:
        continue
    
    data = bud.get_data(text=rec_name_str)
    
    total_q = 0
    for rec in data:
        if isinstance(rec, np.recarray):
            total_q += rec['q'].sum()
        elif isinstance(rec, np.ndarray):
            total_q += rec.sum()
    
    if abs(total_q) > 1e-6:
        cumulative_flows[rec_name_str] = total_q

print(f"\n{'=' * 70}")
print("整体水均衡汇总（整个模拟期累积 m³）")
print(f"{'=' * 70}")

total_in = 0
total_out = 0
for name, flow in sorted(cumulative_flows.items(), key=lambda x: abs(x[1]), reverse=True):
    direction = "IN" if flow > 0 else "OUT"
    if flow > 0:
        total_in += flow
    else:
        total_out += abs(flow)
    print(f"  {name:<35s}: {flow:>15,.1f}  ({direction})")

print("-" * 70)
print(f"  {'总流入':<35s}: {total_in:>15,.1f}")
print(f"  {'总流出':<35s}: {total_out:>15,.1f}")
print(f"  {'净平衡':<35s}: {total_in - total_out:>15,.1f}")
if max(total_in, total_out) > 0:
    print(f"  {'相对误差':<35s}: {abs(total_in - total_out) / max(total_in, total_out) * 100:.4f}%")

n_times = len(bud.get_data(text=unique_records[0]))
print(f"\n时间步数: {n_times}")
print(f"日均流量 (m³/d):")
for name, flow in sorted(cumulative_flows.items(), key=lambda x: abs(x[1]), reverse=True):
    print(f"  {name:<35s}: {flow/n_times:>15,.1f}")

# ── RIV 基流时间序列 ──
riv_data = bud.get_data(text='RIV')
riv_daily = np.array([r['q'].sum() for r in riv_data])

dates = pd.date_range(start='2000-01-01', periods=len(riv_daily), freq='D')
riv_series = pd.Series(riv_daily, index=dates)
monthly = riv_series.resample('ME').sum()

print("\n月均基流 (m³/d):")
for month in range(1, 13):
    avg = monthly[monthly.index.month == month].mean()
    print(f"  月{month:02d}: {avg:>12,.0f}")

wet = riv_series[riv_series.index.month.isin([10,11,12,1,2,3])].mean()
dry = riv_series[riv_series.index.month.isin([4,5,6,7,8,9])].mean()
print(f"\n湿季 (10-3月) 日均基流: {wet:,.0f} m³/d")
print(f"干季 (4-9月) 日均基流: {dry:,.0f} m³/d")
print(f"湿季/干季比值: {wet/dry:.2f}")