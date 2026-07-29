# -*- coding: utf-8 -*-
"""
Created on Mon May 18 14:49:12 2026

@author: leyan
"""

from core.templates import StateTemplate
from core.factory import StateBuilder

statetemplate = StateTemplate(class_name='GW_MF6', base_class='State')

# —— 网格性质 ——
statetemplate.add_attr(
    attr_name='cell_area', attr_type='parameters',
    attr_value=None, attr_unit='m2', attr_doc='网格面积[nrow * ncol]'
)
# ── 初始与边界 ──
# 统一形式为list of tuples
statetemplate.add_attr(
    attr_name='rch_data', attr_type='inputs',
    attr_value=None, attr_unit='m/d', attr_doc='面状补给速率数据'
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
    attr_name='baseflow', attr_type='outputs',
    attr_value=None, attr_unit='m³', attr_doc='当前步基流总量 (向每个河流边界的排泄)'
)
statetemplate.add_attr(
    attr_name='leakage', attr_type='outputs',
    attr_value=None, attr_unit='m³', attr_doc='当前步渗漏总量 (每个河流边界向其的排泄)'
)
statetemplate.add_attr(
    attr_name='lateralflow_in', attr_type='outputs',
    attr_value=None, attr_unit='m³', attr_doc='当前步基流总量 (向每个河流边界的排泄)'
)
statetemplate.add_attr(
    attr_name='lateralflow_out', attr_type='outputs',
    attr_value=None, attr_unit='m³', attr_doc='当前步横向流出总量 (每个地下水边界向其的排泄)'
)
statetemplate.add_attr(
    attr_name='adjacent_boundary_cells', attr_type='parameters',
    attr_value={}, attr_unit='-', attr_doc='地下水边界与cells的对应关系'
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
    self._validate_transient_stress_period()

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

def _validate_transient_stress_period(self):
    """
    验证瞬态模型的应力期设置是否符合 gw_mf6 框架约束：

    1. 瞬态模型只能有 1 个应力期（transient）
    2. 边界包数据只能在 SP0 定义（这是 flopy 默认行为，仅作检查）
    """
    nper = self._flopy_sim.tdis.nper.data

    if nper != 1:
        raise RuntimeError(
            f"[gw_mf6] {self._name} 初始化失败：瞬态模型必须恰好包含 1 个应力期 "
            f"(SP0=transient)，当前为 {nper} 个。\n"
            f"请检查 TDIS 包的 perioddata 设置。预热如需稳态 SP，请在建模阶段自行配置。"
        )

    # 检查各边界包的数据键是否只包含 0
    boundary_packages = ['wel', 'ghb', 'riv', 'drn', 'chd', 'rch']
    for pkg_name in boundary_packages:
        pkg = getattr(self._flopy_gwf, pkg_name, None)
        if pkg is None:
            continue
        spd = pkg.stress_period_data.data
        if spd is None:
            continue
        if isinstance(spd, dict):
            extra_keys = set(spd.keys()) - {0}
            if extra_keys:
                raise RuntimeError(
                    f"[gw_mf6] {self._name} 初始化失败：边界包 '{pkg_name.upper()}' "
                    f"在 SP{extra_keys} 定义了数据，但模型只有 SP0 一个应力期。\n"
                    f"请将 stress_period_data 改为 {{0: ...}}。"
                )

def initialise_engine(self):
    """
    引擎启动后的一次性初始化：
    - 加载 ApiSimulation
    - 绑定可修改的模型对象 _ml
    """
    if self.delta_t is None:
        raise ValueError("瞬态模式下 delta_t 不能为 None")
    
    if not self.end_time:
        raise AttributeError(f'GW_MF6 {self._name}没有设置end_time，不会运行')
    
    self._ensure_mf6_engine()                              # 确保引擎已就绪
    self._sim_grp = modflowapi.extensions.ApiSimulation.load(self._engine)
    self._ml = getattr(self._sim_grp, self._gwf_name.lower())
    
    self._cache_static_boundaries_from_flopy()

def _patch_nstp_in_workspace(self, target_nstp=9999):
    """
    扫描 workspace 下的 MODFLOW 6 TDIS 文件，
    确保唯一的 transient 应力期 nstp >= target_nstp，
    且 perlen 也设为 target_nstp（保证足够的时间覆盖），tsmult=1。
    """
    ws = Path(self.workspace)
    tdis_file = None

    # 从 mfsim.nam 或 *.tdis 定位文件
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

        cols = stripped.split()
        if len(cols) < 3:
            modified.append(line)
            continue

        perlen = float(cols[0])
        nstp = int(cols[1])
        tsmult = float(cols[2])
        extra = " ".join(cols[3:]) if len(cols) > 3 else ""

        # 唯一的 transient 应力期：perlen=nstp=target_nstp, tsmult=1
        need_patch = (perlen < target_nstp or nstp < target_nstp or tsmult != 1.0)

        if need_patch:
            new_line = f"  {target_nstp}.0  {target_nstp}  1.0"
            if extra:
                new_line += "  " + extra
            modified.append(new_line + "\n")
        else:
            modified.append(line)

    new_content = "".join(modified)
    with open(tdis_file) as f:
        old_content = f.read()

    if new_content == old_content:
        return

    # 备份原文件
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

# ═══════════════════════════════════════════════════════════
#  同步边界（运行时动态修改）
# ═══════════════════════════════════════════════════════════

def _sync_boundaries(self):
    """
    将 self 中的边界数据同步到 modflowapi 模型中。

    各数据属性期望格式（统一为 list of tuples）：
      self.rch_data  : list of ((lay, row, col), recharge_rate)
      self.wel_data  : list of ((lay, row, col), q)
      self.ghb_data  : list of ((lay, row, col), bhead, cond)
      self.riv_data  : list of ((lay, row, col), stage, cond, rbot)
      self.drn_data  : list of ((lay, row, col), elev, cond)
      self.chd_data  : list of ((lay, row, col), head)
    """
    if self._engine is None or not hasattr(self, '_ml') or self._ml is None:
        return

    ml = self._ml

    boundary_map = [
        ('rch', 'rch_data'),
        ('wel', 'wel_data'),
        ('ghb', 'ghb_data'),
        ('riv', 'riv_data'),
        ('drn', 'drn_data'),
        ('chd', 'chd_data'),
    ]

    for pkg_name, attr in boundary_map:
        if not hasattr(ml, f'{pkg_name}_0'):
            continue

        data = getattr(self, attr, None)
        if data is None or len(data) == 0:
            continue

        # 解析 TS 名称 → 数值
        data = self._resolve_ts_in_data(pkg_name, data)

        self._set_list_bc(ml, pkg_name, data)

# def _sync_boundaries(self):
#     """
#     将 self 中的边界数据同步到 modflowapi 模型中。

#     各数据属性期望格式（统一为 list of tuples）：
#       self.rch_data  : list of ((lay, row, col), recharge_rate)
#       self.wel_data  : list of ((lay, row, col), q)
#       self.ghb_data  : list of ((lay, row, col), bhead, cond)
#       self.riv_data  : list of ((lay, row, col), stage, cond, rbot)
#       self.drn_data  : list of ((lay, row, col), elev, cond)
#       self.chd_data  : list of ((lay, row, col), head)
#     """
#     if self._engine is None or not hasattr(self, '_ml') or self._ml is None:
#         return

#     ml = self._ml

#     boundary_map = [
#         ('rch', 'rch_data'),
#         ('wel', 'wel_data'),
#         ('ghb', 'ghb_data'),
#         ('riv', 'riv_data'),
#         ('drn', 'drn_data'),
#         ('chd', 'chd_data'),
#     ]

#     for pkg_name, attr in boundary_map:
#         if not hasattr(ml, f'{pkg_name}_0'):
#             continue

#         data = getattr(self, attr, None)
#         if data is None or len(data) == 0:
#             continue

#         self._set_list_bc(ml, pkg_name, data)

# def _resolve_ts_in_data(self, pkg_name, data):
#     """把 data 中的 TS 名称替换为当前时间步的数值"""
#     if pkg_name not in ('wel', 'ghb'):
#         return data
    
#     ts_data = getattr(self, '_ts_cache', None)
#     if ts_data is None:
#         ts_data = {}
#         # 遍历所有带 TS 的包
#         for pkg_type in ['wel', 'ghb']:
#             pkg = self._flopy_gwf.get_package(pkg_type)
#             if pkg is None or not hasattr(pkg, 'ts'):
#                 continue
            
#             ts_spd = pkg.ts.timeseries.array
#             ts_namerec = pkg.ts.time_series_namerecord.array
            
#             ts_names = []
#             for name in ts_namerec.dtype.names:
#                 ts_names.append(str(ts_namerec[0][name]).strip())
            
#             array_cols = [c for c in ts_spd.dtype.names if c != 'ts_time']
#             for row in ts_spd:
#                 t = float(row['ts_time'])
#                 for col, name in zip(array_cols, ts_names):
#                     if name not in ts_data:
#                         ts_data[name] = []
#                     ts_data[name].append((t, float(row[col])))
        
#         for name in ts_data:
#             ts_data[name].sort(key=lambda x: x[0])
#         self._ts_cache = ts_data
    
#     current_time = self._step_count * (self.delta_t / 86400)
    
#     resolved = []
#     for item in data:
#         q_val = item[1]
#         if isinstance(q_val, (str, np.str_)):
#             ts_name = str(q_val)
#             if ts_name in ts_data and ts_data[ts_name]:
#                 times_values = ts_data[ts_name]
#                 if current_time <= times_values[0][0]:
#                     actual_q = times_values[0][1]
#                 elif current_time >= times_values[-1][0]:
#                     actual_q = times_values[-1][1]
#                 else:
#                     for i in range(len(times_values) - 1):
#                         if times_values[i][0] <= current_time <= times_values[i+1][0]:
#                             actual_q = times_values[i][1]
#                             break
#                 resolved.append((item[0], actual_q) + item[2:])
#             else:
#                 resolved.append(item)
#         else:
#             resolved.append(item)
#     return resolved
def _resolve_ts_in_data(self, pkg_name, data):
    """把 data 中的 TS 名称替换为当前时间步的数值"""
    if pkg_name not in ('wel', 'ghb', 'chd'):
        return data
    
    ts_data = getattr(self, '_ts_cache', None)
    if ts_data is None:
        ts_data = {}
        for pkg_type in ['wel', 'ghb', 'chd']:
            try:
                pkg = self._flopy_gwf.get_package(pkg_type)
                if pkg is None:
                    continue
                ts_pkg = getattr(pkg, 'ts', None)
                if ts_pkg is None or not hasattr(ts_pkg, 'timeseries'):
                    continue
                
                ts_spd = ts_pkg.timeseries.array
                ts_namerec = ts_pkg.time_series_namerecord.array
                
                ts_names = []
                for name in ts_namerec.dtype.names:
                    ts_names.append(str(ts_namerec[0][name]).strip())
                
                array_cols = [c for c in ts_spd.dtype.names if c != 'ts_time']
                for row in ts_spd:
                    t = float(row['ts_time'])
                    for col, name in zip(array_cols, ts_names):
                        if name not in ts_data:
                            ts_data[name] = []
                        ts_data[name].append((t, float(row[col])))
            except AttributeError:
                continue
        
        for name in ts_data:
            ts_data[name].sort(key=lambda x: x[0])
        self._ts_cache = ts_data
    
    current_time = self._step_count * (self.delta_t / 86400)
    
    resolved = []
    for item in data:
        q_val = item[1]
        if isinstance(q_val, (str, np.str_)):
            ts_name = str(q_val)
            if ts_name in ts_data and ts_data[ts_name]:
                times_values = ts_data[ts_name]
                if current_time <= times_values[0][0]:
                    actual_q = times_values[0][1]
                elif current_time >= times_values[-1][0]:
                    actual_q = times_values[-1][1]
                else:
                    for i in range(len(times_values) - 1):
                        if times_values[i][0] <= current_time <= times_values[i+1][0]:
                            actual_q = times_values[i][1]
                            break
                resolved.append((item[0], actual_q) + item[2:])
            else:
                resolved.append(item)
        else:
            resolved.append(item)
    return resolved

def _cache_boundaries_from_model(self):
    """从 modflowapi 读取 SPD，缓存为 list of tuples"""
    if self._engine is None or not hasattr(self, '_ml') or self._ml is None:
        return

    ml = self._ml

    boundary_map = [
        ('rch', 'rch_data'),
        ('wel', 'wel_data'),
        ('ghb', 'ghb_data'),
        ('riv', 'riv_data'),
        ('drn', 'drn_data'),
        ('chd', 'chd_data'),
    ]

    def is_number(s):
        try:
            float(s)
            return True
        except (ValueError, TypeError):
            return False

    for pkg_name, attr in boundary_map:
        pkg_key = f'{pkg_name}_0'
        if not hasattr(ml, pkg_key):
            continue

        pkg = getattr(ml, pkg_key)
        if not hasattr(pkg, 'stress_period_data'):
            continue

        spd = pkg.stress_period_data

        if not isinstance(spd, np.ndarray) or spd.dtype.names is None:
            continue

        fields = spd.dtype.names
        n = len(spd)
        data = []
        for i in range(n):
            row = tuple(
                tuple(spd[f][i]) if f in ('cellid', 'nodelist')
                else float(spd[f][i]) if is_number(spd[f][i])
                else str(spd[f][i])
                for f in fields
            )
            data.append(row)
        setattr(self, attr, data)
# def _cache_boundaries_from_model(self):
#     """从 modflowapi 读取 SPD，缓存为 list of tuples"""
#     if self._engine is None or not hasattr(self, '_ml') or self._ml is None:
#         return

#     ml = self._ml

#     boundary_map = [
#         ('rch', 'rch_data'),
#         ('wel', 'wel_data'),
#         ('ghb', 'ghb_data'),
#         ('riv', 'riv_data'),
#         ('drn', 'drn_data'),
#         ('chd', 'chd_data'),
#     ]

#     for pkg_name, attr in boundary_map:
#         pkg_key = f'{pkg_name}_0'
#         if not hasattr(ml, pkg_key):
#             continue

#         pkg = getattr(ml, pkg_key)
#         if not hasattr(pkg, 'stress_period_data'):
#             continue

#         spd = pkg.stress_period_data  # recarray

#         if not isinstance(spd, np.ndarray) or spd.dtype.names is None:
#             continue

#         # ✅ API 返回的字段（无 boundname），直接缓存
#         fields = spd.dtype.names
#         n = len(spd)
#         data = []
#         for i in range(n):
#             row = tuple(
#                 tuple(spd[f][i]) if f in ('cellid', 'nodelist')
#                 else float(spd[f][i])
#                 for f in fields
#             )
#             data.append(row)
#         setattr(self, attr, data)

#     # ✅ 注意：API 不返回 boundname，所以这里不更新 boundname
#     # 首次 enquire 时用的是 _cache_static_boundaries_from_flopy 的数据（含 boundname）
#     # 后续 _cache_boundaries_from_model 只更新数值，boundname 保持不变

def _cache_static_boundaries_from_flopy(self):
    """从 flopy 读取初始 SPD，缓存为 list of tuples（含 boundname/auxiliary/TS名称）"""
    gwf = self._flopy_gwf

    mg = gwf.modelgrid
    self.cell_area = mg.delr * mg.delc[:, np.newaxis]

    boundary_specs = [
        ('rch', 'rch_data', None),
        ('wel', 'wel_data', None),
        ('ghb', 'ghb_data', None),
        ('riv', 'riv_data', None),
        ('drn', 'drn_data', None),
        ('chd', 'chd_data', None),
    ]

    def is_number(s):
        try:
            float(s)
            return True
        except (ValueError, TypeError):
            return False

    for pkg_name, attr, _ in boundary_specs:
        pkg = gwf.get_package(pkg_name)
        if pkg is None:
            continue

        spd = pkg.stress_period_data.array

        if isinstance(spd, dict):
            spd0 = spd[0] if 0 in spd else next(iter(spd.values()))
        elif isinstance(spd, list):
            spd0 = spd[0]
        else:
            spd0 = spd

        if not isinstance(spd0, np.ndarray) or spd0.dtype.names is None:
            continue

        fields = spd0.dtype.names
        n = len(spd0)
        data = []
        for i in range(n):
            row = tuple(
                tuple(spd0[f][i]) if f == 'cellid'
                else str(spd0[f][i]) if f in ('boundname', 'aux', 'land_name')
                else float(spd0[f][i]) if is_number(spd0[f][i])
                else str(spd0[f][i])  # TS 名称保留为字符串
                for f in fields
            )
            data.append(row)

        setattr(self, attr, data)
# def _cache_static_boundaries_from_flopy(self):
#     """从 flopy 读取初始 SPD，缓存为 list of tuples（含 boundname/auxiliary）"""
#     gwf = self._flopy_gwf

#     mg = gwf.modelgrid
#     self.cell_area = mg.delr * mg.delc[:, np.newaxis]

#     # ✅ 通用的 fields 映射：用 None 表示自动读取所有字段
#     boundary_specs = [
#         ('rch', 'rch_data', None),
#         ('wel', 'wel_data', None),
#         ('ghb', 'ghb_data', None),
#         ('riv', 'riv_data', None),
#         ('drn', 'drn_data', None),
#         ('chd', 'chd_data', None),
#     ]

#     for pkg_name, attr, _ in boundary_specs:
#         pkg = gwf.get_package(pkg_name)
#         if pkg is None:
#             continue

#         spd = pkg.stress_period_data.array

#         if isinstance(spd, dict):
#             spd0 = spd[0] if 0 in spd else next(iter(spd.values()))
#         elif isinstance(spd, list):
#             spd0 = spd[0]
#         else:
#             spd0 = spd

#         if not isinstance(spd0, np.ndarray) or spd0.dtype.names is None:
#             continue

#         # ✅ 读取所有字段（含 boundname/auxiliary）
#         fields = spd0.dtype.names
#         n = len(spd0)
#         data = []
#         for i in range(n):
#             row = tuple(
#                 tuple(spd0[f][i]) if f == 'cellid'
#                 else str(spd0[f][i]) if f in ('boundname', 'aux', 'land_name')
#                 else float(spd0[f][i])
#                 for f in fields
#             )
#             data.append(row)

#         setattr(self, attr, data)

def _set_list_bc(self, ml, pkg_name, data):
    pkg = getattr(ml, f'{pkg_name}_0', None)
    if pkg is None:
        return

    spd = pkg.stress_period_data
    
    if hasattr(spd, 'dtype'):
        dtype = spd.dtype
    elif hasattr(spd, '_dtype'):
        dtype = spd._dtype
    else:
        return

    if isinstance(dtype, list):
        dtype = np.dtype(dtype)

    records = [tuple(item[:len(dtype.names)]) for item in data]
    pkg.stress_period_data = np.rec.array(records, dtype=dtype)
# def _set_list_bc(self, ml, pkg_name, data):
#     pkg = getattr(ml, f'{pkg_name}_0', None)
#     if pkg is None:
#         return

#     spd = pkg.stress_period_data
    
#     # ✅ 正确获取 dtype
#     if hasattr(spd, 'dtype'):
#         dtype = spd.dtype
#     elif hasattr(spd, '_dtype'):
#         dtype = spd._dtype
#     else:
#         # 从 data 推断
#         return

#     # ✅ 如果 dtype 是 list，转为 numpy dtype
#     if isinstance(dtype, list):
#         dtype = np.dtype(dtype)
    
#     n_fields = len(dtype.names)
#     records = []
#     for item in data:
#         if isinstance(item[0], tuple):
#             cellid = item[0]
#             rest = item[1:]
#         else:
#             cellid = tuple(item[:3])
#             rest = item[3:]

#         record = (cellid,) + tuple(rest[:n_fields-1])
#         records.append(record)

#     pkg.stress_period_data = np.rec.array(records, dtype=dtype)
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
    
    if self.t > self.end_time:
        self._cleanup()
        print(f"警告：MODFLOW {self._name} 时间 {self.t} 已超过结束时间 {self.end_time}，不再运行")
        return None
    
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
    self.lateralflow_in, self.lateralflow_out = self._compute_lateral_flows()
    self._step_count += 1
    
    self._cache_boundaries_from_model() # 更新本步边界条件供外界查询交互

def _compute_baseflow_leakage(self):

    riv_pkg = getattr(self._ml, 'riv_0', None)
    if riv_pkg is None:
        return {}, {}

    # 1) SIMVALS 从 modflowapi 拿（运行时动态值）
    simvals = np.asarray(
        self._engine.get_value(f'{self._gwf_name}/RIV_0/SIMVALS')
    )
    # 2) boundnames 从 flopy 拿（静态元数据）
    riv_pkg_flopy = self._flopy_gwf.get_package('riv')
    spd = riv_pkg_flopy.stress_period_data.array
    spd0 = spd[0] if isinstance(spd, (list, dict)) else spd

    raw_names = spd0['boundname']
    boundnames = [
        name for name in raw_names
        if not (isinstance(name, float) and np.isnan(name))
    ]

    # 3) 按名称汇总
    baseflow = {}
    leakage = {}
    for name, q in zip(boundnames, simvals):
        if name not in baseflow:
            baseflow[name] = 0.0
            leakage[name] = 0.0
        if q < 0:
            baseflow[name] += -q         # 自河流流出 → baseflow，累加
        else:
            leakage[name] += q           # 自河流流入 → leakage，累加

    return baseflow, leakage

def _compute_lateral_flows(self):
    ghb_pkg = getattr(self._ml, 'ghb_0', None)
    if ghb_pkg is None:
        return {}, {}

    simvals = np.asarray(
        self._engine.get_value(f'{self._gwf_name}/GHB_0/SIMVALS')
    )

    ghb_pkg_flopy = self._flopy_gwf.get_package('ghb')
    spd = ghb_pkg_flopy.stress_period_data.array
    spd0 = spd[0] if isinstance(spd, (list, dict)) else spd
    cellids = spd0['cellid']

    # 先建立 row,col → simval 索引
    flux_by_cell = {(cellid[1], cellid[2]): simvals[i] for i, cellid in enumerate(cellids)}

    lateral_flow_in = {}
    lateral_flow_out = {}
    
    for gw_name in self.adjacent_boundary_cells:
        lateral_flow_in[gw_name] = 0.0
        lateral_flow_out[gw_name] = 0.0
    
    for gw_name, cells in self.adjacent_boundary_cells.items():
        for r, c in cells:
            q = flux_by_cell.get((r, c), 0.0)
            if q < 0:
                lateral_flow_out[gw_name] += -q # 流出
            else:
                lateral_flow_in[gw_name] += q # 流入

    return lateral_flow_in, lateral_flow_out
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
                              behaviours=[_extract_gwf_name, initialise_engine])
statetemplate.add_behaviours(behaviour_type='run_behaviours',
                              behaviours=[run_transient_step])
statetemplate.add_behaviours(behaviour_type='auxiliary_behaviours',
                              behaviours=[_to_2d, _ensure_flopy_loaded, _ensure_mf6_engine, _validate_transient_stress_period, _patch_nstp_in_workspace, _sync_boundaries, _cache_boundaries_from_model, _cache_static_boundaries_from_flopy, _set_list_bc, _resolve_ts_in_data, _solve_steady_core, _compute_baseflow_leakage, _compute_lateral_flows, run_steady, _cleanup])

statetemplate.dep_manager.register('np', 'numpy')
statetemplate.dep_manager.register('os', 'os')
statetemplate.dep_manager.register('modflowapi', 'modflowapi')
statetemplate.dep_manager.register('flopy', 'flopy')
statetemplate.dep_manager.register('re', 're')
statetemplate.dep_manager.register('Path', 'pathlib', 'Path')

gw_mf6 = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(gw_mf6)
StateBuilder.clean_dynamic_module('gw_mf6')
