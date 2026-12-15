# -*- coding: utf-8 -*-
"""PySWMM — run SWMM in a subprocess, one per module instance.

Requires:
    pip install pyswmm

Build with:
    python examples/module_design/design_pyswmm.py

The generated module.py contains `_swmm_subprocess_entry` at the *top level*
(before `class PySWMM`) so that multiprocessing.spawn can pickle it
by __module__ + __qualname__ and locate it in any child process.
"""
import inspect

from mfwsi.design import ModuleTemplate, ModuleBuilder


# =========================================================================
# Module-level function — MUST live in this .py file at module scope.
# All imports go INSIDE the body so the function is self-contained after
# being copied into module.py and pickled by multiprocessing.spawn.
# =========================================================================
# Module-level function (not a class method, no self required).
# Argument order must strictly match the args tuple passed to mp.Process.
def _swmm_subprocess_entry(patched_path, cmd_queue, res_queue, delta_t, routing_step, outfall_ids):
    import traceback
    import pyswmm
    import datetime as dt
    sim = None
    closed = False
    try:
        # Reset pyswmm singleton state
        if hasattr(pyswmm.simulation, '_sim_state_instance'):
            pyswmm.simulation._sim_state_instance.sim_is_instantiated = False
        
        sim = pyswmm.Simulation(patched_path)
        sim.start()
        res_queue.put({'status': 'ready', 'start_time': sim.current_time, 'end_time': sim.end_time})
        
        last_report_time = sim.current_time
        sim_ended = False
        total_substeps = 0

        while not sim_ended:
            cmd = cmd_queue.get()
            if cmd['command'] == 'stop':
                break
            if cmd['command'] == 'step':
                # Set rainfall / inflow boundary conditions
                for gage_id, val in cmd.get('rainfall', {}).items():
                    sim._model.setGagePrecip(str(gage_id), float(val))
                for node_id, val in cmd.get('inflow', {}).items():
                    if float(val) > 0:
                        sim._model.setNodeInflow(str(node_id), float(val))
                
                next_report = min(sim.end_time, last_report_time + dt.timedelta(seconds=delta_t))
                step_error = False
                substeps = 0
                while sim.current_time < next_report:
                    time_code = sim._model.swmm_step()
                    substeps += 1
                    if time_code < 0:
                        step_error = True
                        break
                total_substeps += substeps
                end_reached = step_error or sim.current_time >= sim.end_time
                if end_reached:
                    sim_ended = True

                # Aggregate outfall flows
                outfall_flow = 0.0
                if not step_error and outfall_ids:
                    nodes = pyswmm.Nodes(sim)
                    for oid in outfall_ids:
                        for node in nodes:
                            if node.nodeid == oid:
                                outfall_flow += node.total_inflow
                                break
                res_queue.put({
                    'status': 'ok' if not end_reached else 'finished',
                    'outfall_flow': outfall_flow,
                    'outfall_volume': outfall_flow * delta_t,
                    'end_reached': end_reached,
                    'substeps': substeps,
                    'total_substeps': total_substeps,
                    'current_time': sim.current_time
                })
                last_report_time = sim.current_time
        
        # ==============================================
        # Normal exit path: only call sim.close(); do NOT
        # invoke any lower-level SWMM API functions manually.
        # ==============================================
        if sim and not closed:
            print(f"[Subprocess] Closing simulation via normal path")
            sim.close()  # pyswmm internally handles swmm_end + swmm_close and writes metadata correctly
            closed = True
            print(f"[Subprocess] Simulation closed; sending 'closed' signal")
            res_queue.put({'status': 'closed'})
            print(f"[Subprocess] 'closed' signal sent")
    except Exception as e:
        print(f"[Subprocess] Exception: {str(e)}")
        traceback.print_exc()
        if sim and not closed:
            try:
                print(f"[Subprocess] Closing simulation via exception path")
                sim.close()  # Only call sim.close() on the exception path as well
                closed = True
            except Exception as close_err:
                print(f"[Subprocess] Failed to close simulation on exception path: {str(close_err)}")
        res_queue.put({'status': 'error', 'message': str(e), 'traceback': traceback.format_exc()})
    finally:
        if sim and not closed:
            try:
                print(f"[Subprocess] Closing simulation via finally fallback path")
                sim.close()  # Fallback path also only calls sim.close()
            except Exception as e:
                print(f"[Subprocess] Fallback close failed: {str(e)}")
        print(f"[Subprocess] Exiting")



# =========================================================================
# Template — attributes
# =========================================================================
template = ModuleTemplate(
    class_name='PySWMM',
    base_class='Module',
    category='urban_catchment',
)

# — parameters —
template.add_attr('inp_file_path',  'parameters', '',   '-',     'Path to the SWMM INP file (required)')
template.add_attr('routing_step',   'parameters', 300.0,'s',     'Routing time step')
template.add_attr('_sim_end_time',  'parameters', None, '-',     'Simulation end time (None -> default one year)')

# — inputs —
template.add_attr('rainfall', 'inputs', {}, 'mm/h', 'Rainfall intensities {gage_id: value}')
template.add_attr('inflow',   'inputs', {}, 'm³/s', 'External inflows {node_id: value}')

# — outputs —
template.add_attr('total_outflow_volume', 'outputs', 0.0, 'm³',   'Total outfall volume')
template.add_attr('outfall_flow_rate',    'outputs', 0.0, 'm³/s', 'Outfall flow rate')

# — state_vars —
template.add_attr('_cmd_queue',        'state_vars', None,  '-', 'Command queue')
template.add_attr('_res_queue',        'state_vars', None,  '-', 'Result queue')
template.add_attr('_process',          'state_vars', None,  '-', 'Subprocess handle')
template.add_attr('_started',          'state_vars', False, '-', 'Whether the subprocess has started')
template.add_attr('_finished',         'state_vars', False, '-', 'Whether the simulation has finished')
template.add_attr('_valid_gage_ids',   'state_vars', set(), '-', 'Valid rain-gauge IDs')
template.add_attr('_valid_node_ids',   'state_vars', set(), '-', 'Valid node IDs')
template.add_attr('_outfall_ids',      'state_vars', [],    '-', 'Outfall node IDs')
template.add_attr('_results_dir',      'state_vars', None,  '-', 'Results output directory')
template.add_attr('_patched_inp_path', 'state_vars', None,  '-', 'Path to the patched INP file')


# =========================================================================
# Behaviours — initialisation
# =========================================================================
def _parse_inp(self):
    """Parse the INP file; collect valid gage / node / outfall IDs."""
    with open(self.inp_file_path, 'r') as f:
        content = f.read()

    # [RAINGAGES] — gage IDs
    gages_match = re.search(
        r'^\[RAINGAGES].*?(?=^\[|\Z)',
        content, re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    if gages_match:
        for line in gages_match.group(0).split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                continue
            parts = stripped.split()
            if parts:
                self._valid_gage_ids.add(parts[0])

    # [JUNCTIONS] / [OUTFALLS] / [STORAGE] — node IDs
    for section in ['JUNCTIONS', 'OUTFALLS', 'STORAGE']:
        sec_match = re.search(
            rf'^\[{section}].*?(?=^\[|\Z)',
            content, re.MULTILINE | re.DOTALL | re.IGNORECASE,
        )
        if sec_match:
            for line in sec_match.group(0).split('\n'):
                stripped = line.strip()
                if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                    continue
                parts = stripped.split()
                if parts:
                    self._valid_node_ids.add(parts[0])

    # [OUTFALLS] — outfall IDs specifically
    outfall_match = re.search(
        r'^\[OUTFALLS].*?(?=^\[|\Z)',
        content, re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    if outfall_match:
        for line in outfall_match.group(0).split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                continue
            parts = stripped.split()
            if parts:
                self._outfall_ids.append(parts[0])

    if not self._outfall_ids:
        raise ValueError(f'[{self._name}] No outfalls found in the INP file')


# =========================================================================
# Behaviours — running
# =========================================================================
def _send_command(self):
    """Lazy-start the subprocess on first call, then send one 'step'."""
    if not self._started:
        patched_path = self._prepare_patched_inp()
        self._start_subprocess(patched_path)

    if self._finished:
        return

    if self.rainfall:
        invalid = set(self.rainfall.keys()) - self._valid_gage_ids
        if invalid:
            raise KeyError(f'[{self._name}] Invalid rain-gauge ID(s): {sorted(invalid)}')
    if self.inflow:
        invalid = set(self.inflow.keys()) - self._valid_node_ids
        if invalid:
            raise KeyError(f'[{self._name}] Invalid node ID(s): {sorted(invalid)}')

    self._cmd_queue.put({
        'command': 'step',
        'rainfall': self.rainfall or {},
        'inflow': self.inflow or {},
    })


def _receive_result(self):
    """Block until the subprocess replies; update outputs."""
    if self._finished or not self._started:
        return

    result = self._res_queue.get(timeout=120)

    if result['status'] == 'error':
        self._cleanup_subprocess()
        raise RuntimeError(f'[{self._name}] Subprocess error: {result.get("message")}')

    self.outfall_flow_rate    = result.get('outfall_flow', 0.0)
    self.total_outflow_volume = result.get('outfall_volume', 0.0)

    if result.get('end_reached', False):
        self._finished = True
        self._cleanup_subprocess()


# =========================================================================
# Behaviours — auxiliary
# =========================================================================
def _prepare_patched_inp(self):
    """Write a patched INP into results/<timestamp>/ next to the original."""
    with open(self.inp_file_path, 'r') as f:
        content = f.read()

    start_time = self.t
    start_date     = start_time.strftime('%m/%d/%Y')
    start_time_str = start_time.strftime('%H:%M:%S')

    end_time = (self._sim_end_time
                if self._sim_end_time is not None
                else start_time + datetime.timedelta(days=365))
    end_date     = end_time.strftime('%m/%d/%Y')
    end_time_str = end_time.strftime('%H:%M:%S')

    hrs, rem = divmod(int(self.delta_t), 3600)
    mins, secs = divmod(rem, 60)
    report_step_str = f'{hrs:02d}:{mins:02d}:{secs:02d}'

    hrs, rem = divmod(int(self.routing_step), 3600)
    mins, secs = divmod(rem, 60)
    routing_step_str = f'{hrs:02d}:{mins:02d}:{secs:02d}'

    replacements = {
        'START_DATE':        start_date,
        'START_TIME':        start_time_str,
        'END_DATE':          end_date,
        'END_TIME':          end_time_str,
        'ROUTING_STEP':      routing_step_str,
        'REPORT_STEP':       report_step_str,
        'REPORT_START_DATE': start_date,
        'REPORT_START_TIME': start_time_str,
    }

    lines = content.split('\n')
    in_options = False
    new_lines = []
    for line in lines:
        stripped = line.strip().upper()
        if stripped.startswith('[OPTIONS]'):
            in_options = True
            new_lines.append(line)
            continue
        if in_options and stripped.startswith('[') and stripped != '[OPTIONS]':
            in_options = False
        if in_options:
            replaced = False
            for key, value in replacements.items():
                if stripped.startswith(key.upper()):
                    new_lines.append(f'{key:<20} {value}')
                    replaced = True
                    break
            if not replaced:
                new_lines.append(line)
        else:
            new_lines.append(line)

    patched = '\n'.join(new_lines)

    match = re.search(r'^\s*FLOW_UNITS\s+(\S+)', patched,
                      re.MULTILINE | re.IGNORECASE)
    if match and match.group(1).upper() in {'CFS', 'GPM', 'MGD'}:
        raise ValueError(f'[{self._name}] INP uses US customary units; please switch to CMS')

    inp_dir = os.path.dirname(self.inp_file_path)
    self._results_dir = os.path.join(
        inp_dir, 'results', datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    )
    os.makedirs(self._results_dir, exist_ok=True)

    inp_name = os.path.basename(self.inp_file_path).replace('.inp', '_patched.inp')
    self._patched_inp_path = os.path.join(self._results_dir, inp_name)
    with open(self._patched_inp_path, 'w', encoding='utf-8') as f:
        f.write(patched)

    return self._patched_inp_path


def _start_subprocess(self, patched_path):
    import multiprocessing as mp
    self._cmd_queue = mp.Queue()
    self._res_queue = mp.Queue()
    
    from mfwsi.modulelib.urban_catchment.pyswmm.module import _swmm_subprocess_entry

    self._process = mp.Process(
        target=_swmm_subprocess_entry,
        # Argument order must strictly match the function signature;
        # self.routing_step corresponds to the configured sub-step (e.g. 30 s).
        args=(patched_path, self._cmd_queue, self._res_queue,
              self.delta_t, self.routing_step, self._outfall_ids),
        name=f'SWMM-{self._name}'
    )
    self._process.start()
    
    ready = self._res_queue.get(timeout=30)
    if ready.get('status') != 'ready':
        self._process.terminate()
        self._process = None
        err_msg = ready.get('message', 'unknown error')
        err_tb = ready.get('traceback', '')
        raise RuntimeError(f'[{self._name}] Subprocess failed to start: {err_msg}\n{err_tb}')
    
    self._started = True
    self._finished = False


def _cleanup_subprocess(self):
    """Gracefully stop the subprocess (stop -> join -> terminate -> kill)."""
    if self._process is None:
        return

    if self._process.is_alive():
        try:
            self._cmd_queue.put({'command': 'stop'})
        except Exception:
            pass
        self._process.join(timeout=10)
        if self._process.is_alive():
            self._process.terminate()
            self._process.join(timeout=5)
            if self._process.is_alive():
                self._process.kill()
                self._process.join(timeout=2)

    self._process = None
    self._started = False


# =========================================================================
# Register behaviours
# =========================================================================
template.add_behaviours('initialisation_behaviours', [_parse_inp])
template.add_behaviours('running_behaviours',        [_send_command, _receive_result])
template.add_behaviours(
    'auxiliary_behaviours',
    [_prepare_patched_inp, _start_subprocess, _cleanup_subprocess],
)
template.set_behaviour_running_order(['_send_command', '_receive_result'])

# =========================================================================
# Register module-level function (for multiprocessing.spawn)
# =========================================================================
template.add_module_level_function(_swmm_subprocess_entry)

# =========================================================================
# Dependencies
# =========================================================================
template.dep_manager.register('pyswmm',  'pyswmm')
template.dep_manager.register('mp',      'multiprocessing')
template.dep_manager.register('datetime','datetime')
template.dep_manager.register('os',      'os')
template.dep_manager.register('re',      're')

# =========================================================================
# Build
# =========================================================================
print('Building PySWMM...')
PySWMM = ModuleBuilder.build(template)   # is_temp defaults to False; writes to disk

print(f'  class  : {PySWMM}')
print(f'  module : {PySWMM.__module__}')
print(f'  file   : {inspect.getfile(PySWMM)}')