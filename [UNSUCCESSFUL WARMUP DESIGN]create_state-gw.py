# -*- coding: utf-8 -*-
"""
Created on Mon May 18 14:49:12 2026

@author: leyan
"""

from core.templates import StateTemplate
from core.factory import StateBuilder

statetemplate = StateTemplate(class_name='GW_MF6', base_class='State')

# ── 初始与边界 ──
statetemplate.add_attr(
    attr_name='recharge', attr_type='inputs',
    attr_value=0.001, attr_unit='m/d', attr_doc='面状补给速率'
)
statetemplate.add_attr(
    attr_name='chd_data', attr_type='inputs',
    attr_value=None, attr_unit='-', attr_doc='定水头边界数据'
)
statetemplate.add_attr(
    attr_name='riv_data', attr_type='inputs',
    attr_value=None, attr_unit='-', attr_doc='河流边界数据'
)
statetemplate.add_attr(
    attr_name='wel_data', attr_type='inputs',
    attr_value=None, attr_unit='-', attr_doc='抽水井数据'
)
statetemplate.add_attr(
    attr_name='drn_data', attr_type='inputs',
    attr_value=None, attr_unit='-', attr_doc='排水沟数据'
)
statetemplate.add_attr(
    attr_name='ghb_data', attr_type='inputs',
    attr_value=None, attr_unit='-', attr_doc='通用水头边界数据'
)

# ── 求解器 ──
statetemplate.add_attr(
    attr_name='end_time', attr_type='parameters',
    attr_value=None, attr_unit='-', attr_doc='结束时间'
)
statetemplate.add_attr(
    attr_name='outer_maximum', attr_type='parameters',
    attr_value=500, attr_unit='-', attr_doc='IMS 外层迭代上限，从模型文件自动读取，_ensure_flopy_loaded() 后可用'
)
# ── 瞬态 ──
statetemplate.add_attr(
    attr_name='_need_warm_up', attr_type='parameters',
    attr_value=True, attr_unit='-', attr_doc='是否需要预热'
)
statetemplate.add_attr(
    attr_name='_last_head', attr_type='states',
    attr_value=None, attr_unit='m', attr_doc='上一时刻的水头场，用于耦合比较'
)
statetemplate.add_attr(
    attr_name='_step_count', attr_type='states',
    attr_value=0, attr_unit='-', attr_doc='已执行的瞬态步数'
)
# ── modflowapi（运行时唯一依赖）──
statetemplate.add_attr(
    attr_name='_mf6_lib_path', attr_type='parameters',
    attr_value=None, attr_unit='-',
    attr_doc='libmf6 动态库路径（必须）'
)
statetemplate.add_attr(
    attr_name='workspace', attr_type='parameters',
    attr_value=None, attr_unit='-',
    attr_doc='MODFLOW 6 输入文件目录（必须）'
)
# ═══════════════════════════════════════════
# 内部状态（框架私有，用户不应直接修改）
# ═══════════════════════════════════════════
statetemplate.add_attr(
    attr_name='_warmed_up', attr_type='states',
    attr_value=False, attr_unit='-', attr_doc='预热是否已完成'
)
statetemplate.add_attr(
    attr_name='_transient_ready', attr_type='states',
    attr_value=False, attr_unit='-', attr_doc='瞬态引擎是否已初始化'
)
statetemplate.add_attr(
    attr_name='_engine', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='modflowapi 运行时引擎（求解器）'
)
statetemplate.add_attr(
    attr_name='_gwf_name', attr_type='parameters',
    attr_value=None, attr_unit='-', attr_doc='持久瞬态 MODFLOW API 实例的名称【大写版】'
)
statetemplate.add_attr(
    attr_name='_flopy_sim', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='flopy 的 MFSimulation（模型定义）'
)
statetemplate.add_attr(
    attr_name='_flopy_gwf', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='flopy 的 ModflowGwf（地下水模型）'
)
statetemplate.add_attr(
    attr_name='_sim_grp', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='modflowapi 的 ApiSimulation 对象（用于跨时间步修改边界条件）'
)
statetemplate.add_attr(
    attr_name='_ml', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='ApiSimulation 中的模型实例（用于访问各边界包并修改 stress_period_data）'
)

# ── 状态变量 ──
statetemplate.add_attr(
    attr_name='head', attr_type='states',
    attr_value=None, attr_unit='m', attr_doc='当前水头场'
)
statetemplate.add_attr(
    attr_name='baseflow', attr_type='states',
    attr_value=None, attr_unit='m³', attr_doc='当前步基流总量 (向每个河流边界的排泄)'
)
statetemplate.add_attr(
    attr_name='leakage', attr_type='states',
    attr_value=None, attr_unit='m³', attr_doc='当前步渗漏总量 (每个河流边界向其的排泄)'
)

def _extract_gwf_name(self):
    """从nam文件中提取name"""
    nam_path = os.path.join(self.workspace, "mfsim.nam")
    with open(nam_path, 'r') as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            if stripped.lower().startswith("gwf6"):
                name = stripped.split()[-1]     # → 'gwf1'
                self._gwf_name = name.upper()
                break
        else:
            raise RuntimeError(f"[GW_MF6] {self._name}初始化失败：mfsim.nam 中未找到 GWF6 模型")
    # 不替换不能修改well边界条件（已验证）
    def _set_node_mapping_fixed(self):
        node_addr = self.mf6.get_var_address("NODES", self.name, self.dis_name)
        nodes = self.mf6.get_value(node_addr)
        if nodes == self.size:
            nodeuser = np.arange(self.size, dtype=int)    # ← bug 修复
            nodereduced = np.copy(nodeuser)
        else:
            nodeuser_addr = self.mf6.get_var_address("NODEUSER", self.name, self.dis_name)
            nodeuser = self.mf6.get_value(nodeuser_addr) - 1
            nodereduced_addr = self.mf6.get_var_address("NODEREDUCED", self.name, self.dis_name)
            nodereduced = self.mf6.get_value(nodereduced_addr) - 1
        self._nodetouser = nodeuser
        self._usertonode = nodereduced
    modflowapi.extensions.apimodel.ApiModel._set_node_mapping = _set_node_mapping_fixed
# ═══════════════════════════════════════════════════════════
#  模块级：辅助函数
# ═══════════════════════════════════════════════════════════

def _to_2d(self, data):
    """1D → 2D，从 modelgrid 取尺寸。标量自动广播。"""
    self._ensure_flopy_loaded()
    mg = self._flopy_gwf.modelgrid
    arr = np.asarray(data, dtype=float)

    if arr.ndim == 2:
        return arr

    if arr.ndim == 0:
        return np.full((mg.nrow, mg.ncol), arr)

    if arr.ndim == 1:
        return arr.reshape(mg.nrow, mg.ncol)

    raise ValueError(
        f"_to_2d 只接受标量、1D、2D，收到 ndim={arr.ndim}"
    )

# ═══════════════════════════════════════════════════════════
#  引擎初始化
# ═══════════════════════════════════════════════════════════
def _ensure_flopy_loaded(self):
    """统一入口：加载 flopy 对象。
    
    steady 和 transient 都会调用，只加载一次。
    """
    if self._flopy_gwf is not None:
        return
    self._flopy_sim = flopy.mf6.MFSimulation.load(
        sim_ws=self.workspace, verbosity_level=0
    )
    self._flopy_gwf = self._flopy_sim.get_model(self._gwf_name)
    
    # 从 IMS 文件读取 outer_maximum
    if self._flopy_sim.ims.outer_maximum.data:
        self.outer_maximum = self._flopy_sim.ims.outer_maximum.data
    
    # ── 新增：验证瞬态模型应力期约束 ──
    self._validate_transient_stress_periods()

def _ensure_mf6_engine(self):
    """初始化持久引擎（仅 transient 需要）。"""
    if self._engine is not None:
        return
    self._ensure_flopy_loaded()
    self._patch_nstp_in_workspace()
    self._engine = modflowapi.ModflowApi(
        self._mf6_lib_path, working_directory=self.workspace
    )
    self._engine.initialize()
    self._transient_ready = True

def _validate_transient_stress_periods(self):
    """
    验证瞬态模型的应力期设置是否符合 gw_mf6 框架约束（仅对瞬态作用，稳态由于不参与时间步进不做要求）：

    1. 瞬态应力期只能有 1 个（总 SP 数 = 2：SP1 稳态 + SP2 瞬态）
    2. 边界包（WEL/GHB/RIV/DRN/CHD/RCH）不应在 SP2 定义独立数据
       —— 若定义了，MODFLOW 会分配独立数组，修改 _0 将不生效
    """
    nper = self._flopy_sim.tdis.nper.data

    if nper != 2:
        raise RuntimeError(
            f"[gw_mf6] {self._name} 初始化失败：瞬态模型必须恰好包含 2 个应力期 "
            f"(SP1=稳态占位, SP2=瞬态运行)，当前为 {nper} 个。\n"
            f"请检查 TDIS 包的 perioddata 设置。"
        )

    # 检查各边界包是否在 SP2 有独立定义
    boundary_packages = ['wel', 'ghb', 'riv', 'drn', 'chd', 'rch']
    for pkg_name in boundary_packages:
        pkg = getattr(self._flopy_gwf, pkg_name, None)
        if pkg is None:
            continue
        spd = pkg.stress_period_data.data
        if spd is None:
            continue
        # spd 是 dict: {0: data0, 1: data1, ...}
        # 或者 None 表示未定义
        if isinstance(spd, dict) and 1 in spd and spd is not None:
            raise RuntimeError(
                f"[gw_mf6] {self._name} 初始化失败：边界包 '{pkg_name.upper()}' "
                f"在 SP2 定义了独立数据，这将导致运行时对 _0 的修改不生效。\n"
                f"请将 {pkg_name.upper()} 的 stress_period_data 改为 "
                f"{{0: ...}}（仅 SP1 占位值），边界变化通过 Python 侧 "
                f"self.{pkg_name}_data 控制。"
            )

def _patch_nstp_in_workspace(self, target_nstp = 9999):
    """
    扫描 workspace 下的 MODFLOW 6 TDIS 文件，
    确保每个应力期的 nstp >= target_nstp。
    """

    ws = Path(self.workspace)
    tdis_file = None

    nam_file = ws / "mfsim.nam"
    if nam_file.exists():
        with open(nam_file) as f:
            for line in f:
                if "TDIS6" in line.upper():
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        tdis_file = ws / parts[-1]
                        break
    else:
        tdis_files = list(ws.glob("*.tdis"))
        if tdis_files:
            tdis_file = tdis_files[0]

    if tdis_file is None or not tdis_file.exists():
        raise FileNotFoundError(
            f"找不到 TDIS 文件，{self.workspace} 不是一个有效的 MODFLOW 6 模型目录"
        )

    with open(tdis_file) as f:
        lines = f.readlines()

    in_perioddata = False
    data_line_count = 0
    modified = []

    for line in lines:
        stripped = line.strip()

        if stripped.upper().startswith("BEGIN PERIODDATA"):
            in_perioddata = True
            modified.append(line)
            continue
        if stripped.upper().startswith("END PERIODDATA"):
            in_perioddata = False
            modified.append(line)
            continue

        if not in_perioddata:
            modified.append(line)
            continue

        # 跳过空行和注释
        if not stripped or stripped.startswith("#"):
            modified.append(line)
            continue

        # 只改前两个数据行
        cols = stripped.split()
        if len(cols) < 3:
            modified.append(line)
            continue

        data_line_count += 1
        extra = " ".join(cols[3:]) if len(cols) > 3 else ""

        if data_line_count == 1:
            # 稳态占位：perlen 不动，nstp = 1，tsmult = 1
            perlen = cols[0]
            new_line = f"  {perlen}  1  1.0"
            if extra:
                new_line += "  " + extra
            modified.append(new_line + "\n")
        elif data_line_count == 2:
            # 瞬态占位：perlen = nstp = target_nstp，tsmult = 1
            new_line = f"  {target_nstp}.0  {target_nstp}  1.0"
            if extra:
                new_line += "  " + extra
            modified.append(new_line + "\n")
        else:
            # 理论上不会出现第三行，保留原样
            modified.append(line)

    new_content = "".join(modified)
    with open(tdis_file) as f:
        old_content = f.read()

    if new_content == old_content:
        return

    backup = tdis_file.with_suffix(".tdis.bak")
    tdis_file.replace(backup)
    with open(tdis_file, 'w') as f:
        f.write(new_content)

# ═══════════════════════════════════════════════════════════
#  预热（直接在 workspace 跑，不创建子目录）
# ═══════════════════════════════════════════════════════════

def _solve_steady_core(self, mf6):
    """
    纯稳态求解器：输入一个已初始化的 ModflowApi 实例，返回收敛后的水头。
    不修改任何 self 状态。
    """
    self._ensure_flopy_loaded()                            # ← 新增：确保网格尺寸可用
    
    mf6.prepare_time_step(1e9)
    mf6.prepare_solve(1)

    converged = False
    for _ in range(self.outer_maximum):
        if mf6.solve(1):
            converged = True
            break

    mf6.finalize_solve(1)
    mf6.finalize_time_step()

    if not converged:
        raise RuntimeError("稳态求解未收敛")

    mg = self._flopy_gwf.modelgrid
    head_flat = mf6.get_value(f"{self._gwf_name}/X")       # ✅ 已不硬编码
    return head_flat.reshape(mg.nlay, mg.nrow, mg.ncol).copy()  # ← 从 modelgrid 取尺寸

# ── 两个方法各自调用核心，处理各自的副作用 ──

def _do_warmup(self):
    """预热：临时引擎 → 求解 → 注入瞬态初始条件。
    注意：预热会按照初始设定的stress_period 0 里面的条件求出稳定解，不是stress_period 1里面的条件！！！
    """
    if self._warmed_up:
        return

    mf6_st = modflowapi.ModflowApi(
        self._mf6_lib_path, working_directory=self.workspace
    )
    mf6_st.initialize()

    head = self._solve_steady_core(mf6_st)  # 👈 复用
    mf6_st.finalize()
    del mf6_st

    # 预热专属副作用
    self.head = head.copy()
    self._last_head = head.copy()

    if self._transient_ready and self._engine is not None:
        self._engine.set_value(f"{self._gwf_name}/X", head.flatten())

    self._step_count = 0
    self._warmed_up = True

# ═══════════════════════════════════════════════════════════
#  同步边界（运行时动态修改）
# ═══════════════════════════════════════════════════════════

def _sync_boundaries(self):
    """
    将 self 中的边界数据同步到 modflowapi 模型中。

    前提：
      - _validate_transient_stress_periods 已保证模型只有 2 个 SP，
        且各边界包仅在 SP1 定义数据，因此 ml 上只暴露 _0 属性。
      - 若模型文件中未定义某个包，ml 上不会出现对应属性，直接跳过。

    各数据属性期望格式：
      self.recharge : 2D 数组 (nrow, ncol)
      self.wel_data  : list of ((lay, row, col), flux)
      self.ghb_data  : list of ((lay, row, col), head, cond)
      self.riv_data  : list of ((lay, row, col), stage, cond, rbot)
      self.drn_data  : list of ((lay, row, col), elev, cond)
      self.chd_data  : list of ((lay, row, col), head)
    """
    if self._engine is None or not hasattr(self, '_ml') or self._ml is None:
        return

    ml = self._ml

    # 所有边界包统一走 ml._0 路径
    boundary_map = [
        ('rch', 'recharge',  True),   # True = 需要从 2D 数组展平为 list
        ('wel', 'wel_data',  False),
        ('ghb', 'ghb_data',  False),
        ('riv', 'riv_data',  False),  # 为了完成与其他river模块的交互，可以每一步长通过request-handler修改这里实现
        ('drn', 'drn_data',  False),
        ('chd', 'chd_data',  False),
    ]

    for pkg_name, attr, is_array in boundary_map:
        # 守卫 1：模型里有没有这个包？
        if not hasattr(ml, f'{pkg_name}_0'):
            continue

        # 守卫 2：用户有没有给数据？
        raw = getattr(self, attr, None)
        if raw is None:
            continue

        # RCH 特殊处理：2D 数组 → 展平为 list
        if is_array:
            raw = self._to_2d(raw)
            if raw.ndim == 3:
                raw = raw[0, :, :]
            nrow, ncol = raw.shape
            data = [((0, i, j), raw[i, j]) for i in range(nrow) for j in range(ncol)]
        else:
            data = raw

        if len(data) == 0:
            continue

        self._set_list_bc(ml, pkg_name, data)

def _set_list_bc(self, ml, pkg_name, data):
    """
    将 list 格式的边界数据转为 np.recarray 并赋给 ml.{pkg_name}_0.stress_period_data。

    data 格式：
      list of ((lay, row, col), v1, v2, ...)  或  list of (lay, row, col, v1, v2, ...)
    """
    pkg = getattr(ml, f'{pkg_name}_0', None)
    if pkg is None:
        return

    dtype = pkg.stress_period_data.dtype
    records = []
    for item in data:
        if isinstance(item, tuple):
            records.append(item)
        else:
            cellid = tuple(item[:3])
            rest = tuple(item[3:])
            records.append((cellid,) + rest)

    pkg.stress_period_data = np.rec.array(records, dtype=dtype)

# ═══════════════════════════════════════════════════════════
#  运行
# ═══════════════════════════════════════════════════════════

def run_steady(self):
    """稳态求解：临时引擎 → 求解 → 返回 head。"""
    mf6 = modflowapi.ModflowApi(
        self._mf6_lib_path, working_directory=self.workspace
    )
    mf6.initialize()
    head = self._solve_steady_core(mf6)
    mf6.finalize()

    self.head = head.copy()
    self._last_head = head.copy()
    self.drawdown = None
    self._step_count += 1

def run_transient_step(self):
    """执行一个瞬态时间步"""
    if self.delta_t is None:
        raise ValueError("瞬态模式下 delta_t 不能为 None")

    if self.t > self.end_time:
        self._cleanup()
        print(f"警告：MODFLOW {self._name} 时间 {self.t} 已超过结束时间 {self.end_time}，不再运行")
        return None

    if self._need_warm_up and not self._warmed_up:
        self._do_warmup()

    self._ensure_mf6_engine()

    # ✅ 首次或引擎重启后加载 sim_grp 和 ml
    if not hasattr(self, '_sim_grp') or self._sim_grp is None:
        #从引擎加载 ApiSimulation，拿到可修改的模型对象
        self._sim_grp = modflowapi.extensions.ApiSimulation.load(self._engine)
        self._ml = getattr(self._sim_grp, self._gwf_name.lower())

    # ✅ 通过 ml 同步边界条件
    self._sync_boundaries()

    dt_days = self.delta_t / constants.DAY_TO_SECOND
    self._engine.prepare_time_step(dt_days)
    self._engine.prepare_solve(1)

    converged = False
    for _ in range(self.outer_maximum):
        if self._engine.solve(1):
            converged = True
            break

    self._engine.finalize_solve(1)
    self._engine.finalize_time_step()

    if not converged:
        raise RuntimeError(
            f"瞬态步未收敛：step={self._step_count}, dt={dt_days:.3f} days"
        )

    head = self._flopy_gwf.output.head().get_data()
    self._last_head = head
    self.head = head.copy()
    self.baseflow, self.leakage = self._compute_baseflow_leakage()
    self._step_count += 1

def _compute_baseflow_leakage(self):

    riv_pkg = getattr(self._ml, 'riv_0', None)
    if riv_pkg is None:
        return {}, {}

    simvals = np.asarray(
        self._engine.get_value(f'{self._gwf_name}/RIV_0/SIMVALS')
    )
    boundnames = riv_pkg.boundnames.get_data()

    baseflow = {}
    leakage = {}
    for name, q in zip(boundnames, simvals):
        if q < 0:
            baseflow[name] = -q
            leakage[name] = 0.0
        else:
            baseflow[name] = 0.0
            leakage[name] = q

    return baseflow, leakage

# ═══════════════════════════════════════════════════════════
#  清理
# ═══════════════════════════════════════════════════════════

def _cleanup(self):
    """清理所有 modflowapi 实例及框架自动创建的稳态子目录。"""
    for attr_name in ('_mf6',):
        mf6 = getattr(self, attr_name, None)
        if mf6 is not None:
            try:
                mf6.finalize()
            except Exception:
                pass

    self._transient_ready = False
    self._sim_grp = None
    self._ml = None

# ===== 导出类 =====
statetemplate.add_behaviours(behaviour_type='initialise_behaviours',
                              behaviours=[_extract_gwf_name])
statetemplate.add_behaviours(behaviour_type='run_behaviours',
                              behaviours=[run_transient_step])
statetemplate.add_behaviours(behaviour_type='auxiliary_behaviours',
                              behaviours=[_to_2d, _ensure_flopy_loaded, _ensure_mf6_engine, _validate_transient_stress_periods, _patch_nstp_in_workspace, _sync_boundaries, _set_list_bc, _solve_steady_core, _do_warmup, _compute_baseflow_leakage, run_steady, _cleanup])

statetemplate.dep_manager.register('np', 'numpy')
statetemplate.dep_manager.register('os', 'os')
statetemplate.dep_manager.register('modflowapi', 'modflowapi')
statetemplate.dep_manager.register('flopy', 'flopy')
statetemplate.dep_manager.register('re', 're')
statetemplate.dep_manager.register('Path', 'pathlib', 'Path')

gw_mf6 = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(gw_mf6)
StateBuilder.clean_dynamic_module('gw_mf6')
