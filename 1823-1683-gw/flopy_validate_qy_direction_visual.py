# -*- coding: utf-8 -*-
"""
Created on Wed Jun 17 16:38:12 2026

@author: leyan
"""

# ═══════════════════════════════════════════════════════════
# 验证模型：简单南北向流场
# ═══════════════════════════════════════════════════════════

import numpy as np
import flopy
import matplotlib.pyplot as plt
from pathlib import Path
import tempfile
import os

# 创建临时工作目录
temp_dir = tempfile.mkdtemp()
workspace = Path(temp_dir)
print(f"工作目录: {workspace}")

# ═══════════════════════════════════════════════════════════
# 模型参数（极度简化）
# ═══════════════════════════════════════════════════════════
nrow, ncol, nlay = 10, 10, 1
delr, delc = 100.0, 100.0  # 100m 网格
top, botm = 10.0, 0.0
hk = 10.0  # 渗透系数 m/d

# 创建模型
sim = flopy.mf6.MFSimulation(
    sim_name='verify',
    version='mf6',
    exe_name='mf6',
    sim_ws=str(workspace)
)

tdis = flopy.mf6.ModflowTdis(sim)
ims = flopy.mf6.ModflowIms(sim)
gwf = flopy.mf6.ModflowGwf(sim, modelname='verify', save_flows=True)

dis = flopy.mf6.ModflowGwfdis(
    gwf,
    nrow=nrow, ncol=ncol, nlay=nlay,
    delr=delr, delc=delc,
    top=top, botm=botm
)

npf = flopy.mf6.ModflowGwfnpf(
    gwf,
    save_specific_discharge=True,  # ✅ 保存 SPDIS
    icelltype=0,
    k=hk
)

ic = flopy.mf6.ModflowGwfic(gwf, strt=5.0)

# ═══════════════════════════════════════════════════════════
# 只设置南北定水头边界（简单南北梯度）
# ═══════════════════════════════════════════════════════════
# 北边界 (row=0): 低水头 5m
# 南边界 (row=nrow-1): 高水头 10m
chd_data = []
for col in range(ncol):
    # 北边界
    chd_data.append(((0, 0, col), 5.0))
    # 南边界
    chd_data.append(((0, nrow-1, col), 10.0))

chd = flopy.mf6.ModflowGwfchd(
    gwf,
    stress_period_data={0: chd_data}
)

# 输出控制
oc = flopy.mf6.ModflowGwfoc(
    gwf,
    budget_filerecord="budget.cbc",
    head_filerecord="head.hds",
    saverecord=[("HEAD", "ALL"), ("BUDGET", "ALL")]
)

# 写入并运行
sim.write_simulation()
success, output = sim.run_simulation()

if not success:
    print("模型运行失败！")
    print(output)
    exit()

print("模型运行成功！")

# ═══════════════════════════════════════════════════════════
# 读取结果
# ═══════════════════════════════════════════════════════════
headobj = flopy.utils.binaryfile.HeadFile(str(workspace / "head.hds"))
head = headobj.get_data()
head_2d = head[0] if head.ndim == 3 else head

cbb = flopy.utils.CellBudgetFile(str(workspace / "budget.cbc"))
spdis = cbb.get_data(text="DATA-SPDIS")[0]

print("\n=== 验证结果 ===")
print(f"Head shape: {head_2d.shape}")
print(f"Head range: {head_2d.min():.2f} - {head_2d.max():.2f}m")

# 检查中间列的南北水头
mid_col = ncol // 2
print(f"\n中间列 (col={mid_col}) 水头分布:")
for r in range(nrow):
    print(f"  row {r}: {head_2d[r, mid_col]:.4f}m")

# ═══════════════════════════════════════════════════════════
# 检查 SPDIS 数据
# ═══════════════════════════════════════════════════════════
print(f"\nSPDIS fields: {spdis.dtype.names}")
print(f"SPDIS shape: {spdis.shape}")

qx = spdis['qx'].reshape(nrow, ncol, order='C')
qy = spdis['qy'].reshape(nrow, ncol, order='C')

print(f"\n中间列 (col={mid_col}) qy 分布:")
for r in range(nrow):
    direction = "北↑" if qy[r, mid_col] < 0 else "南↓"
    print(f"  row {r}: qy={qy[r, mid_col]:+.6f} {direction}")

# ═══════════════════════════════════════════════════════════
# 物理分析
# ═══════════════════════════════════════════════════════════
print(f"\n=== 物理分析 ===")
print(f"水头分布: 北(row=0)=5m, 南(row={nrow-1})=10m")
print(f"预期流向: 从南(高水头)流向北(低水头)，即向北流")

# 计算水力梯度
dh = head_2d[nrow-1, mid_col] - head_2d[0, mid_col]
dy = (nrow - 1) * delc
gradient = dh / dy
print(f"水力梯度: {gradient:.4f} m/m (正值=南高北低)")

# 理论达西流速
q_theory = -hk * gradient
print(f"理论 qy (达西): {q_theory:.4f} m/d (负值=向北)")

# 实际 SPDIS qy
qy_center = qy[nrow//2, mid_col]
print(f"SPDIS qy 中心值: {qy_center:.6f}")
print(f"SPDIS qy 符号: {'负值(向北)' if qy_center < 0 else '正值(向南)'}")

if abs(qy_center - q_theory) < 0.01:
    print("✓ SPDIS qy 与理论达西流速一致")
else:
    print(f"✗ SPDIS qy 与理论值有差异 (可能由于离散化)")

# ═══════════════════════════════════════════════════════════
# 结论：qy 是否需要反转
# ═══════════════════════════════════════════════════════════
print(f"\n=== 结论 ===")
if qy[nrow-2, mid_col] < 0:  # 南面 qy < 0 表示向北
    print("SPDIS qy 负值 = 向北流")
    print("quiver v分量正值 = 向上(北)")
    print("→ 需要反转 qy 才能正确显示箭头方向")
    print("→ qy_display = -qy")
else:
    print("SPDIS qy 正值 = 向北流")
    print("quiver v分量正值 = 向上(北)")
    print("→ 不需要反转 qy")

# ═══════════════════════════════════════════════════════════
# 可视化对比
# ═══════════════════════════════════════════════════════════
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

Lx = ncol * delr
Ly = nrow * delc

# ── 不反转 qy ──
ax1 = axes[0]
pmv1 = flopy.plot.PlotMapView(model=gwf, layer=0, ax=ax1)
pmv1.plot_ibound()
pmv1.plot_grid(linewidth=0.5, color='gray', alpha=0.5)

levels = np.linspace(4, 11, 15)
cs1 = pmv1.contour_array(head_2d, levels=levels, colors='black', linewidths=0.8)
plt.clabel(cs1, inline=1, fontsize=8, fmt='%.1f')

X, Y = np.meshgrid(np.arange(ncol)*delr+delr/2, np.arange(nrow)*delc+delc/2)
magnitude = np.sqrt(qx**2 + qy**2)
ax1.quiver(X, Y, qx, qy, magnitude,
          alpha=0.6, scale=0.05, width=0.003,
          headwidth=4, headlength=5, pivot="mid", color='dimgray')

ax1.set_xlim(0, Lx)
ax1.set_ylim(0, Ly)
ax1.set_title('Without qy flip\n(qy as SPDIS)', fontweight='bold')
ax1.text(0.02, 0.98, 'N (5m)', transform=ax1.transAxes, fontweight='bold', va='top')
ax1.text(0.02, 0.02, 'S (10m)', transform=ax1.transAxes, fontweight='bold', va='bottom')

# ── 反转 qy ──
ax2 = axes[1]
pmv2 = flopy.plot.PlotMapView(model=gwf, layer=0, ax=ax2)
pmv2.plot_ibound()
pmv2.plot_grid(linewidth=0.5, color='gray', alpha=0.5)

cs2 = pmv2.contour_array(head_2d, levels=levels, colors='black', linewidths=0.8)
plt.clabel(cs2, inline=1, fontsize=8, fmt='%.1f')

qy_flipped = -qy
magnitude2 = np.sqrt(qx**2 + qy_flipped**2)
ax2.quiver(X, Y, qx, qy_flipped, magnitude2,
          alpha=0.6, scale=0.05, width=0.003,
          headwidth=4, headlength=5, pivot="mid", color='dimgray')

ax2.set_xlim(0, Lx)
ax2.set_ylim(0, Ly)
ax2.set_title('With qy flip\n(qy_display = -qy)', fontweight='bold')
ax2.text(0.02, 0.98, 'N (5m)', transform=ax2.transAxes, fontweight='bold', va='top')
ax2.text(0.02, 0.02, 'S (10m)', transform=ax2.transAxes, fontweight='bold', va='bottom')

plt.tight_layout()
plt.show()

# 清理临时文件
import shutil
shutil.rmtree(temp_dir)