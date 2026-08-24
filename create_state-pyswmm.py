# -*- coding: utf-8 -*-
"""
Created on Tue Jun  2 10:46:50 2026

@author: leyan

PySWMM_Module - 每个实例在独立子进程中运行 SWMM
"""

from core.templates import StateTemplate
from core.factory import StateBuilder

# ====================================================================
# 模块级函数：子进程入口（Windows spawn 需要）
# ====================================================================
def _swmm_subprocess_entry(module_file, patched_path, cmd_queue, res_queue,
                            start_time, delta_t, routing_step, outfall_ids):
    """在子进程中运行 SWMM 引擎"""
    import sys
    import os
    import importlib.util
    
    # 手动导入 pyswmm_module，确保子进程能找到
    spec = importlib.util.spec_from_file_location("pyswmm_module", module_file)
    module = importlib.util.module_from_spec(spec)
    sys.modules["pyswmm_module"] = module
    spec.loader.exec_module(module)
    
    import pyswmm
    import datetime as dt
    import os
    import shutil
    
    sim = None
    results_dir = os.path.dirname(patched_path)
    try:
        if pyswmm.simulation._sim_state_instance.sim_is_instantiated:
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
            
            elif cmd['command'] == 'step':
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
                
                # 循环结束后打印
                print(f"  [SubProcess] 步完成: time={sim.current_time}, substeps={substeps}, step_error={step_error}", flush=True)
                
                total_substeps += substeps
                end_reached = step_error or sim.current_time >= sim.end_time
                
                if end_reached:
                    sim_ended = True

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
        
        if sim:
            sim.close()
            print(f"  [SubProcess] 引擎正常关闭，总子步: {total_substeps}")
    
    except Exception as e:
        import traceback
        print(f"  [SubProcess] 引擎异常: {e}")
        if sim:
            try:
                sim.close()
            except Exception as close_e:
                print(f"  [SubProcess] 关闭引擎失败: {close_e}")
        res_queue.put({'status': 'error', 'message': str(e), 'traceback': traceback.format_exc()})
    finally:
        # if results_dir and os.path.exists(results_dir):
        #     try:
        #         shutil.rmtree(results_dir)
        #     except Exception as rm_e:
        #         print(f"  [SubProcess] 清理结果目录失败: {rm_e}")
        pass


# ====================================================================
# PySWMM_Module StateTemplate 定义
# ====================================================================
statetemplate = StateTemplate(class_name='PySWMM_Module', base_class='State')

# ★ 注册模块级函数
statetemplate.add_module_level_function(_swmm_subprocess_entry)

# ===== 参数 =====
statetemplate.add_attr(
    attr_name='inp_file_path', attr_type='parameters',
    attr_value='', attr_unit='-', attr_doc='INP 文件路径'
)
statetemplate.add_attr(
    attr_name='routing_step', attr_type='parameters',
    attr_value=300.0, attr_unit='s', attr_doc='路由步长'
)
statetemplate.add_attr(
    attr_name='_sim_end_time', attr_type='parameters',
    attr_value=None, attr_unit='-', attr_doc='模拟结束时间'
)

# ===== Inputs =====
statetemplate.add_attr(
    attr_name='rainfall', attr_type='inputs',
    attr_value={}, attr_unit='mm/h', attr_doc='降雨 {gage_id: value}'
)
statetemplate.add_attr(
    attr_name='inflow', attr_type='inputs',
    attr_value={}, attr_unit='m³/s', attr_doc='入流 {node_id: value}'
)

# ===== Outputs =====
statetemplate.add_attr(
    attr_name='total_outflow_volume', attr_type='outputs',
    attr_value=0.0, attr_unit='m³', attr_doc='出水体积'
)
statetemplate.add_attr(
    attr_name='outfall_flow_rate', attr_type='outputs',
    attr_value=0.0, attr_unit='L/s', attr_doc='出水流量'
)

# ===== 内部状态 =====
statetemplate.add_attr(
    attr_name='_cmd_queue', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='命令队列'
)
statetemplate.add_attr(
    attr_name='_res_queue', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='结果队列'
)
statetemplate.add_attr(
    attr_name='_process', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='子进程'
)
statetemplate.add_attr(
    attr_name='_started', attr_type='states',
    attr_value=False, attr_unit='-', attr_doc='是否启动'
)
statetemplate.add_attr(
    attr_name='_finished', attr_type='states',
    attr_value=False, attr_unit='-', attr_doc='是否完成'
)
statetemplate.add_attr(
    attr_name='_valid_gage_ids', attr_type='states',
    attr_value=set(), attr_unit='-', attr_doc='有效雨量计ID'
)
statetemplate.add_attr(
    attr_name='_valid_node_ids', attr_type='states',
    attr_value=set(), attr_unit='-', attr_doc='有效节点ID'
)
statetemplate.add_attr(
    attr_name='_outfall_ids', attr_type='states',
    attr_value=[], attr_unit='-', attr_doc='出水口ID'
)
statetemplate.add_attr(
    attr_name='_results_dir', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='结果目录'
)
statetemplate.add_attr(
    attr_name='_patched_inp_path', attr_type='states',
    attr_value=None, attr_unit='-', attr_doc='patched INP 路径'
)

# ====================================================================
# 解析 INP
# ====================================================================
def _parse_inp(self):
    with open(self.inp_file_path, 'r') as f:
        content = f.read()
    
    gages_match = re.search(r'^\[RAINGAGES].*?(?=^\[|\Z)', content, re.MULTILINE | re.DOTALL | re.IGNORECASE)
    if gages_match:
        for line in gages_match.group(0).split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                continue
            parts = stripped.split()
            if parts:
                self._valid_gage_ids.add(parts[0])
    
    for section in ['JUNCTIONS', 'OUTFALLS', 'STORAGE']:
        sec_match = re.search(rf'^\[{section}].*?(?=^\[|\Z)', content, re.MULTILINE | re.DOTALL | re.IGNORECASE)
        if sec_match:
            for line in sec_match.group(0).split('\n'):
                stripped = line.strip()
                if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                    continue
                parts = stripped.split()
                if parts:
                    self._valid_node_ids.add(parts[0])
    
    outfall_match = re.search(r'^\[OUTFALLS].*?(?=^\[|\Z)', content, re.MULTILINE | re.DOTALL | re.IGNORECASE)
    if outfall_match:
        for line in outfall_match.group(0).split('\n'):
            stripped = line.strip()
            if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                continue
            parts = stripped.split()
            if parts:
                self._outfall_ids.append(parts[0])
    
    if not self._outfall_ids:
        raise ValueError(f"[{self._name}] INP 中未找到出水口")


# ====================================================================
# 准备 patched INP
# ====================================================================
def _prepare_patched_inp(self):
    with open(self.inp_file_path, 'r') as f:
        content = f.read()
    
    start_time = self.t
    start_date = start_time.strftime("%m/%d/%Y")
    start_time_str = start_time.strftime("%H:%M:%S")
    
    if self._sim_end_time is None:
        end_time = start_time + datetime.timedelta(days=365)
    else:
        end_time = self._sim_end_time
    
    end_date = end_time.strftime("%m/%d/%Y")
    end_time_str = end_time.strftime("%H:%M:%S")
    
    hrs, rem = divmod(int(self.delta_t), 3600)
    mins, secs = divmod(rem, 60)
    report_step_str = f"{hrs:02d}:{mins:02d}:{secs:02d}"
    
    hrs, rem = divmod(int(self.routing_step), 3600)
    mins, secs = divmod(rem, 60)
    routing_step_str = f"{hrs:02d}:{mins:02d}:{secs:02d}"
    
    replacements = {
        'START_DATE': start_date, 'START_TIME': start_time_str,
        'END_DATE': end_date, 'END_TIME': end_time_str,
        'ROUTING_STEP': routing_step_str, 'REPORT_STEP': report_step_str,
        'REPORT_START_DATE': start_date, 'REPORT_START_TIME': start_time_str,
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
    
    match = re.search(r'^\s*FLOW_UNITS\s+(\S+)', patched, re.MULTILINE | re.IGNORECASE)
    if match and match.group(1).upper() in {'CFS', 'GPM', 'MGD'}:
        raise ValueError(f"[{self._name}] INP 使用了美制单位，请改为 CMS")
    
    # 在 INP 同级目录下建 results/ 子文件夹
    inp_dir = os.path.dirname(self.inp_file_path)
    self._results_dir = os.path.join(inp_dir, 'results', datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
    os.makedirs(self._results_dir, exist_ok=True)
    
    inp_name = os.path.basename(self.inp_file_path).replace('.inp', '_patched.inp')
    self._patched_inp_path = os.path.join(self._results_dir, inp_name)
    with open(self._patched_inp_path, 'w', encoding='utf-8') as f:
        f.write(patched)
    
    return self._patched_inp_path


# ====================================================================
# 启动子进程
# ====================================================================
def _start_subprocess(self, patched_path):
    self._cmd_queue = mp.Queue()
    self._res_queue = mp.Queue()
    
    self._process = mp.Process(
        target=_swmm_subprocess_entry,
        args=(__file__, patched_path, self._cmd_queue, self._res_queue,
              self.t, self.delta_t, self.routing_step, self._outfall_ids),
        name=f"SWMM-{self._name}"
    )
    self._process.start()
    
    ready = self._res_queue.get(timeout=60)
    if ready.get('status') != 'ready':
        self._process.terminate()
        self._process = None
        raise RuntimeError(f"[{self._name}] 子进程启动失败: {ready}")
    
    self._started = True
    self._finished = False


# ====================================================================
# run_behaviours
# ====================================================================
def _send_command(self):
    # 惰性初始化
    if not self._started:
        # self._parse_inp()
        patched_path = self._prepare_patched_inp()
        self._start_subprocess(patched_path)
    
    if self._finished:
        return
    
    if self.rainfall:
        invalid = set(self.rainfall.keys()) - self._valid_gage_ids
        if invalid:
            raise KeyError(f"[{self._name}] 无效雨量计ID: {sorted(invalid)}")
    if self.inflow:
        invalid = set(self.inflow.keys()) - self._valid_node_ids
        if invalid:
            raise KeyError(f"[{self._name}] 无效节点ID: {sorted(invalid)}")
    
    self._cmd_queue.put({
        'command': 'step',
        'rainfall': self.rainfall or {},
        'inflow': self.inflow or {}
    })
    print(f"  📤 [{self._name}] 发送 step 命令, rainfall={self.rainfall}, inflow={self.inflow}")


def _receive_result(self):
    if self._finished or not self._started:
        return
    
    result = self._res_queue.get(timeout=120)
    print(f"  📥 [{self._name}] 收到结果: status={result.get('status')}, flow={result.get('outfall_flow')}")

    if result['status'] == 'error':
        self._cleanup_subprocess()
        raise RuntimeError(f"[{self._name}] 子进程错误: {result.get('message')}")
    
    self.outfall_flow_rate = result.get('outfall_flow', 0.0)
    self.total_outflow_volume = result.get('outfall_volume', 0.0)
    print(f"  📥 [{self._name}] 赋值后: outfall_flow_rate={self.outfall_flow_rate}, total_outflow_volume={self.total_outflow_volume}")

    if result.get('end_reached', False):
        self._finished = True
        self._cleanup_subprocess()
        print(f"  🏁 [{self._name}] 模拟完成")
    
# ====================================================================
# 清理
# ====================================================================
def _cleanup_subprocess(self):
    if self._process is not None:
        if self._process.is_alive():
            try:
                self._cmd_queue.put({'command': 'stop'})
            except Exception as e:
                print(f"  ⚠️ [{self._name}] 发送停止命令失败: {e}")
            self._process.join(timeout=10)
            if self._process.is_alive():
                print(f"  ⚠️ [{self._name}] 子进程未响应，强制终止")
                self._process.terminate()
                self._process.join(timeout=5)
                if self._process.is_alive():
                    print(f"  ⚠️ [{self._name}] 强制终止失败，强制杀死")
                    self._process.kill()
                    self._process.join(timeout=2)
        self._process = None
        self._started = False


# ====================================================================
# 注册行为
# ====================================================================
statetemplate.add_behaviours(
    behaviour_type='initialise_behaviours',
    behaviours=[_parse_inp]
)
statetemplate.add_behaviours(
    behaviour_type='run_behaviours',
    behaviours=[_send_command, _receive_result]
)
statetemplate.add_behaviours(
    behaviour_type='auxiliary_behaviours',
    behaviours=[_prepare_patched_inp, _start_subprocess, _cleanup_subprocess]
)

statetemplate.dep_manager.register('pyswmm', 'pyswmm')
statetemplate.dep_manager.register('mp', 'multiprocessing')
statetemplate.dep_manager.register('datetime', 'datetime')
statetemplate.dep_manager.register('os', 'os')
statetemplate.dep_manager.register('re', 're')
statetemplate.dep_manager.register('tempfile', 'tempfile')
statetemplate.dep_manager.register('shutil', 'shutil')

PySWMM_Module = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(PySWMM_Module)
StateBuilder.clean_dynamic_module('PySWMM_Module')