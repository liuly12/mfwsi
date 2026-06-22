# -*- coding: utf-8 -*-
"""
Created on Mon Jun  8 08:59:22 2026

@author: leyan
"""
import numpy as np
from pathlib import Path
import flopy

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
# 时间离散：3 个应力期
# SP1: 稳态, SP2: 瞬态 100d, SP3: 瞬态 100d
# ═══════════════════════════════════════════
nper = 3
perlen = [1.0, 100.0, 100.0]
nstp = [1, 100, 100]

# ═══════════════════════════════════════════
# 工作目录
# ═══════════════════════════════════════════
workspace = Path("./1823-1683-gw/tutorial_unconfined_unsteady")
workspace.mkdir(exist_ok=True)

# ═══════════════════════════════════════════
# 创建 MF6 Simulation
# ═══════════════════════════════════════════
sim = flopy.mf6.MFSimulation(
    sim_name="tutorial2",
    version="mf6",
    exe_name="mf6",
    sim_ws=str(workspace),
)

# 时间离散
tsmult = 1.0  # 等步长
tdis = flopy.mf6.ModflowTdis(
    sim,
    nper=nper,
    perioddata=[(perlen[i], nstp[i], tsmult) for i in range(nper)],
)

# 求解器
ims = flopy.mf6.ModflowIms(
    sim,
    print_option="summary",
    outer_dvclose=1e-6,
    inner_dvclose=1e-6,
)

# 地下水模型
gwf = flopy.mf6.ModflowGwf(sim, modelname="gwf1")

# 离散
dis = flopy.mf6.ModflowGwfdis(
    gwf,
    nlay=nlay, nrow=nrow, ncol=ncol,
    delr=delr, delc=delc,
    top=ztop, botm=botm,
)

# 初始条件
strt = 10.0 * np.ones((nlay, nrow, ncol))
ic = flopy.mf6.ModflowGwfic(gwf, strt=strt)

# 节点属性流
npf = flopy.mf6.ModflowGwfnpf(
    gwf, icelltype=1, k=hk, k33=vka, save_specific_discharge=True
)

# 储存
sto = flopy.mf6.ModflowGwfsto(
    gwf, sy=sy, ss=ss, steady_state={0: True}, transient={1: True, 2: True}
)

# ═══════════════════════════════════════════
# GHB 边界：左 10m 定水头，右 10→0m
# ═══════════════════════════════════════════
cond = hk * (10.0 - zbot) * delc  # 导水系数
stage_left = 10.0

ghb_sp1 = []
ghb_sp2 = []
for il in range(nlay):
    for ir in range(nrow):
        # 左边
        ghb_sp1.append(((il, ir, 0),       stage_left, cond))
        # 右边：SP1 是 10m，SP2/SP3 降到 0m
        ghb_sp1.append(((il, ir, ncol-1),  10.0,       cond))
        ghb_sp2.append(((il, ir, 0),       stage_left, cond))
        ghb_sp2.append(((il, ir, ncol-1),  0.0,        cond))

ghb = flopy.mf6.ModflowGwfghb(
    gwf,
    stress_period_data={
        0: ghb_sp1,
        1: ghb_sp2,
        # SP3 自动沿用 SP2
    }
)

# ═══════════════════════════════════════════
# 抽水井：SP3 开始抽 500 m³/d
# ═══════════════════════════════════════════
wel_sp = {
    0: [((0, nrow//2 - 1, ncol//2 - 1), 0.0)],
    1: [((0, nrow//2 - 1, ncol//2 - 1), 0.0)],
    2: [((0, nrow//2 - 1, ncol//2 - 1), -500.0)],
}
wel = flopy.mf6.ModflowGwfwel(gwf, stress_period_data=wel_sp)

# ═══════════════════════════════════════════
# 输出控制：每个时间步保存水头
# ═══════════════════════════════════════════
oc = flopy.mf6.ModflowGwfoc(
    gwf,
    budget_filerecord="budget.cbc",
    head_filerecord="head.hds",
    saverecord=[("HEAD", "ALL"), ("BUDGET", "ALL")],
)

# 写入输入文件
sim.write_simulation()
print(f"输入文件已生成到: {workspace}")
# %%
from lib.nodes.gw_mf6.gw_mf6 import GW_MF6
from datetime import datetime
import numpy as np
from modflowapi.extensions import ApiSimulation  # 确认一下 import 路径
from modflowapi.extensions.apimodel import ApiModel

def _set_node_mapping_fixed(self):
    node_addr = self.mf6.get_var_address("NODES", self.name, self.dis_name)
    nodes = self.mf6.get_value(node_addr)
    if nodes == self.size:
        nodeuser = np.arange(self.size, dtype=int)    # ← nodes → self.size
        nodereduced = np.copy(nodeuser)
    else:
        nodeuser_addr = self.mf6.get_var_address(
            "NODEUSER", self.name, self.dis_name
        )
        nodeuser = self.mf6.get_value(nodeuser_addr) - 1
        nodereduced_addr = self.mf6.get_var_address(
            "NODEREDUCED", self.name, self.dis_name
        )
        nodereduced = self.mf6.get_value(nodereduced_addr) - 1
    self._nodetouser = nodeuser
    self._usertonode = nodereduced
ApiModel._set_node_mapping = _set_node_mapping_fixed

print("=== 初始化 ===")
gw = GW_MF6(
    workspace=str(workspace),
    _mf6_lib_path=r"D:\Huawei\Independent\WatSysInt\5.0\lib\nodes\gw_mf6\win64\libmf6.dll",
    t=datetime(2000, 1, 1),
    delta_t=86400,
    end_time=datetime(2001, 1, 1),
)
print("=== 步骤 1：获取初始水头 ===")
gw._ensure_flopy_loaded()
ic_pkg = gw._flopy_gwf.get_package('ic')
head_step1 = ic_pkg.strt.array.copy()
print(f"初始水头范围：{head_step1.min():.4f} ~ {head_step1.max():.4f}")

# ===== 步骤 2：ApiSimulation.load，补给=0.01 =====
print("\n=== 步骤 2：ApiSimulation.load，补给=0.01 ===")
gw._ensure_mf6_engine()
dt_days = gw.delta_t / 86400
engine = gw._engine
engine.prepare_time_step(dt_days)
engine.prepare_solve(1)

# ✅ 核心：用 load 从引擎加载，和人家 self.sim = ApiSimulation.load(self.mf6) 一致
sim_grp = ApiSimulation.load(engine)
ml = getattr(sim_grp, gw._gwf_name.lower())

gw._ensure_flopy_loaded()
nrow, ncol = gw._flopy_gwf.modelgrid.nrow, gw._flopy_gwf.modelgrid.ncol

new_wel = np.rec.array(
    [((0, 4, 4), -500.0)],
    dtype=ml.wel_0.stress_period_data.dtype
)
ml.wel_0.stress_period_data = new_wel  # 通

converged = False
for _ in range(gw.outer_maximum):
    if engine.solve(1):
        converged = True
        break
engine.finalize_solve(1)
engine.finalize_time_step()

if not converged:
    print("❌ 步骤 2 不收敛")
else:
    hds = gw._flopy_gwf.output.head()
    head_step2 = hds.get_data().copy()
    hds.file.close()
    print(f"步骤 2 水头范围：{head_step2.min():.4f} ~ {head_step2.max():.4f}")

# ===== 步骤 3：复用 sim_grp，补给=0.0001 =====
print("\n=== 步骤 3：复用 sim_grp，补给=0.0001 ===")
engine.prepare_time_step(dt_days)
engine.prepare_solve(1)

# ✅ 复用同一个 sim_grp 和 ml，不重建
new_wel = np.rec.array(
    [((0, 4, 4), -1000.0)],
    dtype=ml.wel_0.stress_period_data.dtype
)
ml.wel_0.stress_period_data = new_wel  # 通

converged = False
for _ in range(gw.outer_maximum):
    if engine.solve(1):
        converged = True
        break
engine.finalize_solve(1)
engine.finalize_time_step()

if not converged:
    print("❌ 步骤 3 不收敛")
else:
    hds = gw._flopy_gwf.output.head()
    head_step3 = hds.get_data().copy()
    hds.file.close()
    print(f"步骤 3 水头范围：{head_step3.min():.4f} ~ {head_step3.max():.4f}")

# ===== 结果分析 =====
print("\n=== 结果分析 ===")
diff_12 = np.abs(head_step2 - head_step1).max()
diff_23 = np.abs(head_step3 - head_step2).max()
drop_23 = head_step2[0, 4, 4] - head_step3[0, 4, 4]   # 井位水位降深
print(f"初始 → 步骤 2 水头最大变化（-500）：{diff_12:.6f}")
print(f"步骤 2 → 步骤 3 水头最大变化（-2000）：{diff_23:.6f}")
print(f"井位(0,4,4) 降深：步骤2={head_step2[0,4,4]:.4f} → 步骤3={head_step3[0,4,4]:.4f}，下降 {drop_23:.4f}")

if diff_12 > 1e-6 and diff_23 > 1e-6:
    print("\n✅ 结论：ApiSimulation 跨步骤复用有效！")
    print("   步骤 2 抽水-500 引起水位下降，步骤 3 抽水-2000 引起进一步下降。")
elif diff_23 > 1e-6:
    print("\n⚠️ 步骤 2 抽水对水头无明显影响，但步骤 3 有明显影响——需排查步骤 2 的 WEL 是否真正写入。")
else:
    print("\n❌ 改变抽水量对水头完全没影响。")