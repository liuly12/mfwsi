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

# ==================== 模型配置 ====================
model_names = ['upper_lea_gw', 'upper_lea_gw_doublewell']
workspace_folders = ['1823-1683-gw', '1823-1683-gw-doublewell']
results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'

WORKSPACES = {
    'base': rf'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw',
    'doublewell': rf'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw-doublewell'
}

# ==================== 加载两个模型 ====================
models = {}
for name, ws in WORKSPACES.items():
    sim = flopy.mf6.MFSimulation.load(sim_ws=ws, verbosity_level=0)
    gwf = sim.get_model('gwf1')
    headobj = bf.HeadFile(os.path.join(ws, "head.hds"))
    times = headobj.get_times()
    head_all = headobj.get_alldata()
    if head_all.ndim == 4:
        head_all = head_all[:, 0, :, :]
    head_all[(head_all > 1e10) | (head_all < -1e10)] = np.nan
    
    # RIV 数据
    riv_pkg = gwf.get_package('riv')
    riv_spd = riv_pkg.stress_period_data.array[0]
    riv_data = []
    for i in range(len(riv_spd)):
        cellid = riv_spd['cellid'][i]
        riv_data.append({
            'row': cellid[1], 'col': cellid[2],
            'stage': riv_spd['stage'][i],
            'rbot': riv_spd['rbot'][i],
            'cond': riv_spd['cond'][i],
        })
    
    # WEL 数据
    wel_pkg = gwf.get_package('wel')
    wel_spd = wel_pkg.stress_period_data.array[0]
    wel_data = []
    for i in range(len(wel_spd)):
        cellid = wel_spd['cellid'][i]
        wel_data.append({'row': cellid[1], 'col': cellid[2], 'q': wel_spd['q'][i]})
    
    models[name] = {
        'sim': sim, 'gwf': gwf, 'headobj': headobj, 'times': times,
        'head_all': head_all, 'riv_data': riv_data, 'wel_data': wel_data,
        'nrow': gwf.modelgrid.nrow, 'ncol': gwf.modelgrid.ncol,
        'delr': float(gwf.modelgrid.delr[0]), 'delc': float(gwf.modelgrid.delc[0]),
    }

# ==================== 图1：平面水头图（时间平均，两模型对比） ====================
fig, ax = plt.subplots(1, 1, figsize=(12, 10))

colors_contour = {'base': 'green', 'doublewell': 'red'}

for name, model in models.items():
    head_mean = np.nanmean(model['head_all'], axis=0)
    
    # 等值线
    valid = head_mean[~np.isnan(head_mean)]
    hmin = np.floor(np.nanmin(valid) / 10) * 10
    hmax = np.ceil(np.nanmax(valid) / 10) * 10
    levels = np.arange(hmin, hmax + 10, 10)
    
    cs = ax.contour(head_mean, levels=levels, colors=colors_contour[name], 
                    linewidths=1.0, origin='lower', alpha=0.8)
    ax.clabel(cs, inline=1, fontsize=7, fmt='%.0f')
    
    # 河流
    riv_rows = [r['row'] for r in model['riv_data']]
    riv_cols = [r['col'] for r in model['riv_data']]
    ax.scatter(riv_cols, riv_rows, s=2, c='deepskyblue', alpha=0.5)

# 图例
from matplotlib.lines import Line2D
legend_elements = [
    Line2D([0], [0], color='green', linewidth=1.5, label='Base Model'),
    Line2D([0], [0], color='red', linewidth=1.5, label='Double Well Model'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor='deepskyblue', 
           markersize=5, label='River'),
]
ax.legend(handles=legend_elements, fontsize=10, loc='upper right')

ax.set_xlabel('Column')
ax.set_ylabel('Row')
ax.set_title('Mean Groundwater Head Comparison')
ax.set_aspect('equal')
plt.tight_layout()
plt.show()

# ==================== 图2：河流时间序列 + 减少量统计 ====================
parquet_paths = {
    'base': os.path.join(results_dir, 'simulation_results_upper_lea_gw.parquet'),
    'doublewell': os.path.join(results_dir, 'simulation_results_upper_lea_gw_doublewell.parquet')
}

fig, axes = plt.subplots(3, 1, figsize=(14, 8), sharex=True)

results_summary = []

for i, (wfdid, nrfa_id) in enumerate([('1683', '38018'), ('1701', '*****'), ('1695', '38031')]):
    ax = axes[i]
    sim_node = f'{wfdid}-river'
    
    flow_data = {}
    
    for name, ppath in parquet_paths.items():
        df = pd.read_parquet(ppath)
        df_sim = df[df['variable'] == 'outflow.volume'].copy()
        df_sim['time'] = pd.to_datetime(df_sim['time'])
        
        if sim_node in df_sim['node'].unique():
            sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time')
            sim_flow = sim_flow['value'] / 86400
            flow_data[name] = sim_flow
            
            color = 'green' if name == 'base' else 'red'
            sim_flow.plot(ax=ax, linewidth=1, alpha=0.8, 
                         label=f'{name}', color=color)
    
    ax.set_ylabel('Flow (m³/s)')
    ax.set_title(f'{wfdid}-river Outflow')
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)
    
    # ===== 计算减少量 =====
    if 'base' in flow_data and 'doublewell' in flow_data:
        base = flow_data['base']
        dw = flow_data['doublewell']
        
        # 对齐时间
        common_idx = base.index.intersection(dw.index)
        base_common = base.loc[common_idx]
        dw_common = dw.loc[common_idx]
        
        # 定义干湿季
        def get_season(ts):
            month = ts.month
            if month in [10, 11, 12, 1, 2, 3]:
                return 'wet'
            else:
                return 'dry'
        
        base_mean_all = base_common.mean()
        dw_mean_all = dw_common.mean()
        
        base_wet = base_common[[get_season(t) == 'wet' for t in base_common.index]]
        base_dry = base_common[[get_season(t) == 'dry' for t in base_common.index]]
        dw_wet = dw_common[[get_season(t) == 'wet' for t in dw_common.index]]
        dw_dry = dw_common[[get_season(t) == 'dry' for t in dw_common.index]]
        
        base_mean_wet = base_wet.mean()
        base_mean_dry = base_dry.mean()
        dw_mean_wet = dw_wet.mean()
        dw_mean_dry = dw_dry.mean()
        
        reduction_all = (base_mean_all - dw_mean_all) / base_mean_all * 100
        reduction_wet = (base_mean_wet - dw_mean_wet) / base_mean_wet * 100
        reduction_dry = (base_mean_dry - dw_mean_dry) / base_mean_dry * 100
        
        results_summary.append({
            'wfdid': wfdid,
            'base_mean_all': base_mean_all,
            'dw_mean_all': dw_mean_all,
            'reduction_all_pct': reduction_all,
            'base_mean_wet': base_mean_wet,
            'dw_mean_wet': dw_mean_wet,
            'reduction_wet_pct': reduction_wet,
            'base_mean_dry': base_mean_dry,
            'dw_mean_dry': dw_mean_dry,
            'reduction_dry_pct': reduction_dry,
        })
        
        print(f"\n{'='*60}")
        print(f"{wfdid}-river 流量减少分析")
        print(f"{'='*60}")
        print(f"  全部: base={base_mean_all:.3f} → dw={dw_mean_all:.3f} m³/s, 减少 {reduction_all:.1f}%")
        print(f"  湿季: base={base_mean_wet:.3f} → dw={dw_mean_wet:.3f} m³/s, 减少 {reduction_wet:.1f}%")
        print(f"  干季: base={base_mean_dry:.3f} → dw={dw_mean_dry:.3f} m³/s, 减少 {reduction_dry:.1f}%")

axes[-1].set_xlabel('Date')
plt.tight_layout()
plt.show()

# 汇总表
if results_summary:
    summary_df = pd.DataFrame(results_summary)
    print(f"\n{'='*80}")
    print("减少量汇总表")
    print(f"{'='*80}")
    print(summary_df.round(3).to_string(index=False))

# ==================== 图3：河流纵剖面（两模型分开） ====================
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

fig, axes = plt.subplots(1, 2, figsize=(20, 6))

for idx, (name, model) in enumerate(models.items()):
    ax = axes[idx]
    
    riv_data = model['riv_data']
    head_mean = np.nanmean(model['head_all'], axis=0)
    
    ordered_rows = [riv_data[i]['row'] for i in river_profile]
    ordered_cols = [riv_data[i]['col'] for i in river_profile]
    ordered_stages = [riv_data[i]['stage'] for i in river_profile]
    ordered_bots = [riv_data[i]['rbot'] for i in river_profile]
    ordered_gw = [head_mean[r, c] for (r, c) in zip(ordered_rows, ordered_cols)]
    
    dists = []
    cum_dist = 0
    for i in range(len(ordered_rows)):
        if i == 0:
            dists.append(0)
        else:
            dr = ordered_rows[i] - ordered_rows[i-1]
            dc = ordered_cols[i] - ordered_cols[i-1]
            cum_dist += np.sqrt((dr * model['delc'])**2 + (dc * model['delr'])**2)
            dists.append(cum_dist)
    
    ax.fill_between(dists, ordered_bots, ordered_stages, alpha=0.2, color='cyan')
    ax.plot(dists, ordered_bots, 'k--', linewidth=1.5, label='River Bottom')
    ax.plot(dists, ordered_stages, 'b-', linewidth=1.5, label='River Stage')
    ax.fill_between(dists, 0, ordered_gw, alpha=0.3, color='green', label='GW Head')
    ax.plot(dists, ordered_gw, 'g-', linewidth=1.5)
    
    ax.set_ylim([0, 160])
    ax.set_xlabel('Distance along river (m)')
    ax.set_ylabel('Elevation (m)')
    ax.set_title(f'River Profile - {name}')
    ax.legend(loc='upper right', fontsize=9)
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# ==================== 图4：井位对比（两模型同一图） ====================
# 加载模型时计算累积抽水量
cbb = bf.CellBudgetFile(os.path.join(WORKSPACES['base'], "budget.cbc"))
wel_budget = cbb.get_data(text='WEL')
wel_flux_by_cell = {}
for t_step in wel_budget:
    for j in range(len(t_step['node'])):
        node_id = t_step['node'][j]
        key = np.unravel_index(node_id - 1, (gwf.modelgrid.nrow, gwf.modelgrid.ncol))
        wel_flux_by_cell[key] = wel_flux_by_cell.get(key, 0) + t_step['q'][j]

# 把累积流量加到 wel_data 里
for w in wel_data:
    wr, wc = w['row'], w['col']
    w['total_q'] = wel_flux_by_cell.get((wr, wc), 0)

# 按累积量排序
wel_base_sorted = sorted(wel_data, key=lambda x: abs(x.get('total_q', 0)), reverse=True)
top5_wells = wel_base_sorted[:5]
fig, axes = plt.subplots(2, 5, figsize=(20, 8))

for i, well in enumerate(top5_wells):
    wr, wc = well['row'], well['col']
    
    # 平面图
    ax_plan = axes[0, i]
    for name, model in models.items():
        head_mean = np.nanmean(model['head_all'], axis=0)
        head_mean[(head_mean > 1e10) | (head_mean < -1e10)] = np.nan
        valid = head_mean[~np.isnan(head_mean)]
        
        hmin = np.floor(np.nanmin(valid) / 10) * 10
        hmax = np.ceil(np.nanmax(valid) / 10) * 10
        if hmax - hmin > 200:
            levels = np.linspace(hmin, hmax, 20)
        else:
            levels = np.arange(hmin, hmax + 10, 10)
        
        color = 'green' if name == 'base' else 'red'
        ax_plan.contour(head_mean, levels=levels, colors=color, linewidths=0.8, alpha=0.7)
    
    # 河流
    riv_rows = [r['row'] for r in models['base']['riv_data']]
    riv_cols = [r['col'] for r in models['base']['riv_data']]
    ax_plan.scatter(riv_cols, riv_rows, s=1, c='deepskyblue', alpha=0.4)
    ax_plan.axhline(y=wr, color='red', linestyle='--', linewidth=1)
    ax_plan.plot(wc, wr, 'o', color='red', markersize=8, zorder=10)
    ax_plan.set_title(f'Well ({wr},{wc})', fontsize=9)
    ax_plan.set_aspect('equal')
    ax_plan.set_xticks([])
    ax_plan.set_yticks([])
    
    # 横剖面图（沿行方向）
    ax_xs = axes[1, i]
    for name, model in models.items():
        head_mean = np.nanmean(model['head_all'], axis=0)
        head_mean[(head_mean > 1e10) | (head_mean < -1e10)] = np.nan
        head_row = head_mean[wr, :]
        x_pos = np.arange(model['ncol']) * model['delr']
        color = 'green' if name == 'base' else 'red'
        ax_xs.plot(x_pos, head_row, color=color, linewidth=1.5, label=name)
    
    ax_xs.axvline(x=(wc + 0.5) * models['base']['delr'], color='red', linestyle=':', linewidth=1.5)
    ax_xs.set_title(f'Cross-section at Row {wr}', fontsize=9)
    ax_xs.set_xlabel('Distance (m)')
    ax_xs.set_ylabel('Head (m)')
    if i == 0:
        ax_xs.legend(fontsize=8)
    ax_xs.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()
# %%
# ==================== 水均衡对比 ====================
if True:
    
    import flopy
    import numpy as np
    import os
    import pandas as pd
    
    def read_budget_summary(sim_ws):
        """读取模型 budget 文件并返回汇总表"""
        cbc_file = os.path.join(sim_ws, 'budget.cbc')
        
        if not os.path.exists(cbc_file) or os.path.getsize(cbc_file) == 0:
            print(f"  [WARN] {cbc_file} 不存在或为空")
            return None, None
        
        bud = flopy.utils.CellBudgetFile(cbc_file, precision='double')
        unique_records = bud.get_unique_record_names()
        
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
        
        total_in = sum(v for v in cumulative_flows.values() if v > 0)
        total_out = sum(abs(v) for v in cumulative_flows.values() if v < 0)
        net = total_in - total_out
        rel_err = abs(net) / max(total_in, total_out) * 100 if max(total_in, total_out) > 0 else 0
        
        return cumulative_flows, {
            'total_in': total_in,
            'total_out': total_out,
            'net': net,
            'rel_err': rel_err,
            'n_times': len(bud.get_data(text=unique_records[0])),
        }
    
    # 读取两个模型
    workspaces = {
        'base': r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw',
        'doublewell': r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw-doublewell'
    }
    
    budgets = {}
    for name, ws in workspaces.items():
        print(f"\n读取 {name} 模型 budget...")
        flows, summary = read_budget_summary(ws)
        if flows is not None:
            budgets[name] = {'flows': flows, 'summary': summary}
    
    # ==================== 打印对比 ====================
    if len(budgets) == 2:
        base_flows = budgets['base']['flows']
        dw_flows = budgets['doublewell']['flows']
        
        # 合并所有记录名
        all_names = sorted(set(base_flows.keys()) | set(dw_flows.keys()))
        
        print(f"\n{'='*90}")
        print("水均衡对比：Base vs DoubleWell")
        print(f"{'='*90}")
        print(f"{'记录':<35s} {'Base':>15s} {'DoubleWell':>15s} {'差异':>15s}")
        print("-"*90)
        
        comparison_rows = []
        for rec in all_names:
            base_val = base_flows.get(rec, 0)
            dw_val = dw_flows.get(rec, 0)
            diff = dw_val - base_val
            comparison_rows.append({
                'record': rec,
                'base': base_val,
                'doublewell': dw_val,
                'diff': diff,
            })
            print(f"  {rec:<35s}: {base_val:>15,.1f} {dw_val:>15,.1f} {diff:>15,.1f}")
        
        print("-"*90)
        
        base_sum = budgets['base']['summary']
        dw_sum = budgets['doublewell']['summary']
        
        print(f"\n{'='*60}")
        print("总体平衡汇总")
        print(f"{'='*60}")
        print(f"  Base:       IN={base_sum['total_in']:,.1f}  OUT={base_sum['total_out']:,.1f}  "
              f"NET={base_sum['net']:,.1f}  (相对误差 {base_sum['rel_err']:.4f}%)")
        print(f"  DoubleWell: IN={dw_sum['total_in']:,.1f}  OUT={dw_sum['total_out']:,.1f}  "
              f"NET={dw_sum['net']:,.1f}  (相对误差 {dw_sum['rel_err']:.4f}%)")
        
        # 日均流量对比
        print(f"\n{'='*60}")
        print("日均流量对比 (m³/d)")
        print(f"{'='*60}")
        base_n_times = base_sum['n_times']
        dw_n_times = dw_sum['n_times']
        
        for rec in all_names:
            base_daily = base_flows.get(rec, 0) / base_n_times
            dw_daily = dw_flows.get(rec, 0) / dw_n_times
            diff_pct = (dw_daily - base_daily) / abs(base_daily) * 100 if abs(base_daily) > 1e-6 else 0
            print(f"  {rec:<35s}: {base_daily:>15,.1f} → {dw_daily:>15,.1f}  ({diff_pct:+.1f}%)")
# %%
# ==================== GHB 边界通量对比 ====================
if True:
    import flopy
    import numpy as np
    import os
    import pandas as pd
    
    boundary_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\boundary_classification.csv')
    grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
    nrow = grid_df['row'].max() + 1
    ncol = grid_df['col'].max() + 1
    
    def read_ghb_boundary_flux(sim_ws):
        """读取 GHB 边界通量并按类型汇总"""
        cbc_file = os.path.join(sim_ws, 'budget.cbc')
        
        if not os.path.exists(cbc_file) or os.path.getsize(cbc_file) == 0:
            print(f"  [WARN] {cbc_file} 不存在或为空")
            return None
        
        cbb = flopy.utils.CellBudgetFile(cbc_file, precision='double')
        ghb_bud = cbb.get_data(text='GHB')
        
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
        
        return summary
    
    # 读取两个模型
    workspaces = {
        'base': r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw',
        'doublewell': r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw-doublewell'
    }
    
    ghb_summaries = {}
    for name, ws in workspaces.items():
        print(f"\n读取 {name} 模型 GHB 边界通量...")
        summary = read_ghb_boundary_flux(ws)
        if summary is not None:
            ghb_summaries[name] = summary
    
    # ==================== 打印对比 ====================
    if len(ghb_summaries) == 2:
        base_sum = ghb_summaries['base']
        dw_sum = ghb_summaries['doublewell']
        
        # 合并
        all_types = sorted(set(base_sum['type'].unique()) | set(dw_sum['type'].unique()))
        
        print(f"\n{'='*100}")
        print("GHB 边界交换通量对比：Base vs DoubleWell")
        print(f"{'='*100}")
        print(f"{'边界类型':<18s} {'Base日均':>12s} {'DW日均':>12s} {'差异':>12s} {'变化%':>8s} {'Base网格':>8s} {'DW网格':>8s}")
        print("-"*100)
        
        comparison_rows = []
        for btype in all_types:
            base_row = base_sum[base_sum['type'] == btype]
            dw_row = dw_sum[dw_sum['type'] == btype]
            
            base_daily = base_row['total_flux_per_day'].values[0] if len(base_row) > 0 else 0
            dw_daily = dw_row['total_flux_per_day'].values[0] if len(dw_row) > 0 else 0
            diff = dw_daily - base_daily
            pct = diff / abs(base_daily) * 100 if abs(base_daily) > 1e-6 else 0
            
            base_cells = base_row['n_cells'].values[0] if len(base_row) > 0 else 0
            dw_cells = dw_row['n_cells'].values[0] if len(dw_row) > 0 else 0
            
            comparison_rows.append({
                'type': btype,
                'base_daily': base_daily,
                'dw_daily': dw_daily,
                'diff': diff,
                'pct': pct,
                'base_cells': base_cells,
                'dw_cells': dw_cells,
            })
            
            print(f"  {btype:<18s}: {base_daily:>12.2f} {dw_daily:>12.2f} {diff:>+12.2f} {pct:>+7.1f}% {base_cells:>8d} {dw_cells:>8d}")
        
        print("-"*100)
        
        # 总计（排除 '1683-1823' 内部边界）
        base_total_daily = base_sum[base_sum['type'] != '1683-1823']['total_flux_per_day'].sum()
        dw_total_daily = dw_sum[dw_sum['type'] != '1683-1823']['total_flux_per_day'].sum()
        diff_total = dw_total_daily - base_total_daily
        pct_total = diff_total / abs(base_total_daily) * 100 if abs(base_total_daily) > 1e-6 else 0
        
        print(f"  {'总计(外部)':<18s}: {base_total_daily:>12.2f} {dw_total_daily:>12.2f} {diff_total:>+12.2f} {pct_total:>+7.1f}%")
        
        # 打印1683-1823内部交换
        internal_base = base_sum[base_sum['type'] == '1683-1823']
        internal_dw = dw_sum[dw_sum['type'] == '1683-1823']
        if len(internal_base) > 0 or len(internal_dw) > 0:
            b_val = internal_base['total_flux_per_day'].values[0] if len(internal_base) > 0 else 0
            d_val = internal_dw['total_flux_per_day'].values[0] if len(internal_dw) > 0 else 0
            print(f"\n  1683-1823 内部交换: Base={b_val:,.2f} m³/d, DW={d_val:,.2f} m³/d, "
                  f"差异={d_val-b_val:+,.2f}")
