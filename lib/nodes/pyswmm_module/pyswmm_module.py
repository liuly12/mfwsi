import core.utilities as utilities
import core.constants as constants
from core.state import State as State
import pyswmm as pyswmm
import numpy as np
import datetime as datetime
import os as os
import re as re

class PySWMM_Module(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['rainfall', 'inflow'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['total_outflow_volume', 'flooding_volume', 'system_inflow_volume'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['_swmm_sim', '_prev_outfall_cumulative', '_outfall_ids', '_swmm_initialized', '_last_report_time', '_swmm_accum_steps', '_valid_gage_ids', '_valid_node_ids', '_valid_subcatch_ids'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['inp_file_path', 'routing_step', '_sim_start_t'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        self.rainfall = kwargs.get("rainfall", {})

        self.inflow = kwargs.get("inflow", {})

        # NEW OUTPUTS ATTRIBUTES
        self.total_outflow_volume = kwargs.get("total_outflow_volume", 0.0)

        self.flooding_volume = kwargs.get("flooding_volume", 0.0)

        self.system_inflow_volume = kwargs.get("system_inflow_volume", 0.0)

        # NEW STATES ATTRIBUTES
        self._swmm_sim = kwargs.get("_swmm_sim")

        self._prev_outfall_cumulative = kwargs.get("_prev_outfall_cumulative", 0.0)

        self._outfall_ids = kwargs.get("_outfall_ids")

        self._swmm_initialized = kwargs.get("_swmm_initialized", False)

        self._last_report_time = kwargs.get("_last_report_time", False)

        self._swmm_accum_steps = kwargs.get("_swmm_accum_steps", 0)

        self._valid_gage_ids = kwargs.get("_valid_gage_ids", set())

        self._valid_node_ids = kwargs.get("_valid_node_ids", set())

        self._valid_subcatch_ids = kwargs.get("_valid_subcatch_ids", set())

        # NEW PARAMETERS ATTRIBUTES
        self.inp_file_path = kwargs.get("inp_file_path", '')

        self.routing_step = kwargs.get("routing_step", 0.0)

        self._sim_start_t = kwargs.get("_sim_start_t", 0)

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['swmm_step'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['patch_inp_file', '_prepare_patched_inp', '_build_swmm_model', '_compute_outfall', '_inject_rainfall', '_inject_inflow'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def swmm_step(self):
        """
        推进一个报告间隔，然后读取并更新所有 outputs。
        首次调用时惰性构建 SWMM 引擎。
        内部使用 sim.current_time 精确控制报告频率，不再依赖固定步数。
        """
        end_time_reached = False
        
        # ---- 惰性构建 ----
        if not self._swmm_initialized:
            self._build_swmm_model()
            # 记录本次调用的起始报告时间
            self._sim_start_t = self._swmm_sim.current_time
            self._last_report_time = self._swmm_sim.current_time
    
        # ---- 注入外部驱动 ----
        self._inject_rainfall()
        self._inject_inflow()
        
        # ---- 推进子步，直到到达下一个报告时间点 ----
        next_report_time = min(self._swmm_sim.end_time, self._last_report_time + datetime.timedelta(seconds=self.delta_t))
    
        while self._swmm_sim.current_time < next_report_time:
            time_code = self._swmm_sim._model.swmm_step()
            
            self._swmm_accum_steps += 1
    
            if time_code < 0:
                end_time_reached = True
                print(f"PySWMM {self._name}异常中断：模拟结束于 {self._swmm_sim.current_time.strftime('%H:%M:%S')}，退出码: {time_code}")
                break
        
        # ==== 每完成一个报告步，打印一次 ====
        elapsed_hours = (self._swmm_sim.current_time - self._sim_start_t).total_seconds() / 3600
        print(f"  [Report] 引擎时间: {self._swmm_sim.current_time.strftime('%H:%M:%S')}  |  "
              f"已运行: {elapsed_hours:.2f} h  |  累计子步: {self._swmm_accum_steps}")
    
        self._last_report_time = self._swmm_sim.current_time   # 更新报告基准时间
        self._compute_outfall()
        
        # ---- 正常结束判断（你发现漏洞的地方）----
        
        if end_time_reached or self._swmm_sim.current_time >= self._swmm_sim.end_time:
            self._swmm_sim.close()
            print(f'pyswmm 关闭')
            pyswmm.simulation._sim_state_instance.sim_is_instantiated = False
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def patch_inp_file(
        self,
        routing_step: str = None,
        report_step: str = None,
        start_date: str = None,
        start_time: str = None,
        end_date: str = None,
        end_time: str = None,
    ) -> str:
        """
        读取 .inp 文件，修改 [OPTIONS] 中的时间参数，返回修改后的字符串。
        不修改原文件。只替换显式传入的字段，其余保持原样。
    
        Parameters
        ----------
        routing_step : str, optional
            路由步长，如 '00:01:00'（HH:MM:SS）
        report_step : str, optional
            报告步长，如 '00:01:00'
        start_date : str, optional
            模拟开始日期，如 '01/01/2023'
        start_time : str, optional
            模拟开始时间，如 '00:00:00'
        end_date : str, optional
            模拟结束日期，如 '12/31/2123'
        end_time : str, optional
            模拟结束时间，如 '23:59:59'
    
        Returns
        -------
        str
            修改后的 .inp 内容
        """
        with open(self.inp_file_path, 'r') as f:
            content = f.read()
    
        lines = content.split('\n')
        in_options = False
        new_lines = []
    
        for line in lines:
            stripped = line.strip().upper()
    
            # 进入 [OPTIONS] 段落
            if stripped.startswith('[OPTIONS]'):
                in_options = True
                new_lines.append(line)
                continue
    
            # 离开 [OPTIONS] 段落
            if in_options and stripped.startswith('[') and stripped != '[OPTIONS]':
                in_options = False
    
            if in_options:
                if routing_step is not None and stripped.startswith('ROUTING_STEP'):
                    new_lines.append(f'ROUTING_STEP         {routing_step}')
                    continue
                if report_step is not None and stripped.startswith('REPORT_STEP'):
                    new_lines.append(f'REPORT_STEP          {report_step}')
                    continue
                if start_date is not None and stripped.startswith('START_DATE'):
                    new_lines.append(f'START_DATE           {start_date}')
                    continue
                if start_time is not None and stripped.startswith('START_TIME'):
                    new_lines.append(f'START_TIME           {start_time}')
                    continue
                if end_date is not None and stripped.startswith('END_DATE'):
                    new_lines.append(f'END_DATE             {end_date}')
                    continue
                if end_time is not None and stripped.startswith('END_TIME'):
                    new_lines.append(f'END_TIME             {end_time}')
                    continue
                if start_date is not None and stripped.startswith('REPORT_START_DATE'):
                    new_lines.append(f'REPORT_START_DATE    {start_date}')
                    continue
                if start_time is not None and stripped.startswith('REPORT_START_TIME'):
                    new_lines.append(f'REPORT_START_TIME    {start_time}')
                    continue
    
            new_lines.append(line)
    
        return '\n'.join(new_lines)
    
    def _prepare_patched_inp(self, patched: str):
        """在 INP 同级目录下建 results/ 子文件夹，写入 patched INP。"""
    
        # ---- 1. 确定结果文件夹路径 ----
        inp_dir = os.path.dirname(self.inp_file_path)
        self._results_dir = os.path.join(inp_dir, 'results', datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
        os.makedirs(self._results_dir, exist_ok=True)
    
        # ---- 2. 写入 patched INP ----
        inp_name = os.path.basename(self.inp_file_path).replace('.inp', '_patched.inp')
        self._patched_inp_path = os.path.join(self._results_dir, inp_name)
        with open(self._patched_inp_path, 'w', encoding='utf-8') as f:
            f.write(patched)
    
        return self._patched_inp_path
    
    def _build_swmm_model(self):
        """
        加载 .inp 文件并启动 SWMM 模拟。
    
        此时 self.t（datetime）已被 Model 赋予正确的模拟起始时间。
        end_time 造一个"保底值"（t + 100年），确保 SWMM 引擎不会提前终止。
        真实停止由 Model 的 while current_time < t_end 循环控制。
        """
        # 0. 清理残留的 SWMM 引擎状态
        # ============================================
        if pyswmm.simulation._sim_state_instance.sim_is_instantiated:
            print("⚠️ 检测到残留的 SWMM 会话，正在清理...")
            pyswmm.simulation._sim_state_instance.sim_is_instantiated = False
            
        if self._swmm_initialized and self._swmm_sim is not None:
            return
    
        # ---- 1. 把 self.t（datetime）转化为 INP 格式 ----
        start_date = self.t.strftime("%m/%d/%Y")
        start_time = self.t.strftime("%H:%M:%S")
    
        # ---- 2. 把 self.delta_t（秒）转化为 INP 格式（HH:MM:SS）----
        hrs, rem = divmod(int(self.delta_t), 3600)
        mins, secs = divmod(rem, 60)
        report_step_str = f"{hrs:02d}:{mins:02d}:{secs:02d}"
        
        hrs, rem = divmod(int(self.routing_step), 3600)
        mins, secs = divmod(rem, 60)
        routing_step_str = f"{hrs:02d}:{mins:02d}:{secs:02d}"
    
        # # ---- 3. end_time：自造保底值（t + 100 年）----
        # far_future = self.t + timedelta(days=365 * 100)
        # end_date = far_future.strftime("%m/%d/%Y")
        # end_time = far_future.strftime("%H:%M:%S")
    
        # ---- 4. Patch INP ----
        patched = self.patch_inp_file(
            routing_step=routing_step_str,
            report_step=report_step_str,
            start_date=start_date,
            start_time=start_time,
            # end_date=end_date,
            # end_time=end_time,
        )
        patched_path = self._prepare_patched_inp(patched)
        
        # ---- 5. 创建 Simulation 并启动 ----
        self._swmm_sim = pyswmm.Simulation(patched_path)
        self._swmm_sim.start()
    
        # ---- 5.1 单位系统校验（从 patched INP 字符串里解析）----
        match = re.search(r'^\s*FLOW_UNITS\s+(\S+)', patched, re.MULTILINE | re.IGNORECASE)
        if match:
            flow_units = match.group(1).upper()
            if flow_units in {'CFS', 'GPM', 'MGD'}:
                raise ValueError(
                    f"INP 模型使用了美制流量单位 {flow_units}，但本框架要求公制单位。\n"
                    "框架输入约定：rainfall=mm/h, inflow=m³/s, evaporation=mm/day\n"
                    "请将 INP 文件 [OPTIONS] 段的 FLOW_UNITS 改为 CMS 等公制单位。"
                )
        else:
            # 没写 FLOW_UNITS 默认是 CFS，也拒绝
            raise ValueError(
                "INP 文件未显式指定 FLOW_UNITS（默认 CFS 美制），请添加 FLOW_UNITS 并设为公制（如 CMS）。"
            )
    
        # ---- 6. 从 patched INP 中提取 ID ----
        # ---- 6.1 雨量计 ----
        self._valid_gage_ids = set()
        gages_match = re.search(
            r'^\[RAINGAGES].*?(?=^\[|\Z)',   # ← \[ 和 $ 才是字面量方括号，段名要跟 INP 里一致
            patched,
            re.MULTILINE | re.DOTALL | re.IGNORECASE
        )
        if gages_match:
            for line in gages_match.group(0).split('\n'):
                stripped = line.strip()
                if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                    continue
                parts = stripped.split()
                if parts:
                    self._valid_gage_ids.add(parts[0])    # parts = '1'
    
        # ---- 6.2 节点（先全捞进来，再分 junction / outfall）----
        self._valid_node_ids = set()
        nodes_match = re.search(
            r'^\[JUNCTIONS].*?(?=^\[|\Z)',   # ← \[ 和 $ 才是方括号
            patched,
            re.MULTILINE | re.DOTALL | re.IGNORECASE
        )
        if nodes_match:
            for line in nodes_match.group(0).split('\n'):
                stripped = line.strip()
                if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                    continue
                parts = stripped.split()
                if parts:
                    self._valid_node_ids.add(parts[0])
        
        # 还要捞 OUTFALLS 和 STORAGE 节点
        for section in ['OUTFALLS', 'STORAGE']:
            sec_match = re.search(
                rf'^\[{section}].*?(?=^\[|\Z)',   # ← 同样修正
                patched,
                re.MULTILINE | re.DOTALL | re.IGNORECASE
            )
            if sec_match:
                for line in sec_match.group(0).split('\n'):
                    stripped = line.strip()
                    if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                        continue
                    parts = stripped.split()
                    if parts:
                        self._valid_node_ids.add(parts[0])
        
        # 区分 junction (type=0) 和 outfall (type=1)
        self._valid_junction_ids = set()
        self._outfall_ids = []
        
        for node in pyswmm.Nodes(self._swmm_sim):
            if node.nodeid not in self._valid_node_ids:
                continue
            if node.is_outfall():
                self._outfall_ids.append(node.nodeid)
            else:
                self._valid_junction_ids.add(node.nodeid)
        
        # ---- 6.3 子汇水区 ----
        self._valid_subcatch_ids = set()
        subcatch_match = re.search(
            r'^\[SUBCATCHMENTS].*?(?=^\[|\Z)',   # ← 同样修正
            patched,
            re.MULTILINE | re.DOTALL | re.IGNORECASE
        )
        if subcatch_match:
            for line in subcatch_match.group(0).split('\n'):
                stripped = line.strip()
                if not stripped or stripped.startswith('[') or stripped.startswith(';'):
                    continue
                parts = stripped.split()
                if parts:
                    self._valid_subcatch_ids.add(parts[0])
        
        # ---- 7. 从引擎获取实际步长 ----
        if self.routing_step <= 0:
            self.routing_step = 1  # 防止除零
    
        # ---- 8. 重置 ----
        self._prev_outfall_cumulative = 0.0
        self._swmm_initialized = True
    
    def _compute_outfall(self):
        """根据当前 SWMM 引擎状态，计算并写入 outputs。"""
        try:
            nodes = pyswmm.Nodes(self._swmm_sim)
        except Exception:
            return
    
        # ===== 0. 本步长清零 =====
        self.total_outflow_volume = 0.0
    
        # ===== 1. 遍历出水口 =====
        current_outfall_rate = 0.0 # [l/s]
    
        for oid in (self._outfall_ids or []):
            for node in nodes:
                if node.nodeid == oid:
                    current_outfall_rate += node.total_inflow
                    break
    
        # 核心修复：速率 × 步长 = 体积
        self.total_outflow_volume = current_outfall_rate * self.delta_t  # L/s × s = L
    
    def _inject_rainfall(self):
        """把 self.rainfall 字典逐雨量计注入 SWMM。
        
        先校验 gage_id 是否在 INP 中存在，不存在则抛出 KeyError。
        空字典则跳过。
        """
        if not self.rainfall or self._swmm_sim is None:
            return
    
        invalid = set(self.rainfall.keys()) - self._valid_gage_ids
        if invalid:
            raise KeyError(
                f"rainfall 中包含未在 INP 中定义的雨量计 ID: {sorted(invalid)}。"
                f"有效 ID 列表: {sorted(self._valid_gage_ids)}"
            )
    
        for gage_id, val in self.rainfall.items():
            self._swmm_sim._model.setGagePrecip(str(gage_id), float(val))
    
    def _inject_inflow(self):
        """把 self.inflow 字典逐节点注入 SWMM。
    
        先校验 node_id 是否在 INP 中存在，不存在则抛出 KeyError。
        空字典则跳过；value <= 0 的条目也跳过（无意义注入）。
        """
        if not self.inflow or self._swmm_sim is None:
            return
    
        invalid = set(self.inflow.keys()) - self._valid_node_ids
        if invalid:
            raise KeyError(
                f"inflow 中包含未在 INP 中定义的节点 ID: {sorted(invalid)}。"
                f"有效节点 ID 列表: {sorted(self._valid_node_ids)}"
            )
    
        for node_id, val in self.inflow.items():
            if float(val) <= 0:
                continue
            self._swmm_sim._model.setNodeInflow(str(node_id), float(val))
    