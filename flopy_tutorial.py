# -*- coding: utf-8 -*-
"""
Created on Mon Jun  8 08:59:22 2026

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
# 时间离散（简化：只保留稳态 SP1 + 长瞬态 SP2）
# 边界变化由 gw_mf6 运行时控制
# ═══════════════════════════════════════════
nper = 2
perlen = [1.0, 200.0]      # SP1: 1天稳态,  SP2: 200天瞬态（≈前100天不抽水 + 后100天抽水）
nstp = [1, 200]            # 每天1步
tsmult = 1.0

# ═══════════════════════════════════════════
# 工作目录
# ═══════════════════════════════════════════
workspace = Path("./1823-1683-gw/tutorial_unconfined_unsteady")
workspace.mkdir(exist_ok=True, parents=True)

# ═══════════════════════════════════════════
# 创建 MF6 Simulation
# ═══════════════════════════════════════════
sim = flopy.mf6.MFSimulation(
    sim_name="tutorial2",
    version="mf6",
    exe_name="mf6",
    sim_ws=str(workspace),
)

tdis = flopy.mf6.ModflowTdis(
    sim, nper=nper,
    perioddata=[(perlen[i], nstp[i], tsmult) for i in range(nper)],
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
    steady_state={0: True},   # SP1 稳态
    transient={1: True},       # SP2 瞬态
    iconvert=1
)

# ═══════════════════════════════════════════
# GHB 边界：占位值（两边 stage=10m），运行时覆盖
# ═══════════════════════════════════════════
cond = hk * (10.0 - zbot) * delc
ghb_base = []
for il in range(nlay):
    for ir in range(nrow):
        ghb_base.append(((il, ir, 0),       10.0, cond))   # 左边
        ghb_base.append(((il, ir, ncol-1),  10.0, cond))   # 右边

ghb = flopy.mf6.ModflowGwfghb(gwf, stress_period_data={0: ghb_base})

# ═══════════════════════════════════════════
# WEL 边界：占位值（流量=0），运行时覆盖
# ═══════════════════════════════════════════
wel_base = [((0, nrow//2 - 1, ncol//2 - 1), 0.0)]
wel = flopy.mf6.ModflowGwfwel(gwf, stress_period_data={0: wel_base})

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
# ═══════════════════════════════════════════
# 使用 gw_mf6 逐步跑
# ═══════════════════════════════════════════
from lib.nodes.gw_mf6.gw_mf6 import GW_MF6  # 路径按你的实际项目调整

gw = GW_MF6(
    workspace=str(workspace),
    _mf6_lib_path=r"D:\Huawei\Independent\WatSysInt\5.0\lib\nodes\gw_mf6\win64\libmf6.dll",
    t=datetime(2000, 1, 1),
    delta_t=86400,                       # 每天1步
    end_time=datetime(2000, 12, 31)      # 足够远，不会提前停止
)

# ── 步骤 1：自动预热 + SP1 稳态 ──
# run_transient_step 首次调用时自动 _do_warmup（稳态求解），然后推进 SP1（1天稳态步）
# gw.run_transient_step()
# head_sp1 = gw.head.copy() 
head_sp1 = strt#
print(f"\n✅ SP1 稳态完成，水头范围: {head_sp1.min():.2f} ~ {head_sp1.max():.2f}")

# ── 步骤 2：前 100 天瞬态（GHB 右边降到 0，不抽水） ──
# 设置边界：左边定水头 10m，右边 0m，不抽水
stageleft = 10.0
stageright = 0.0
condleft = hk * (stageleft - zbot) * delc
condright = hk * (stageright - zbot) * delc
gw.ghb_data = []
for il in range(nlay):
    for ir in range(nrow):
        gw.ghb_data.append(((il, ir, 0),       stageleft, condleft))   # 左边
        gw.ghb_data.append(((il, ir, ncol-1),  stageright, condright))   # 右边 ← 降为0
gw.wel_data = [((0, nrow//2 - 1, ncol//2 - 1), 0.0)]          # 不抽水

head_sp2_history = []
# gw._need_warm_up = False
for step in range(100):
    gw.run_transient_step()
    head_sp2_history.append(gw.head.copy())

print(f"✅ SP2 完成（100天），末水头范围: {head_sp2_history[-1].min():.2f} ~ {head_sp2_history[-1].max():.2f}")

# ── 步骤 3：后 100 天瞬态（开始抽水 -500） ──
# 只改抽水流量，GHB 不变（_sync_boundaries 自动沿用上次的 ghb_data）
gw.wel_data = [((0, nrow//2 - 1, ncol//2 - 1), -500.0)]       # 开始抽水

head_sp3_history = []
for step in range(100):
    gw.run_transient_step()
    head_sp3_history.append(gw.head.copy())

print(f"✅ SP3 完成（100天），末水头范围: {head_sp3_history[-1].min():.2f} ~ {head_sp3_history[-1].max():.2f}")

gw._engine.finalize()

# ═══════════════════════════════════════════
# 结果对比
# ═══════════════════════════════════════════
print("\n" + "="*50)
print("结果汇总")
print("="*50)
print(f"SP1 稳态水头范围:         {head_sp1.min():.2f} ~ {head_sp1.max():.2f}")
print(f"SP2 末（不抽水100天）:     {head_sp2_history[-1].min():.2f} ~ {head_sp2_history[-1].max():.2f}")
print(f"SP3 末（抽水100天）:       {head_sp3_history[-1].min():.2f} ~ {head_sp3_history[-1].max():.2f}")
print(f"\n井位(0,{nrow//2-1},{ncol//2-1}) 水头变化:")
print(f"  SP1 末: {head_sp1[0, nrow//2-1, ncol//2-1]:.4f}")
print(f"  SP2 末: {head_sp2_history[-1][0, nrow//2-1, ncol//2-1]:.4f}")
print(f"  SP3 末: {head_sp3_history[-1][0, nrow//2-1, ncol//2-1]:.4f}")

# %%
import matplotlib.pyplot as plt
import flopy.utils.binaryfile as bf
import numpy as np
from pathlib import Path

# ═══════════════════════════════════════════
# 读取输出文件
# ═══════════════════════════════════════════
headobj = bf.HeadFile(str(workspace / "head.hds"))
times = headobj.get_times()
cbb = bf.CellBudgetFile(str(workspace / "budget.cbc"))

# ═══════════════════════════════════════════
# 等值线与范围
# ═══════════════════════════════════════════
levels = np.linspace(0, 10, 11)
extent = (delr / 2.0, Lx - delr / 2.0, delc / 2.0, Ly - delc / 2.0)
wpt_x, wpt_y = (450.0, 550.0)          # ← 拆开，不再画两个点

# ═══════════════════════════════════════════
# 选代表性时间步（首 / 中 / 尾）
# ═══════════════════════════════════════════
n = len(times)
mytimes = [times[0], 
           times[n // 2], 
           times[-1]]
labels = ["SP1 end", "SP2 middle", "SP2 end"]

# ═══════════════════════════════════════════
# 绘图
# ═══════════════════════════════════════════
fig = plt.figure(figsize=(5, 15))

for iplot, totim in enumerate(mytimes):
    print(f"*****Processing totim: {totim}")
    head = headobj.get_data(totim=totim)
    print(f"  min: {head.min():.4f}, max: {head.max():.4f}, std: {head.std():.4f}")

    # ── 提取流场 ──
    qx = qy = None
    try:
        # 优先用 SPDIS（如果 NPF 开了 save_specific_discharge=True）
        spdis = cbb.get_data(text="SPDIS", totim=totim)[0]
        # SPDIS 形状: (nlay, nrow, ncol+1) 为 x 向，(nlay, nrow+1, ncol) 为 y 向
        # 需要根据实际结构拆分，这里用梯度做 fallback
        raise KeyError  # 强制走 fallback，直到确认 SPDIS 结构
    except Exception:
        # fallback：水头梯度 → 达西流速
        h = head[0] if head.ndim == 3 else head
        dhdy, dhdx = np.gradient(h, delc, delr)
        qx = -hk * dhdx
        qy = -hk * dhdy

    # ── 子图 ──
    ax = fig.add_subplot(len(mytimes), 1, iplot + 1, aspect="equal")
    ax.set_title(labels[iplot])

    pmv = flopy.plot.PlotMapView(model=gwf, layer=0, ax=ax)
    pmv.plot_ibound()
    pmv.plot_grid()
    pmv.plot_bc("GHB", alpha=0.5)

    # ── 等值线 ──
    if head.min() != head.max():
        cs = pmv.contour_array(head, levels=levels)
        plt.clabel(cs, inline=1, fontsize=10, fmt="%1.1f")

    # ── 井标记（只画一个点） ──
    is_last = (iplot + 1) == len(mytimes)
    mfc = "black" if is_last else "None"
    ax.plot(wpt_x, wpt_y,                # ← 拆开
            lw=0, marker="o", markersize=8,
            markeredgewidth=0.5, markeredgecolor="black",
            markerfacecolor=mfc, zorder=9)
    ax.text(wpt_x + 25, wpt_y - 25,      # ← 拆开
            "well", size=12, zorder=12)

    # ── 流场箭头 ──
    if qx is not None:
        step = 1
        Y, X = np.mgrid[0:nrow:step, 0:ncol:step]
        qx_sub = qx[::step, ::step]
        qy_sub = qy[::step, ::step]
        magnitude = np.sqrt(qx_sub**2 + qy_sub**2)
        
        ax.quiver(
            delr / 2 + X * delr,
            delc / 2 + Y * delc,
            qx_sub,
            qy_sub,
            magnitude,                # 用流速大小控制颜色
            # cmap="Blues",
            alpha=0.7,
            scale=2.5,                  # ← 调小，箭头更明显
            width=0.003,
            headwidth=5,
            headlength=6,
            headaxislength=5,
            pivot="mid",
        )

plt.tight_layout()
plt.show()

# ── 井所在 cell 的时间序列 ──
idx = (0, nrow // 2 - 1, ncol // 2 - 1)
ts = headobj.get_ts(idx)               # (time, head)
h0 = ts[0, 1]                          # steady 期末水头

# ── 降深 ──
times_ts = ts[:, 0]
heads_ts = ts[:, 1]
drawdown = h0 - heads_ts

# ── 画图 ──
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 10))

# 上图：水头随时间变化
ax1.set_title(f"Head at cell ({idx[0]+1},{idx[1]+1},{idx[2]+1})")
ax1.set_xlabel("Time (days)")
ax1.set_ylabel("Head (m)")
ax1.plot(times_ts, heads_ts, "b.-", markersize=4)
ax1.axhline(y=h0, color="gray", linestyle="--", alpha=0.5,
            label=f"Initial head = {h0:.3f} m")
ax1.legend()

# 下图：降深
ax2.set_title("Drawdown at Well")
ax2.set_xlabel("Time (days)")
ax2.set_ylabel("Drawdown (m)")
ax2.plot(times_ts, drawdown, "r.-", markersize=4)
ax2.fill_between(times_ts, 0, drawdown, alpha=0.15, color="red")

plt.tight_layout()
plt.show()
