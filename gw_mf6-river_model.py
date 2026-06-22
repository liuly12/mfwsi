# -*- coding: utf-8 -*-
"""
Created on Mon Jun 15 15:56:15 2026

@author: leyan
"""
import numpy as np
from pathlib import Path
import flopy
from datetime import datetime

# ═══════════════════════════════════════════
# 含水层参数
# ═══════════════════════════════════════════
Lx, Ly = 1000.0, 1000.0
ztop, zbot = 10.0, -50.0
nlay, nrow, ncol = 1, 10, 10
delr, delc = Lx / ncol, Ly / nrow
botm = np.linspace(ztop, zbot, nlay + 1)[1:]
hk, vka = 1.0, 1.0
sy, ss = 0.1, 1.0e-4

# ═══════════════════════════════════════════
# 时间离散：1 个纯瞬态 SP
# ═══════════════════════════════════════════
total_days = 200
nstp_total = 200
tsmult = 1.0

# ═══════════════════════════════════════════
# 工作目录
# ═══════════════════════════════════════════
workspace = Path("./1823-1683-gw/gw_mf6-river_model")
workspace.mkdir(exist_ok=True, parents=True)

# ═══════════════════════════════════════════
# 创建 MF6 Simulation（1 SP，纯瞬态）
# ═══════════════════════════════════════════
sim = flopy.mf6.MFSimulation(
    sim_name="tutorial2",
    version="mf6",
    exe_name="mf6",
    sim_ws=str(workspace),
)

tdis = flopy.mf6.ModflowTdis(
    sim, nper=1,
    perioddata=[(total_days, nstp_total, tsmult)],
)

ims = flopy.mf6.ModflowIms(
    sim, print_option="summary",
    outer_dvclose=1e-6, inner_dvclose=1e-6,
)

gwf = flopy.mf6.ModflowGwf(sim, modelname="gwf1", save_flows=True)

dis = flopy.mf6.ModflowGwfdis(
    gwf, nlay=nlay, nrow=nrow, ncol=ncol,
    delr=delr, delc=delc, top=ztop, botm=botm,
)

strt = 0.0 * np.ones((nlay, nrow, ncol))
ic = flopy.mf6.ModflowGwfic(gwf, strt=strt)

npf = flopy.mf6.ModflowGwfnpf(
    gwf, icelltype=1, k=hk, k33=vka, save_specific_discharge=True
)

sto = flopy.mf6.ModflowGwfsto(
    gwf, sy=sy, ss=ss,
    transient={0: True},
    iconvert=1,
)

# ═══════════════════════════════════════════
# GHB 边界：左右两边 stage=10m（和原来一样）
# ═══════════════════════════════════════════
cond = hk * (10.0 - zbot) * delc
ghb_data = []
for il in range(nlay):
    for ir in range(nrow):
        ghb_data.append(((il, ir, 0),       10.0, cond))   # 左边
        ghb_data.append(((il, ir, ncol - 1), 10.0, cond))   # 右边

ghb = flopy.mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_data})

# ═══════════════════════════════════════════
# WEL：挪到左上角，远离中间
# ═══════════════════════════════════════════
well_row, well_col = 2, 2
wel_data = [((0, well_row, well_col), -100.0)]   # 第0行第0列，抽水 100 m³/d
wel = flopy.mf6.ModflowGwfwel(gwf, stress_period_data={0: wel_data})

# ═══════════════════════════════════════════
# RIV：纵向河流（固定中间列），上下游不同 stage/rbot
# ═══════════════════════════════════════════
riv_col = ncol // 2                # 中间列，纵向穿过
riv_cond = hk * 2.0 * delc        # 河床传导系数（宽 2m）

riv_data = []
for ir in range(1, nrow - 1):     # 避开第 0 行（有 WEL）和最后一行
    if ir < nrow // 2:
        # 下游段：河水位 8m，低于 GHB 的 10m，低于稳态漏斗外水头 → baseflow
        riv_stage = 5.0 
        riv_name = 'river1'
    else:
        # 上游段：河水位 11m，高于 GHB 的 10m → leakage
        riv_stage = 8.0
        riv_name = 'river2'
    riv_bot = riv_stage
    riv_data.append(((0, ir, riv_col), riv_stage, riv_cond, riv_bot, riv_name))

riv = flopy.mf6.ModflowGwfriv(gwf, stress_period_data={0: riv_data}, boundnames = True)

# ═══════════════════════════════════════════
# 输出控制
# ═══════════════════════════════════════════
oc = flopy.mf6.ModflowGwfoc(
    gwf,
    budget_filerecord="budget.cbc",
    head_filerecord="head.hds",
    saverecord=[("HEAD", "ALL"), ("BUDGET", "ALL")],
)

sim.write_simulation()
print(f"✅ 模型文件已生成: {workspace}")
# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate

####################################
# Node
####################################
from core.factory import NodeBuilder
nodebuilder = NodeBuilder()
## pyswmm node 
# state config

config = {'name': 'gw_mf6',
          't': 0,
          'delta_t' : 86400,
          'end_time' : datetime(2000, 12, 31),
          'workspace' : str(workspace),
          '_mf6_lib_path' : r"D:\Huawei\Independent\WatSysInt\5.0\lib\nodes\gw_mf6\win64\libmf6.dll",
          }

# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def update_river_stage(attr_records, auxiliary_attrs):
    depth = list(attr_records.values())[-1]['depth']
    riv_data = auxiliary_attrs['riv_data']  # [(cellid, stage, cond, rbot), ...]

    new_riv_data = []
    for record in riv_data:
        # tuple → list → 修改 → 转回 tuple
        record_list = list(record)
        record_list[1] = record_list[3] + depth   # stage = rbot + depth
        new_riv_data.append(tuple(record_list))

    return new_riv_data
requests.append(RequestTemplate(
                request_name = 'enquire_river_depth',
                request_type = 'input_enquire',
                self_attr = 'riv_data',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('depth',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = update_river_stage, # records -> IO_attr
                auxiliary_attrs = ['riv_data']
                ))

requests.append(RequestTemplate(
                request_name = 'send_baseflow',
                request_type = 'output_order',
                self_attr = 'baseflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_mf6_baseflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'acquire_leakage',
                request_type = 'output_order',
                self_attr = 'leakage',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('attempted_seepage', 'handle_mf6_leakage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/gw_mf6/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/gw_mf6/iomanager_template.yaml')
# build node
GW_MF6Node = nodebuilder.build_class_from_folder('lib/nodes/GW_MF6')
# RuralHydroNode = nodebuilder._generate_node_class(ruralhydro, iotemplate)
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{('baseflow'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('leakage'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              }}
gw_mf6 = GW_MF6Node(init_config)

## river node
config = {'name': 'river1',
          't': 0,
          'delta_t' : 86400,
          }
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'send_outflow',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def general_handler(input_attr, request, auxiliary_attrs):
    input_attr.mix(request.info) # 暂无capacity设置因为后续可以计算漫滩流量，现在还未启用
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'general_handler',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = general_handler,
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                    )

handlers.append(handler_template)
def handle_mf6_baseflow(input_attr, request, auxiliary_attrs):
    baseflow = input_attr.generate_blank_waterparcel()
    baseflow_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if baseflow_volume:
        baseflow.volume = baseflow_volume
    input_attr.mix(baseflow)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_mf6_baseflow',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_mf6_baseflow,
                                    auxiliary_attrs = ['_name'],
                                    )
handlers.append(handler_template)
def handle_mf6_leakage(input_attr, request, auxiliary_attrs):
    leakage = input_attr.generate_blank_waterparcel()
    leakage_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if leakage_volume:
        leakage.volume = leakage_volume
    input_attr.mix(leakage)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_mf6_leakage',
                                    handler_type = 'input_reception',
                                    self_attr = 'attempted_seepage',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_mf6_leakage,
                                    auxiliary_attrs = ['_name'],
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/rivermuskingum/iomanager_template.yaml') #!!! 会直接覆盖掉？？？
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/rivermuskingum')
# RiverNode = nodebuilder._generate_node_class(RoutingTank, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{('outflow', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('inflow', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('seepage_loss', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('storage', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              }}
river1 = RiverNode(init_config)
config = {'name': 'river2',
          't': 0,
          'delta_t' : 86400,
          # 'inflow' : {'volume': 600}
          }
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config,
               'save_config':{('outflow', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('inflow', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('seepage_loss', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              ('storage', 'volume'): ('2000-01-01 00:00:00', '2000-12-31 00:00:00', 1),
                              }}
river2 = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc2 = Arc(from_node = gw_mf6, to_node = river1)
arc3 = Arc(from_node = gw_mf6, to_node = river2)
arc4 = Arc(from_node = river2, to_node = river1)
# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([gw_mf6, river1, river2])
model.add_arcs([arc2, arc3, arc4])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2000-12-31 00:00:00')
model.set_nodes_running_order(['gw_mf6', 'river2', 'river1'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
import json
import pandas as pd

# 绘制gw_mf6情况
fig, ax = plt.subplots(1, 1)

with open(f'simulation_results_{model.name}.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

gw_mf6_leakage = pd.DataFrame(results['gw_mf6']['leakage']).T
gw_mf6_leakage.index = pd.to_datetime(gw_mf6_leakage.index)
gw_mf6_leakage.plot(ax=ax, c='r', label='Leakage')          # ← 加 label

gw_mf6_baseflow = pd.DataFrame(results['gw_mf6']['baseflow']).T
gw_mf6_baseflow.index = pd.to_datetime(gw_mf6_baseflow.index)
gw_mf6_baseflow.plot(ax=ax, c='b', label='Baseflow')          # ← 加 label

ax.legend()                                          # ← 显示图例

# 绘制river情况
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')
river_results = {'river1' : {}, 'river2' : {}}
for river_name in ['river1', 'river2']:
    fig, ax = plt.subplots(1, 1)
    for var in ['inflow.volume', 'seepage_loss.volume', 'outflow.volume']:
        river_results[river_name][var] = results.groupby('node').get_group(river_name).groupby('variable').get_group(var)['value']
        river_results[river_name][var].plot(ax=ax, label=var)
    ax.legend()
    ax.set_title(river_name)

# 检查mass_balance
# for river_name in ['river1', 'river2']:
#     (gw_mf6_baseflow[river_name] - river_results[river_name]['inflow.volume']).plot()
#     (gw_mf6_leakage[river_name] - river_results[river_name]['seepage_loss.volume']).plot()

# %% GW_MF6 结果绘制
import matplotlib.pyplot as plt
import flopy.utils.binaryfile as bf
import numpy as np

# 读取输出
headobj = bf.HeadFile(str(workspace / "head.hds"))
times = headobj.get_times()
cbb = bf.CellBudgetFile(str(workspace / "budget.cbc"))

# 关键位置
well_x = gwf.modelgrid.xcellcenters[well_row, well_col]
well_y = gwf.modelgrid.ycellcenters[well_row, well_col]
riv_col = ncol // 2

# ═══ 时间序列平面图 ═══
levels = np.linspace(0, 12, 13)
mytimes = [times[0], times[len(times)//2], times[-1]]
labels = ["Start", "Middle", "End"]

fig = plt.figure(figsize=(6, 16))

for iplot, totim in enumerate(mytimes):
    # 水头
    head = headobj.get_data(totim=totim)
    head_2d = head[0] if head.ndim == 3 else head
    
    # SPDIS 流场
    spdis = cbb.get_data(text="DATA-SPDIS", totim=totim)[0]
    qx = spdis['qx'].reshape(nrow, ncol)
    qy = spdis['qy'].reshape(nrow, ncol)  # 正值=向北
    
    # 绘图
    ax = fig.add_subplot(3, 1, iplot+1, aspect="equal")
    pmv = flopy.plot.PlotMapView(model=gwf, layer=0, ax=ax)
    pmv.plot_ibound()
    pmv.plot_grid(linewidth=0.5, color='gray', alpha=0.5)
    pmv.plot_bc("GHB", alpha=0.5, color='deepskyblue')
    pmv.plot_bc("RIV", alpha=0.6, color='deepskyblue')
    
    # 等值线
    cs = pmv.contour_array(head_2d, levels=levels, colors='black', linewidths=0.8)
    plt.clabel(cs, inline=1, fontsize=8, fmt='%.1f')
    
    # 箭头（屏蔽边界行）
    X, Y = np.meshgrid(np.arange(ncol)*delr+delr/2, np.arange(nrow)*delc+delc/2)
    mask = np.ones((nrow, ncol), dtype=bool)
    mask[0, :] = mask[-1, :] = False
    magnitude = np.sqrt(np.where(mask, qx**2+qy**2, 0))
    
    ax.quiver(X, Y, np.where(mask, qx, np.nan), np.where(mask, qy, np.nan), 
              magnitude, alpha=0.6, scale=0.1, width=0.003,
              headwidth=4, headlength=5, pivot="mid", color='dimgray')
    
    # 井
    mfc = 'white'
    ax.plot(well_x, well_y, 'o', color=mfc, markersize=10,
            markeredgecolor='black', markeredgewidth=1.5, zorder=10)
    
    ax.set_xlim(0, Lx)
    ax.set_ylim(0, Ly)
    ax.set_title(labels[iplot], fontweight='bold')
    ax.text(0.02, 0.98, 'N', transform=ax.transAxes, fontweight='bold', va='top', color='steelblue')
    ax.text(0.02, 0.02, 'S', transform=ax.transAxes, fontweight='bold', va='bottom', color='indianred')

plt.tight_layout()
plt.show()

# ═══ 剖面图 ═══
head_last = headobj.get_data(totim=times[-1])
head_last_2d = head_last[0] if head_last.ndim == 3 else head_last

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# 纵剖面：沿河流列
ax1 = axes[0]
pxs1 = flopy.plot.PlotCrossSection(model=gwf, line={"column": riv_col}, ax=ax1)
pxs1.plot_array(head_last_2d, head=head_last_2d)

riv_results = gw_mf6.state.riv_data
rows = sorted([d[0][1] for d in riv_results])
stages = [d[1] for d in riv_results]
bots = [d[3] for d in riv_results]
dist = [(r+0.5)*delc for r in rows]

ax1.plot(dist, [stages[rows.index(r)] for r in rows], 'b-', label='River Stage', linewidth=2)
ax1.plot(dist, [bots[rows.index(r)] for r in rows], 'k--', label='River Bottom', linewidth=1)
ax1.fill_between(dist, [bots[rows.index(r)] for r in rows], 
                 [stages[rows.index(r)] for r in rows], alpha=0.15, color='cyan')
ax1.set_ylim(0, 12)
ax1.legend(loc='upper right')
ax1.set_title('Cross-section along River (N-S)', fontweight='bold')
ax1.text(0.02, 0.96, 'S', transform=ax1.transAxes, fontweight='bold', va='top')
ax1.text(0.95, 0.96, 'N', transform=ax1.transAxes, fontweight='bold', va='top')

# 横剖面：经过井
ax2 = axes[1]
pxs2 = flopy.plot.PlotCrossSection(model=gwf, line={"row": well_row}, ax=ax2)
pxs2.plot_array(head_last_2d, head=head_last_2d)
ax2.axvline(x=(well_col+0.5)*delr, color='red', linestyle=':', linewidth=1.5)
ax2.text((well_col+0.5)*delr, 11.5, 'Well', ha='center', fontweight='bold', color='darkred')
ax2.set_ylim(0, 12)
ax2.set_title(f'Cross-section at Well Row {well_row} (W-E)', fontweight='bold')
ax2.text(0.02, 0.96, 'W', transform=ax2.transAxes, fontweight='bold', va='top')
ax2.text(0.95, 0.96, 'E', transform=ax2.transAxes, fontweight='bold', va='top')

plt.tight_layout()
plt.show()