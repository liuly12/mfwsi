
# -*- coding: utf-8 -*-
"""GW_MF6 — MODFLOW 6 groundwater module wrapped as an MFWSI Module."""
from datetime import datetime
from mfwsi.design import ModuleTemplate, ModuleBuilder

# =========================================================================
# 1. Template — attributes
# =========================================================================
template = ModuleTemplate(
    class_name='GW_MF6',
    base_class='Module',
    category='groundwater',
)

# — parameters (fixed at construction, unchanged during run) —
template.add_attr('cell_area', 'parameters', None, 'm2', 'Cell area [nrow x ncol]')
template.add_attr('outer_maximum', 'parameters', 500, '-', 'IMS outer-iteration limit (read from the IMS file)')
template.add_attr('end_time', 'parameters', None, '-', 'Simulation end time')
template.add_attr('workspace', 'parameters', None, '-', 'MODFLOW 6 input file directory (required)')
template.add_attr('_mf6_lib_path', 'parameters', None, '-', 'Path to the libmf6 shared library (required)')
template.add_attr('_gwf_name', 'parameters', None, '-', 'GWF model name (uppercase, read automatically from mfsim.nam)')
template.add_attr('adjacent_boundary_cells', 'parameters', {}, '-', 'Mapping from GHB boundary name to (row, col)')

# — inputs (synced from outside at every step) —
template.add_attr('rch_data', 'inputs', None, 'm/d', 'Distributed recharge SPD (list of tuples)')
template.add_attr('chd_data', 'inputs', None, '-', 'Constant-head boundary SPD')
template.add_attr('riv_data', 'inputs', None, '-', 'River boundary SPD')
template.add_attr('wel_data', 'inputs', None, '-', 'Well SPD')
template.add_attr('drn_data', 'inputs', None, '-', 'Drain boundary SPD')
template.add_attr('ghb_data', 'inputs', None, '-', 'General head boundary SPD')

# — outputs (written back at every step) —
template.add_attr('baseflow', 'outputs', None, 'm3', 'Total baseflow in the current step (aggregated by RIV boundname)')
template.add_attr('leakage', 'outputs', None, 'm3', 'Total leakage in the current step (aggregated by RIV boundname)')
template.add_attr('lateralflow_in', 'outputs', None, 'm3', 'Lateral inflow (aggregated over GHB boundaries)')
template.add_attr('lateralflow_out', 'outputs', None, 'm3', 'Lateral outflow (aggregated over GHB boundaries)')

# — state_vars (persist across steps) —
template.add_attr('_last_head', 'state_vars', None, 'm', 'Head field at the previous time')
template.add_attr('_step_count', 'state_vars', 0, '-', 'Number of transient steps executed')
template.add_attr('_transient_ready', 'state_vars', False, '-', 'Whether the transient engine is initialised')
template.add_attr('_engine', 'state_vars', None, '-', 'modflowapi runtime engine')
template.add_attr('_flopy_sim', 'state_vars', None, '-', 'flopy MFSimulation object')
template.add_attr('_flopy_gwf', 'state_vars', None, '-', 'flopy ModflowGwf object')
template.add_attr('_sim_grp', 'state_vars', None, '-', 'modflowapi ApiSimulation')
template.add_attr('_ml', 'state_vars', None, '-', 'Model instance inside the ApiSimulation')
template.add_attr('_ts_cache', 'state_vars', None, '-', 'TS name to time series cache')
template.add_attr('head', 'state_vars', None, 'm', 'Current head field')
template.add_attr('drawdown', 'state_vars', None, 'm', 'Drawdown field (None after steady state)')

# =========================================================================
# 2. Behaviours — auxiliary functions
# =========================================================================

def _patch_apimodel_node_mapping(self):
    """Monkey-patch ApiModel._set_node_mapping.

    The original method has a bug in the branch where the node count equals the
    NODES length; without this patch, well boundaries cannot be modified.
    This method is idempotent, so calling it repeatedly is safe.
    """
    def _set_node_mapping_fixed(api_model_self):
        node_addr = api_model_self.mf6.get_var_address(
            'NODES', api_model_self.name, api_model_self.dis_name
        )
        nodes = api_model_self.mf6.get_value(node_addr)
        if nodes == api_model_self.size:
            nodeuser = np.arange(api_model_self.size, dtype=int)
            nodereduced = np.copy(nodeuser)
        else:
            nodeuser_addr = api_model_self.mf6.get_var_address(
                'NODEUSER', api_model_self.name, api_model_self.dis_name
            )
            nodeuser = api_model_self.mf6.get_value(nodeuser_addr) - 1
            nodereduced_addr = api_model_self.mf6.get_var_address(
                'NODEREDUCED', api_model_self.name, api_model_self.dis_name
            )
            nodereduced = api_model_self.mf6.get_value(nodereduced_addr) - 1
        api_model_self._nodetouser = nodeuser
        api_model_self._usertonode = nodereduced

    modflowapi.extensions.apimodel.ApiModel._set_node_mapping = _set_node_mapping_fixed


def _ensure_flopy_loaded(self):
    """Load the flopy objects (only once) and read outer_maximum from the IMS file."""
    if self._flopy_gwf is not None:
        return
    self._flopy_sim = flopy.mf6.MFSimulation.load(
        sim_ws=self.workspace, verbosity_level=0
    )
    self._flopy_gwf = self._flopy_sim.get_model(self._gwf_name)

    if self._flopy_sim.ims.outer_maximum.data:
        self.outer_maximum = self._flopy_sim.ims.outer_maximum.data

    self._validate_transient_stress_period()


def _validate_transient_stress_period(self):
    """Transient model constraint: exactly 1 stress period; boundary data defined in SP0 only."""
    nper = self._flopy_sim.tdis.nper.data
    if nper != 1:
        raise RuntimeError(
            f'[GW_MF6] {self._name} initialisation failed: a transient model must have exactly 1 '
            f'stress period, but {nper} were found.'
        )
    for pkg_name in ['wel', 'ghb', 'riv', 'drn', 'chd', 'rch']:
        pkg = getattr(self._flopy_gwf, pkg_name, None)
        if pkg is None:
            continue
        spd = pkg.stress_period_data.data
        if spd is None or not isinstance(spd, dict):
            continue
        extra = set(spd.keys()) - {0}
        if extra:
            raise RuntimeError(
                f'[GW_MF6] {self._name} initialisation failed: boundary package {pkg_name.upper()} '
                f'defines data in SP{extra}, but the model only has SP0.'
            )


def _patch_nstp_in_workspace(self, target_nstp=9999):
    """Ensure the single transient stress period in TDIS has nstp >= target_nstp and tsmult=1."""
    ws = Path(self.workspace)
    tdis_file = None
    nam_file = ws / 'mfsim.nam'
    if nam_file.exists():
        with open(nam_file) as f:
            for line in f:
                if 'TDIS6' in line.upper():
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        tdis_file = ws / parts[-1]
                        break
    if tdis_file is None:
        tdis_files = list(ws.glob('*.tdis'))
        if tdis_files:
            tdis_file = tdis_files[0]
    if tdis_file is None or not tdis_file.exists():
        raise FileNotFoundError(f'Could not find the TDIS file in: {self.workspace}')

    with open(tdis_file) as f:
        lines = f.readlines()

    in_perioddata = False
    modified = []
    for line in lines:
        stripped = line.strip()
        if stripped.upper().startswith('BEGIN PERIODDATA'):
            in_perioddata = True
            modified.append(line)
            continue
        if stripped.upper().startswith('END PERIODDATA'):
            in_perioddata = False
            modified.append(line)
            continue
        if not in_perioddata or not stripped or stripped.startswith('#'):
            modified.append(line)
            continue
        cols = stripped.split()
        if len(cols) < 3:
            modified.append(line)
            continue
        perlen, nstp, tsmult = float(cols[0]), int(cols[1]), float(cols[2])
        extra = ' '.join(cols[3:]) if len(cols) > 3 else ''
        if perlen < target_nstp or nstp < target_nstp or tsmult != 1.0:
            new_line = f'  {target_nstp}.0  {target_nstp}  1.0'
            if extra:
                new_line += '  ' + extra
            modified.append(new_line + '\n')
        else:
            modified.append(line)

    new_content = ''.join(modified)
    with open(tdis_file) as f:
        old_content = f.read()
    if new_content == old_content:
        return
    backup = tdis_file.with_suffix('.tdis.bak')
    tdis_file.replace(backup)
    with open(tdis_file, 'w') as f:
        f.write(new_content)


def _ensure_mf6_engine(self):
    """Initialise the persistent transient engine (required for transient mode only)."""
    if self._engine is not None:
        return
    self._ensure_flopy_loaded()
    self._patch_nstp_in_workspace()
    self._engine = modflowapi.ModflowApi(
        self._mf6_lib_path, working_directory=self.workspace
    )
    self._engine.initialize()
    self._transient_ready = True


def _to_2d(self, data):
    """Convert a scalar / 1D array to 2D; dimensions are taken from modelgrid."""
    self._ensure_flopy_loaded()
    mg = self._flopy_gwf.modelgrid
    arr = np.asarray(data, dtype=float)
    if arr.ndim == 2:
        return arr
    if arr.ndim == 0:
        return np.full((mg.nrow, mg.ncol), arr)
    if arr.ndim == 1:
        return arr.reshape(mg.nrow, mg.ncol)
    raise ValueError(f'_to_2d accepts only scalar / 1D / 2D input, got ndim={arr.ndim}')


def _resolve_ts_in_data(self, pkg_name, data):
    """Replace TS names in wel / ghb / chd boundary data with values at the current step."""
    if pkg_name not in ('wel', 'ghb', 'chd'):
        return data

    ts_data = self._ts_cache
    if ts_data is None:
        ts_data = {}
        for pkg_type in ('wel', 'ghb', 'chd'):
            try:
                pkg = self._flopy_gwf.get_package(pkg_type)
                if pkg is None:
                    continue
                ts_pkg = getattr(pkg, 'ts', None)
                if ts_pkg is None or not hasattr(ts_pkg, 'timeseries'):
                    continue
                ts_spd = ts_pkg.timeseries.array
                ts_namerec = ts_pkg.time_series_namerecord.array
                ts_names = [
                    str(ts_namerec[0][name]).strip()
                    for name in ts_namerec.dtype.names
                ]
                array_cols = [c for c in ts_spd.dtype.names if c != 'ts_time']
                for row in ts_spd:
                    t = float(row['ts_time'])
                    for col, name in zip(array_cols, ts_names):
                        ts_data.setdefault(name, []).append((t, float(row[col])))
            except AttributeError:
                continue
        for name in ts_data:
            ts_data[name].sort(key=lambda x: x[0])
        self._ts_cache = ts_data

    current_time = self._step_count * (self.delta_t / 86400.0)

    resolved = []
    for item in data:
        q_val = item[1]
        if isinstance(q_val, (str, np.str_)):
            ts_name = str(q_val)
            times_values = ts_data.get(ts_name)
            if not times_values:
                resolved.append(item)
                continue
            if current_time <= times_values[0][0]:
                actual_q = times_values[0][1]
            elif current_time >= times_values[-1][0]:
                actual_q = times_values[-1][1]
            else:
                actual_q = times_values[-1][1]
                for i in range(len(times_values) - 1):
                    if times_values[i][0] <= current_time <= times_values[i + 1][0]:
                        actual_q = times_values[i][1]
                        break
            resolved.append((item[0], actual_q) + item[2:])
        else:
            resolved.append(item)
    return resolved


def _set_list_bc(self, ml, pkg_name, data):
    """Convert a list of tuples into a numpy recarray and assign it to the modflowapi package."""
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


def _sync_boundaries(self):
    """Sync the 6 boundary lists held on self into the modflowapi model."""
    if self._engine is None or self._ml is None:
        return
    boundary_map = [
        ('rch', 'rch_data'),
        ('wel', 'wel_data'),
        ('ghb', 'ghb_data'),
        ('riv', 'riv_data'),
        ('drn', 'drn_data'),
        ('chd', 'chd_data'),
    ]
    for pkg_name, attr in boundary_map:
        if not hasattr(self._ml, f'{pkg_name}_0'):
            continue
        data = getattr(self, attr, None)
        if not data:
            continue
        data = self._resolve_ts_in_data(pkg_name, data)
        self._set_list_bc(self._ml, pkg_name, data)


def _cache_boundaries_from_model(self):
    """Read SPD from modflowapi and cache it as a list of tuples (values only; boundname follows flopy)."""
    if self._engine is None or self._ml is None:
        return

    def _is_num(s):
        try:
            float(s)
            return True
        except (ValueError, TypeError):
            return False

    for pkg_name in ('rch', 'wel', 'ghb', 'riv', 'drn', 'chd'):
        pkg = getattr(self._ml, f'{pkg_name}_0', None)
        if pkg is None or not hasattr(pkg, 'stress_period_data'):
            continue
        spd = pkg.stress_period_data
        if not isinstance(spd, np.ndarray) or spd.dtype.names is None:
            continue
        fields = spd.dtype.names
        rows = [
            tuple(
                tuple(spd[f][i]) if f in ('cellid', 'nodelist')
                else float(spd[f][i]) if _is_num(spd[f][i])
                else str(spd[f][i])
                for f in fields
            )
            for i in range(len(spd))
        ]
        setattr(self, f'{pkg_name}_data', rows)


def _cache_static_boundaries_from_flopy(self):
    """Read the initial SPD from flopy (including boundname / aux / TS names)."""
    gwf = self._flopy_gwf
    mg = gwf.modelgrid
    self.cell_area = mg.delr * mg.delc[:, np.newaxis]

    def _is_num(s):
        try:
            float(s)
            return True
        except (ValueError, TypeError):
            return False

    for pkg_name in ('rch', 'wel', 'ghb', 'riv', 'drn', 'chd'):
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
        rows = [
            tuple(
                tuple(spd0[f][i]) if f == 'cellid'
                else str(spd0[f][i]) if f in ('boundname', 'aux', 'land_name')
                else float(spd0[f][i]) if _is_num(spd0[f][i])
                else str(spd0[f][i])
                for f in fields
            )
            for i in range(len(spd0))
        ]
        setattr(self, f'{pkg_name}_data', rows)


def _solve_steady_core(self, mf6):
    """Pure steady-state solver: takes an initialised ModflowApi and returns the converged head."""
    self._ensure_flopy_loaded()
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
        raise RuntimeError('Steady-state solve did not converge')
    mg = self._flopy_gwf.modelgrid
    head_flat = mf6.get_value(f'{self._gwf_name}/X')
    return head_flat.reshape(mg.nlay, mg.nrow, mg.ncol).copy()


def _compute_baseflow_leakage(self):
    """Aggregate baseflow / leakage by RIV boundname."""
    if getattr(self._ml, 'riv_0', None) is None:
        return {}, {}
    simvals = np.asarray(self._engine.get_value(f'{self._gwf_name}/RIV_0/SIMVALS'))
    riv_pkg = self._flopy_gwf.get_package('riv')
    spd = riv_pkg.stress_period_data.array
    spd0 = spd[0] if isinstance(spd, (list, dict)) else spd
    boundnames = [
        name for name in spd0['boundname']
        if not (isinstance(name, float) and np.isnan(name))
    ]
    baseflow, leakage = {}, {}
    for name, q in zip(boundnames, simvals):
        baseflow.setdefault(name, 0.0)
        leakage.setdefault(name, 0.0)
        if q < 0:
            baseflow[name] += -q
        else:
            leakage[name] += q
    return baseflow, leakage


def _compute_lateral_flows(self):
    """Aggregate GHB lateral inflow / outflow according to adjacent_boundary_cells."""
    if getattr(self._ml, 'ghb_0', None) is None:
        return {}, {}
    simvals = np.asarray(self._engine.get_value(f'{self._gwf_name}/GHB_0/SIMVALS'))
    ghb_pkg = self._flopy_gwf.get_package('ghb')
    spd = ghb_pkg.stress_period_data.array
    spd0 = spd[0] if isinstance(spd, (list, dict)) else spd
    cellids = spd0['cellid']
    flux_by_cell = {(cid[1], cid[2]): simvals[i] for i, cid in enumerate(cellids)}
    lateral_flow_in = {name: 0.0 for name in self.adjacent_boundary_cells}
    lateral_flow_out = {name: 0.0 for name in self.adjacent_boundary_cells}
    for gw_name, cells in self.adjacent_boundary_cells.items():
        for r, c in cells:
            q = flux_by_cell.get((r, c), 0.0)
            if q < 0:
                lateral_flow_out[gw_name] += -q
            else:
                lateral_flow_in[gw_name] += q
    return lateral_flow_in, lateral_flow_out


def run_steady(self):
    """Steady-state solve with a temporary engine, then update head / drawdown."""
    mf6 = modflowapi.ModflowApi(
        self._mf6_lib_path, working_directory=self.workspace
    )
    mf6.initialize()
    try:
        head = self._solve_steady_core(mf6)
    finally:
        mf6.finalize()
    self.head = head.copy()
    self._last_head = head.copy()
    self.drawdown = None
    self._step_count += 1


def _cleanup(self):
    """Release the modflowapi instance."""
    engine = self._engine
    if engine is not None:
        try:
            engine.finalize()
        except Exception:
            pass
    self._engine = None
    self._transient_ready = False
    self._sim_grp = None
    self._ml = None

# =========================================================================
# 3. Behaviours — initialisation / run
# =========================================================================

def _extract_gwf_name(self):
    """Read the GWF model name (uppercase) from mfsim.nam."""
    nam_path = Path(self.workspace) / 'mfsim.nam'
    if not nam_path.exists():
        raise FileNotFoundError(f'[GW_MF6] {self._name}: could not find {nam_path}')
    with open(nam_path) as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue
            if stripped.lower().startswith('gwf6'):
                self._gwf_name = stripped.split()[-1].upper()
                return
    raise RuntimeError(
        f'[GW_MF6] {self._name} initialisation failed: no GWF6 model found in mfsim.nam'
    )


def initialise_engine(self):
    """Initialise the transient engine, bind the ApiSimulation and cache static boundaries."""
    if self.delta_t is None:
        raise ValueError('delta_t must not be None in transient mode')
    if self.end_time is None:
        raise AttributeError(f'GW_MF6 {self._name} has no end_time set and will not run')

    self._ensure_mf6_engine()
    self._sim_grp = modflowapi.extensions.ApiSimulation.load(self._engine)
    self._ml = getattr(self._sim_grp, self._gwf_name.lower())
    self._cache_static_boundaries_from_flopy()


def run_transient_step(self):
    """Execute one transient time step."""
    if self.t > self.end_time:
        self._cleanup()
        print(
            f'Warning: MODFLOW {self._name} time {self.t} has exceeded end_time {self.end_time}'
        )
        return None

    self._sync_boundaries()

    dt_days = self.delta_t / 86400.0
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
            f'Transient step did not converge: step={self._step_count}, dt={dt_days:.3f} days'
        )

    head = self._flopy_gwf.output.head().get_data()
    self._last_head = head
    self.head = head.copy()
    self.baseflow, self.leakage = self._compute_baseflow_leakage()
    self.lateralflow_in, self.lateralflow_out = self._compute_lateral_flows()
    self._step_count += 1

    self._cache_boundaries_from_model()

# =========================================================================
# 4. Register behaviours
# =========================================================================
template.add_behaviours('auxiliary_behaviours', [
    _patch_apimodel_node_mapping,
    _ensure_flopy_loaded,
    _validate_transient_stress_period,
    _patch_nstp_in_workspace,
    _ensure_mf6_engine,
    _to_2d,
    _resolve_ts_in_data,
    _set_list_bc,
    _sync_boundaries,
    _cache_boundaries_from_model,
    _cache_static_boundaries_from_flopy,
    _solve_steady_core,
    _compute_baseflow_leakage,
    _compute_lateral_flows,
    run_steady,
    _cleanup,
])
template.add_behaviours('initialisation_behaviours', [
    _patch_apimodel_node_mapping,   # must be patched before the engine is loaded
    _extract_gwf_name,
    initialise_engine,
])
template.add_behaviours('running_behaviours', [run_transient_step])
template.set_behaviour_running_order(['run_transient_step'])

# =========================================================================
# 5. Dependencies
# =========================================================================
template.dep_manager.register('np', 'numpy')
template.dep_manager.register('os', 'os')
template.dep_manager.register('modflowapi', 'modflowapi')
template.dep_manager.register('flopy', 'flopy')
template.dep_manager.register('re', 're')
template.dep_manager.register('Path', 'pathlib', 'Path')

# =========================================================================
# 6. Build
# =========================================================================
print('Building GW_MF6 module...')
GW_MF6 = ModuleBuilder.build(template)

if __name__ == "__main__":
    import inspect
    import sys

    print("=" * 60)
    print(" GW_MF6 — Structural Checks")
    print("=" * 60)

    # ------------------------------------------------------------
    # [1] Class generated
    # ------------------------------------------------------------
    print("\n[1] Class generated")
    print(f"    GW_MF6       : {GW_MF6}")
    print(f"    __name__     : {GW_MF6.__name__}")
    print(f"    __module__   : {GW_MF6.__module__}")
    src_file = inspect.getfile(GW_MF6)
    print(f"    Source file  : {src_file}")
    try:
        n_lines = sum(1 for _ in open(src_file, encoding='utf-8'))
        print(f"    Source lines : {n_lines}")
    except OSError:
        print(f"    Source lines : <unreadable>")

    # ------------------------------------------------------------
    # [2] Class-level probe
    # ------------------------------------------------------------
    print("\n[2] Methods on the class")
    methods = [n for n in GW_MF6.__dict__ if callable(GW_MF6.__dict__[n])]
    for name in sorted(methods):
        if name.startswith('__') and name.endswith('__'):
            continue
        try:
            sig = str(inspect.signature(getattr(GW_MF6, name)))
        except (ValueError, TypeError):
            sig = '(...)'
        print(f"    {name}{sig}")

    # ------------------------------------------------------------
    # [3] __static_attributes__ probe (Python 3.13+)
    # ------------------------------------------------------------
    static_attrs = getattr(GW_MF6, '__static_attributes__', None)
    if static_attrs:
        print(f"\n[3] __static_attributes__  ({len(static_attrs)} items)")
        for name in static_attrs:
            print(f"    {name}")
    else:
        print("\n[3] __static_attributes__  <empty or unsupported>")

    # ------------------------------------------------------------
    # [4] Source preview (first 60 lines)
    # ------------------------------------------------------------
    print(f"\n[4] Source preview (first 60 lines of {src_file})")
    try:
        with open(src_file, encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                if i > 60:
                    print(f"    ... ({n_lines - 60} more lines)")
                    break
                print(f"    {i:>3} | {line.rstrip()}")
    except OSError as e:
        print(f"    <cannot read: {e}>")

    # ------------------------------------------------------------
    # [5] Class registry / importability
    # ------------------------------------------------------------
    print("\n[5] Class registry / importability")
    try:
        from mfwsi.core.module_loader import find_class_in_modulelib   # <- patched import
        cls = find_class_in_modulelib('GW_MF6')
        print(f"    find_class_in_modulelib('GW_MF6') → {cls}")
        print(f"    cls.__module__ = {cls.__module__}")
        print(f"    same object as in-memory GW_MF6? {cls is GW_MF6}")
    except Exception as e:
        print(f"    [FAIL] find_class_in_modulelib failed: {type(e).__name__}: {e}")

    # ------------------------------------------------------------
    # [6] Instance-attribute inventory (requires instantiation)
    # ------------------------------------------------------------
    print("\n[6] Instance-attribute inventory")
    print("    (_attr_types / _behaviours live on the *instance*, not the class)")
    print("    Skipping by default — instantiation triggers")
    print("    initialisation_behaviours → needs a real MF6 workspace.")
    print("    Set RUN_INSTANCE_PROBE = True and fill WS_PATH / LIB_PATH.")
    RUN_INSTANCE_PROBE = False

    if RUN_INSTANCE_PROBE:
        import os
        WS_PATH  = r'D:\path\to\your\mf6\workspace'
        LIB_PATH = r'D:\path\to\libmf6.dll'
        if not os.path.isdir(WS_PATH):
            print(f"    [WARN] WS_PATH not found: {WS_PATH}")
        else:
            gw = GW_MF6(
                name='gw_probe', t=datetime(2020, 1, 1), delta_t=86400.0,
                workspace=WS_PATH, _mf6_lib_path=LIB_PATH,
                end_time=datetime(2020, 12, 31),
            )
            for attr_type in ('parameters', 'inputs', 'outputs', 'state_vars'):
                names = sorted(gw._attr_types.get(attr_type, []))
                print(f"    {attr_type:<12}: {len(names):>2}  {names}")
            for beh_type in ('initialisation_behaviours',
                             'running_behaviours',
                             'auxiliary_behaviours'):
                names = sorted(gw._behaviours.get(beh_type, []))
                print(f"    {beh_type:<26}: {len(names):>2}")

    print("\nStructural checks complete.")