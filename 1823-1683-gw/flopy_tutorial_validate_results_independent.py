# -*- coding: utf-8 -*-
"""
Created on Sun Jun 14 09:44:18 2026

@author: leyan
"""
# # 原版
# import numpy as np
# import flopy

# Lx = 1000.0
# Ly = 1000.0
# ztop = 10.0
# zbot = -50.0
# nlay = 1
# nrow = 10
# ncol = 10
# delr = Lx / ncol
# delc = Ly / nrow
# delv = (ztop - zbot) / nlay
# botm = np.linspace(ztop, zbot, nlay + 1)
# hk = 1.0
# vka = 1.0
# sy = 0.1
# ss = 1.0e-4
# laytyp = 1

# ibound = np.ones((nlay, nrow, ncol), dtype=np.int32)
# strt = 10.0 * np.ones((nlay, nrow, ncol), dtype=np.float32)

# nper = 3
# perlen = [1, 100, 100]
# nstp = [1, 100, 100]
# steady = [True, False, False]

# modelname = "tutorial2_mf"
# mf = flopy.modflow.Modflow(modelname, exe_name="mf2005")
# dis = flopy.modflow.ModflowDis(
#     mf,
#     nlay,
#     nrow,
#     ncol,
#     delr=delr,
#     delc=delc,
#     top=ztop,
#     botm=botm[1:],
#     nper=nper,
#     perlen=perlen,
#     nstp=nstp,
#     steady=steady,
# )
# bas = flopy.modflow.ModflowBas(mf, ibound=ibound, strt=strt)
# lpf = flopy.modflow.ModflowLpf(
#     mf, hk=hk, vka=vka, sy=sy, ss=ss, laytyp=laytyp, ipakcb=53
# )
# pcg = flopy.modflow.ModflowPcg(mf)

# stageleft = 10.0
# stageright = 10.0
# bound_sp1 = []
# for il in range(nlay):
#     condleft = hk * (stageleft - zbot) * delc
#     condright = hk * (stageright - zbot) * delc
#     for ir in range(nrow):
#         bound_sp1.append([il, ir, 0, stageleft, condleft])
#         bound_sp1.append([il, ir, ncol - 1, stageright, condright])
# print("Adding ", len(bound_sp1), "GHBs for stress period 1.")

# # Make list for stress period 2
# stageleft = 10.0
# stageright = 0.0
# condleft = hk * (stageleft - zbot) * delc
# condright = hk * (stageright - zbot) * delc
# bound_sp2 = []
# for il in range(nlay):
#     for ir in range(nrow):
#         bound_sp2.append([il, ir, 0, stageleft, condleft])
#         bound_sp2.append([il, ir, ncol - 1, stageright, condright])
# print("Adding ", len(bound_sp2), "GHBs for stress period 2.")

# # We do not need to add a dictionary entry for stress period 3.
# # Flopy will automatically take the list from stress period 2 and apply it
# # to the end of the simulation
# stress_period_data = {0: bound_sp1, 1: bound_sp2}
# # Create the flopy ghb object
# ghb = flopy.modflow.ModflowGhb(mf, stress_period_data=stress_period_data)

# # Create the well package
# # Remember to use zero-based layer, row, column indices!
# pumping_rate = -500.0
# wel_sp1 = [[0, nrow / 2 - 1, ncol / 2 - 1, 0.0]]
# wel_sp2 = [[0, nrow / 2 - 1, ncol / 2 - 1, 0.0]]
# wel_sp3 = [[0, nrow / 2 - 1, ncol / 2 - 1, pumping_rate]]
# stress_period_data = {0: wel_sp1, 1: wel_sp2, 2: wel_sp3}
# wel = flopy.modflow.ModflowWel(mf, stress_period_data=stress_period_data)

# stress_period_data = {}
# for kper in range(nper):
#     for kstp in range(nstp[kper]):
#         stress_period_data[(kper, kstp)] = [
#             "save head",
#             "save drawdown",
#             "save budget",
#             "print head",
#             "print budget",
#         ]
# oc = flopy.modflow.ModflowOc(
#     mf, stress_period_data=stress_period_data, compact=True
# )

# # Write the model input files
# mf.write_input()
# # Run the model
# success, mfoutput = mf.run_model(silent=True, pause=False)
# if not success:
#     raise Exception("MODFLOW did not terminate normally.")

# # Imports
# import matplotlib.pyplot as plt
# import flopy.utils.binaryfile as bf
# # Create the headfile and budget file objects
# headobj = bf.HeadFile(modelname + ".hds")
# times = headobj.get_times()
# cbb = bf.CellBudgetFile(modelname + ".cbc")
# # Setup contour parameters
# levels = np.linspace(0, 10, 11)
# extent = (delr / 2.0, Lx - delr / 2.0, delc / 2.0, Ly - delc / 2.0)
# print("Levels: ", levels)
# print("Extent: ", extent)

# # Well point for plotting
# wpt = (450.0, 550.0)

# # Make the plots
# fig = plt.figure(figsize=(5, 15))
# mytimes = [1.0, 101.0, 201.0]
# for iplot, time in enumerate(mytimes):
#     print("*****Processing time: ", time)
#     head = headobj.get_data(totim=time)
#     # Print statistics
#     print("Head statistics")
#     print("  min: ", head.min())
#     print("  max: ", head.max())
#     print("  std: ", head.std())

#     # Extract flow right face and flow front face
#     frf = cbb.get_data(text="FLOW RIGHT FACE", totim=time)[0]
#     fff = cbb.get_data(text="FLOW FRONT FACE", totim=time)[0]

#     # Create a map for this time
#     ax = fig.add_subplot(len(mytimes), 1, iplot + 1, aspect="equal")
#     ax.set_title("stress period " + str(iplot + 1))

#     pmv = flopy.plot.PlotMapView(model=mf, layer=0, ax=ax)
#     qm = pmv.plot_ibound()
#     lc = pmv.plot_grid()
#     qm = pmv.plot_bc("GHB", alpha=0.5)
#     if head.min() != head.max():
#         cs = pmv.contour_array(head, levels=levels)
#         plt.clabel(cs, inline=1, fontsize=10, fmt="%1.1f")
#         quiver = pmv.plot_vector(frf, fff)

#     mfc = "None"
#     if (iplot + 1) == len(mytimes):
#         mfc = "black"
#     ax.plot(
#         wpt[0],
#         wpt[1],
#         lw=0,
#         marker="o",
#         markersize=8,
#         markeredgewidth=0.5,
#         markeredgecolor="black",
#         markerfacecolor=mfc,
#         zorder=9,
#     )
#     ax.text(wpt[0] + 25, wpt[1] - 25, "well", size=12, zorder=12)

# # Plot the head versus time
# idx = (0, int(nrow / 2) - 1, int(ncol / 2) - 1)
# ts = headobj.get_ts(idx)
# fig = plt.figure(figsize=(6, 6))
# ax = fig.add_subplot(1, 1, 1)
# ttl = "Head at cell ({0},{1},{2})".format(idx[0] + 1, idx[1] + 1, idx[2] + 1)
# ax.set_title(ttl)
# ax.set_xlabel("time")
# ax.set_ylabel("head")
# ax.plot(ts[:, 0], ts[:, 1], "bo-")

# # %% 变式
# import numpy as np
# import flopy
# import matplotlib.pyplot as plt
# from pathlib import Path

# # ==================== 参数（完全照抄你的） ====================
# Lx, Ly = 1000.0, 1000.0
# ztop, zbot = 10.0, -50.0          # ← 如果你怀疑 zbot 太深，改成 0.0 再跑一次
# nlay, nrow, ncol = 1, 10, 10
# delr, delc = Lx / ncol, Ly / nrow
# hk, vka = 1.0, 1.0
# sy, ss = 0.1, 1.0e-4

# # GHB 边界
# stageleft  = 10.0
# stageright = 0.0
# condleft  = hk * (stageleft - zbot) * delc    # 你原来的 cond 公式
# condright = hk * (stageright - zbot) * delc

# # ==================== 创建工作区 ====================
# ws = Path("./1823-1683-gw/tutorial_unconfined_unsteady_independent")
# ws.mkdir(exist_ok=True)
# sim_name = "verify"

# # ==================== 构建模型 ====================
# sim = flopy.mf6.MFSimulation(
#     sim_name=sim_name,
#     sim_ws=str(ws),
#     exe_name="mf6",
#     version="mf6",
# )

# # TDIS：两个都是瞬态，不设 steady
# tdis = flopy.mf6.ModflowTdis(
#     sim,
#     time_units="DAYS",
#     nper=2,
#     perioddata=[
#         (100.0, 100, 1.0),      # SP1: 100 天，50 步，瞬态
#         (1, 1, 1.0),   # SP2: 长瞬态
#     ],
# )

# # IMS 求解器
# ims = flopy.mf6.ModflowIms(
#     sim,
#     print_option="SUMMARY",
#     complexity="simple",
#     linear_acceleration="bicgstab",
# )

# # GWF
# gwf = flopy.mf6.ModflowGwf(
#     sim,
#     modelname="verify",
#     save_flows=True,
# )

# # DIS
# botm = np.linspace(ztop, zbot, nlay + 1)[1:]
# dis = flopy.mf6.ModflowGwfdis(
#     gwf,
#     nlay=nlay, nrow=nrow, ncol=ncol,
#     delr=delr, delc=delc,
#     top=ztop, botm=botm,
# )

# # NPF：非承压
# npf = flopy.mf6.ModflowGwfnpf(
#     gwf,
#     icelltype=1,               # ← 非承压
#     k=hk, k33=vka,
#     save_specific_discharge=True,
# )

# # STO：两个 SP 都是瞬态
# sto = flopy.mf6.ModflowGwfsto(
#     gwf, sy=sy, ss=ss,
#     transient={0: True, 1: True},
# )

# # IC：初始水头全 0（制造落差）
# ic = flopy.mf6.ModflowGwfic(gwf, strt=10.0)

# # GHB
# ghb_records = []
# for il in range(nlay):
#     for ir in range(nrow):
#         # 左边界
#         ghb_records.append([(il, ir, 0), stageleft, condleft])
#         # 右边界
#         ghb_records.append([(il, ir, ncol - 1), stageright, condright])

# ghb = flopy.mf6.ModflowGwfghb(
#     gwf,
#     stress_period_data={
#         0: ghb_records,
#         1: ghb_records,
#     },
# )

# # CHD 只观测井位（无抽水）
# chd_records = []

# # OC：输出控制（每个时间步都保存水头）
# oc = flopy.mf6.ModflowGwfoc(
#     gwf,
#     budget_filerecord="verify.cbc",
#     head_filerecord="verify.hds",
#     saverecord=[
#         ("HEAD", "ALL"),
#         ("BUDGET", "LAST"),
#     ],
# )

# # ==================== 写输入并运行 ====================
# sim.write_simulation()
# success, _ = sim.run_simulation()

# if not success:
#     print("❌ 模型运行失败，检查 verify_no_class 下的 mfsim.lst")
#     exit()

# # ==================== 读结果并画图 ====================
# hds = flopy.utils.binaryfile.HeadFile(str(ws / "verify.hds"))
# times = hds.get_times()

# # 取第一个 "看起来像 100 天左右" 的时刻
# target_time = None
# for t in times:
#     if abs(t - 100.0) < 1.0:
#         target_time = t
#         break
# if target_time is None:
#     target_time = times[-1]   # 找不到就取最后时刻

# head_3d = hds.get_data(totim=target_time)
# head = head_3d[0, :, :]

# print(f"取 totim={target_time:.2f} 的水头")
# print(f"水头范围: {head.min():.4f} ~ {head.max():.4f}")

# # ==================== 画图 ====================
# fig, ax = plt.subplots(figsize=(8, 6))

# x_centers = np.linspace(delr/2, Lx - delr/2, ncol)
# y_centers = np.linspace(delc/2, Ly - delc/2, nrow)
# xv, yv = np.meshgrid(x_centers, y_centers)

# levels = np.arange(0, 11, 1)
# cs = ax.contour(xv, yv, head, levels=levels, colors="black")
# ax.clabel(cs, inline=True, fontsize=9)

# cf = ax.contourf(xv, yv, head, levels=np.linspace(0, 10, 50), cmap="Blues")
# plt.colorbar(cf, ax=ax, label="Head (m)")

# ax.set_xlabel("X (m)")
# ax.set_ylabel("Y (m)")
# ax.set_title(f"Head at t={target_time:.1f} days\n(zbot={zbot}, icelltype=1, IC=全0, WEL=无)")
# ax.set_aspect("equal")

# # 标出 9m 等值线位置
# try:
#     cs9 = ax.contour(xv, yv, head, levels=[9.0], colors="red", linewidths=2)
#     ax.clabel(cs9, inline=True, fontsize=11, fmt="9m", colors="red")
# except:
#     pass

# plt.tight_layout()
# plt.savefig(ws / "verify_head.png", dpi=150)
# plt.show()
import numpy as np
import flopy
import matplotlib.pyplot as plt
import flopy.utils.binaryfile as bf
from pathlib import Path

# ==================== 先运行原版MF2005 ====================
print("=" * 50)
print("运行原版 MODFLOW-2005")
print("=" * 50)

Lx = 1000.0
Ly = 1000.0
ztop = 10.0
zbot = -50.0
nlay = 1
nrow = 10
ncol = 10
delr = Lx / ncol
delc = Ly / nrow
delv = (ztop - zbot) / nlay
botm = np.linspace(ztop, zbot, nlay + 1)
hk = 1.0
vka = 1.0
sy = 0.1
ss = 1.0e-4
laytyp = 1

ibound = np.ones((nlay, nrow, ncol), dtype=np.int32)
strt = 10.0 * np.ones((nlay, nrow, ncol), dtype=np.float32)

nper = 3
perlen = [1, 100, 100]
nstp = [1, 100, 100]
steady = [True, False, False]

modelname = "tutorial2_mf"
mf = flopy.modflow.Modflow(modelname, exe_name="mf2005")
dis = flopy.modflow.ModflowDis(
    mf, nlay, nrow, ncol,
    delr=delr, delc=delc,
    top=ztop, botm=botm[1:],
    nper=nper, perlen=perlen,
    nstp=nstp, steady=steady,
)
bas = flopy.modflow.ModflowBas(mf, ibound=ibound, strt=strt)
lpf = flopy.modflow.ModflowLpf(
    mf, hk=hk, vka=vka, sy=sy, ss=ss, laytyp=laytyp, ipakcb=53
)
pcg = flopy.modflow.ModflowPcg(mf)

# GHB for SP1
stageleft = 10.0
stageright = 10.0
bound_sp1 = []
for il in range(nlay):
    condleft = hk * (stageleft - zbot) * delc
    condright = hk * (stageright - zbot) * delc
    for ir in range(nrow):
        bound_sp1.append([il, ir, 0, stageleft, condleft])
        bound_sp1.append([il, ir, ncol - 1, stageright, condright])

# GHB for SP2 and SP3
stageleft = 10.0
stageright = 0.0
condleft = hk * (stageleft - zbot) * delc
condright = hk * (stageright - zbot) * delc
bound_sp2 = []
for il in range(nlay):
    for ir in range(nrow):
        bound_sp2.append([il, ir, 0, stageleft, condleft])
        bound_sp2.append([il, ir, ncol - 1, stageright, condright])

stress_period_data = {0: bound_sp1, 1: bound_sp2}
ghb = flopy.modflow.ModflowGhb(mf, stress_period_data=stress_period_data)

# WEL
pumping_rate = -500.0
wel_sp1 = [[0, nrow / 2 - 1, ncol / 2 - 1, 0.0]]
wel_sp2 = [[0, nrow / 2 - 1, ncol / 2 - 1, 0.0]]
wel_sp3 = [[0, nrow / 2 - 1, ncol / 2 - 1, pumping_rate]]
stress_period_data = {0: wel_sp1, 1: wel_sp2, 2: wel_sp3}
wel = flopy.modflow.ModflowWel(mf, stress_period_data=stress_period_data)

# OC
stress_period_data = {}
for kper in range(nper):
    for kstp in range(nstp[kper]):
        stress_period_data[(kper, kstp)] = [
            "save head",
            "save drawdown",
            "save budget",
            "print head",
            "print budget",
        ]
oc = flopy.modflow.ModflowOc(
    mf, stress_period_data=stress_period_data, compact=True
)

# 运行原版模型
mf.write_input()
success, mfoutput = mf.run_model(silent=True, pause=False)
if not success:
    raise Exception("MODFLOW did not terminate normally.")

# 读取原版结果
headobj_mf2005 = bf.HeadFile(modelname + ".hds")
times_mf2005 = headobj_mf2005.get_times()
head_101_mf2005 = headobj_mf2005.get_data(totim=101.0)
head_201_mf2005 = headobj_mf2005.get_data(totim=201.0)

print(f"MF2005 - Day 101 well head: {head_101_mf2005[0, nrow//2-1, ncol//2-1]:.4f} m")
print(f"MF2005 - Day 201 well head: {head_201_mf2005[0, nrow//2-1, ncol//2-1]:.4f} m")
print(f"MF2005 - Day 101 head range: {head_101_mf2005.min():.4f} - {head_101_mf2005.max():.4f}")
print(f"MF2005 - Day 201 head range: {head_201_mf2005.min():.4f} - {head_201_mf2005.max():.4f}")

# 详细打印MF2005 Day 101的水头分布
print("\nMF2005 Day 101 - 每列中心行水头:")
for col in range(ncol):
    print(f"  列{col}: {head_101_mf2005[0, nrow//2-1, col]:.4f} m")

# ==================== 创建MF6版本（更严格的对照） ====================
print("\n" + "=" * 50)
print("创建 MODFLOW 6 版本")
print("=" * 50)

ws = Path("./mf6_ghb_comparison")
ws.mkdir(exist_ok=True)
sim_name = "tutorial2_mf6"

sim = flopy.mf6.MFSimulation(
    sim_name=sim_name,
    sim_ws=str(ws),
    exe_name="mf6",
    version="mf6",
)

# TDIS - 和MF2005完全对应
tdis = flopy.mf6.ModflowTdis(
    sim,
    time_units="DAYS",
    nper=3,
    perioddata=[
        (1.0, 1, 1.0),    # SP1: 1天, 1步, 稳态
        (100.0, 100, 1.0),  # SP2: 100天, 100步, 瞬态
        (100.0, 100, 1.0),  # SP3: 100天, 100步, 瞬态
    ],
)

ims = flopy.mf6.ModflowIms(
    sim,
    print_option="SUMMARY",
    complexity="simple",
    linear_acceleration="bicgstab",
)

gwf = flopy.mf6.ModflowGwf(
    sim,
    modelname="tutorial2_mf6",
    save_flows=True,
)

# DIS
dis = flopy.mf6.ModflowGwfdis(
    gwf,
    nlay=1, nrow=10, ncol=10,
    delr=100.0, delc=100.0,  # Lx/ncol = 1000/10 = 100
    top=10.0,
    botm=[-50.0],
)

# NPF - 关键：确保和LPF对应
npf = flopy.mf6.ModflowGwfnpf(
    gwf,
    icelltype=1,  # >0 表示非承压
    k=1.0,
    k33=1.0,
    save_specific_discharge=True,
    save_saturation=True,
)

# STO
sto = flopy.mf6.ModflowGwfsto(
    gwf,
    sy=0.1,
    ss=1.0e-4,
    steady_state={0: True, 1: False, 2: False},
    transient={0: False, 1: True, 2: True},
    iconvert=1,
)

# IC - 和MF2005完全一样
ic = flopy.mf6.ModflowGwfic(gwf, strt=10.0)

# GHB - 和MF2005使用完全相同的计算公式
# SP1: 两侧10m
ghb_sp1 = []
stageleft = 10.0
stageright = 10.0
condleft = 1.0 * (10.0 - (-50.0)) * 100.0  # hk * (stage-zbot) * delc = 1*60*100 = 6000
condright = 1.0 * (10.0 - (-50.0)) * 100.0
for ir in range(10):
    ghb_sp1.append([(0, ir, 0), stageleft, condleft])
    ghb_sp1.append([(0, ir, 9), stageright, condright])

# SP2-3: 左10m，右0m
ghb_sp2 = []
stageleft = 10.0
stageright = 0.0
condleft = 1.0 * (10.0 - (-50.0)) * 100.0   # 6000
condright = 1.0 * (0.0 - (-50.0)) * 100.0    # 1*50*100 = 5000
for ir in range(10):
    ghb_sp2.append([(0, ir, 0), stageleft, condleft])
    ghb_sp2.append([(0, ir, 9), stageright, condright])

print(f"\nGHB传导系数:")
print(f"  SP1: 左cond={condleft}, 右cond={condright}")
print(f"  SP2-3: 左cond={condleft}, 右cond={condright}")

ghb = flopy.mf6.ModflowGwfghb(
    gwf,
    stress_period_data={
        0: ghb_sp1,
        1: ghb_sp2,
        2: ghb_sp2
    },
)

# WEL - 只在SP3
wel = flopy.mf6.ModflowGwfwel(
    gwf,
    stress_period_data={
        0: [[(0, 4, 4), 0.0]],
        1: [[(0, 4, 4), 0.0]],
        2: [[(0, 4, 4), -500.0]],
    }
)

# OC
oc = flopy.mf6.ModflowGwfoc(
    gwf,
    budget_filerecord="tutorial2_mf6.cbc",
    head_filerecord="tutorial2_mf6.hds",
    saverecord=[("HEAD", "ALL"), ("BUDGET", "ALL")],
)

# 运行MF6
sim.write_simulation()
success, buff = sim.run_simulation()
if not success:
    raise Exception("MODFLOW 6 did not terminate normally.")

# 读取MF6结果
headobj_mf6 = bf.HeadFile(str(ws / "tutorial2_mf6.hds"))
times_mf6 = headobj_mf6.get_times()
head_101_mf6 = headobj_mf6.get_data(totim=101.0)
head_201_mf6 = headobj_mf6.get_data(totim=201.0)

print(f"\nMF6 - Day 101 well head: {head_101_mf6[0, 4, 4]:.4f} m")
print(f"MF6 - Day 201 well head: {head_201_mf6[0, 4, 4]:.4f} m")
print(f"MF6 - Day 101 head range: {head_101_mf6.min():.4f} - {head_101_mf6.max():.4f}")
print(f"MF6 - Day 201 head range: {head_201_mf6.min():.4f} - {head_201_mf6.max():.4f}")

print("\nMF6 Day 101 - 每列中心行水头:")
for col in range(10):
    print(f"  列{col}: {head_101_mf6[0, 4, col]:.4f} m")

# ==================== 对比 ====================
print("\n" + "=" * 50)
print("对比分析")
print("=" * 50)
print(f"{'列':<5} {'MF2005':<12} {'MF6':<12} {'差异':<12}")
print("-" * 45)
for col in range(10):
    diff = head_101_mf6[0, 4, col] - head_101_mf2005[0, 4, col]
    print(f"{col:<5} {head_101_mf2005[0, 4, col]:<12.4f} {head_101_mf6[0, 4, col]:<12.4f} {diff:<12.4f}")

# 可视化对比
fig, axes = plt.subplots(2, 3, figsize=(15, 10))
levels = np.linspace(0, 10, 11)

# MF2005结果
for i, (time, title) in enumerate([(1.0, "MF2005 Day 1"), (101.0, "MF2005 Day 101"), (201.0, "MF2005 Day 201")]):
    ax = axes[0, i]
    head = headobj_mf2005.get_data(totim=time)
    cs = ax.contour(head[0], levels=levels, colors='blue')
    ax.clabel(cs, inline=True, fontsize=8, fmt='%.1f')
    ax.contourf(head[0], levels=np.linspace(0, 10, 21), cmap='Blues', alpha=0.3)
    ax.plot(4, 4, 'ro', markersize=8)
    ax.set_title(f"{title}\nWell: {head[0,4,4]:.2f}m")
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)

# MF6结果
for i, (time, title) in enumerate([(1.0, "MF6 Day 1"), (101.0, "MF6 Day 101"), (201.0, "MF6 Day 201")]):
    ax = axes[1, i]
    head = headobj_mf6.get_data(totim=time)
    cs = ax.contour(head[0], levels=levels, colors='red')
    ax.clabel(cs, inline=True, fontsize=8, fmt='%.1f')
    ax.contourf(head[0], levels=np.linspace(0, 10, 21), cmap='Reds', alpha=0.3)
    ax.plot(4, 4, 'ro', markersize=8)
    ax.set_title(f"{title}\nWell: {head[0,4,4]:.2f}m")
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)

plt.suptitle("MODFLOW-2005 vs MODFLOW 6 Comparison", fontsize=16)
plt.tight_layout()
plt.show()

# 时间序列对比
fig, ax = plt.subplots(figsize=(10, 6))
ts_mf2005 = headobj_mf2005.get_ts((0, 4, 4))
ts_mf6 = headobj_mf6.get_ts((0, 4, 4))
ax.plot(ts_mf2005[:, 0], ts_mf2005[:, 1], 'b-', linewidth=2, label='MF2005')
ax.plot(ts_mf6[:, 0], ts_mf6[:, 1], 'r--', linewidth=2, label='MF6')
ax.set_xlabel('Time (days)')
ax.set_ylabel('Head (m)')
ax.set_title('Head at Well Location (4,4)')
ax.legend()
ax.grid(True)
plt.show()