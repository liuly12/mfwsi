from typing import Dict, List, Any, Optional
from collections import defaultdict
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
import json
from core.visualise import TopologyVisualiser, RunningOrderVisualiser
from tqdm import tqdm

class Model:
    """模型整合运行"""

    def __init__(self, name = 'Model'):
        self.name = name

        # 结构设置
        self.nodes: Dict[str, 'Node'] = {}
        self.arcs: Dict[str, 'Arc'] = {}
        
        # 运行顺序设置
        self.nodes_running_order: List[str] = []
        
        # 时间设置
        self.t_start: Optional[float] = None # !!!有个问题!!!时间类型
        self.t_end: Optional[float] = None
        
        # 结果保存
        self.results: Dict[str, Any] = {}
        
        # 混合时间步长管理
        self.hybrid_time_step: Optional[float] = None
        self.node_run_counts: Dict[str, int] = {}

    def add_nodes(self, nodes: List['Node']):
        """添加nodes"""
        for node in nodes:
            if node.name in self.nodes:
                print(f"警告：节点 '{node.name}' 已存在，将被覆盖")
            self.nodes[node.name] = node

    def remove_nodes(self, node_names: List[str]):
        """移除nodes"""
        for node_name in node_names:
            if node_name in self.nodes:
                del self.nodes[node_name]
                # 同时从运行顺序中移除
                if node_name in self.nodes_running_order:
                    self.nodes_running_order.remove(node_name)
            else:
                print(f"警告：节点 '{node_name}' 不存在")

    def add_arcs(self, arcs: List['Arc']):
        """添加arcs"""
        for arc in arcs:
            if arc.name in self.arcs:
                print(f"警告：'{arc.name}' 已存在，将被覆盖")
            self.arcs[arc.name] = arc

    def remove_arcs(self, arc_names: List[str]):
        """移除arcs"""
        for arc_name in arc_names:
            if arc_name in self.arcs:
                del self.arcs[arc_name]
            else:
                print(f"警告：'{arc_name}' 不存在")

    def connect_nodes_arcs(self, draw_topology_graph = True):
        """连接nodes-arcs"""
        # 连接node-arc
        for arc_name, arc in self.arcs.items():
            from_node = self.nodes.get(arc.from_node.name, None)
            if not from_node:
                raise KeyError(f'在连接arcs失败，model不存在Node {from_node}')
            to_node = self.nodes.get(arc.to_node.name, None)
            if not to_node:
                raise KeyError(f'在连接arcs失败，model不存在Node {to_node}')
            
            from_node.add_arcs([arc])
            to_node.add_arcs([arc])
        
        # 绘制node-arc拓扑关系图
        if draw_topology_graph:
            topologyvisualiser = TopologyVisualiser(self.nodes, self.arcs)
            topologyvisualiser.draw_topology_graph()
        
        # 收集未连接的nodes发出警告
        self._check_unconnected_nodes()
        
        # node完成arc注册
        for node in self.nodes.values():
            node.iomanager.register_arcs()

    def set_running_time_range(self, start_time, end_time):
        """设置运行时间范围"""
        # 检查时间格式，如果是str/timstamp转换为datetime，如果是其他形式报错为unrecognised format
        def to_datetime(time_val):
            """统一转换为datetime对象"""
            if isinstance(time_val, datetime):
                return time_val
            elif isinstance(time_val, str):
                # 尝试常见日期时间格式
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", 
                            "%Y-%m-%d", "%Y/%m/%d"):
                    try:
                        return datetime.strptime(time_val, fmt)
                    except ValueError:
                        continue
                raise ValueError(f"无法识别的字符串时间格式: {time_val}")
            elif isinstance(time_val, (int, float)):
                # 时间戳转换
                return datetime.fromtimestamp(time_val)
            else:
                raise TypeError(f"无法识别的时间格式类型: {type(time_val)}")
    
        # 转换输入时间
        start_time = to_datetime(start_time)
        end_time = to_datetime(end_time)
        
        if start_time >= end_time:
            raise ValueError("开始时间必须小于结束时间")
        self.t_start = start_time
        self.t_end = end_time

    def set_nodes_running_order(self, nodes_running_order: List[str], draw_gantt_chart = True):
        """设置nodes运行顺序"""
        # 设置nodes运行顺序
        self.nodes_running_order = nodes_running_order
        
        # 检查设置的运行顺序是否合理
        # (1) 检查nodes是否在self.nodes内存在
        for node_name in nodes_running_order:
            if node_name not in self.nodes:
                raise ValueError(f"节点 '{node_name}' 不存在于模型中")
        
        # (2) 计算混合时间步长，然后计算每个node在混合时间步长内需要运算的次数
        self._calculate_hybrid_time_step()
        
        # 检查次数与nodes_running_order里是否一致
        self._validate_run_counts()
        
        # 如果合理，绘制Gantt-chart
        if draw_gantt_chart:
            timesteps = {node: self.nodes[node].state.delta_t for node in set(nodes_running_order)}
            RunningOrderVisualiser.draw_gantt_chart(self.nodes_running_order, timesteps)

    def run(self):
        """根据运行顺序运行"""
        if not self.nodes_running_order:
            raise ValueError("未设置节点运行顺序")
        
        if self.t_start is None or self.t_end is None:
            raise ValueError("未设置仿真时间范围")
        
        # 初始化每个node.t
        for node in self.nodes.values():
            node.state.t = self.t_start
            if hasattr(node.state, '_update_all_state_t'): # 对于所有ContainerState，不够优雅？
                node.state._update_all_state_t()
        
        # 计算总步数
        total_seconds = (self.t_end - self.t_start).total_seconds()
        total_steps = int(total_seconds / self.hybrid_time_step)
        
        # 按照混合时间步长滚动
        current_time = self.t_start
        hybrid_step_count = 0
        
        with tqdm(total=total_steps, desc="仿真进度", unit="step") as pbar:
            while current_time < self.t_end:
                # 执行一个混合时间步长内的所有运行
                for node_name in self.nodes_running_order:
                    if node_name in self.nodes:
                        node = self.nodes[node_name]
                        node.run_one_timestep()
                
                # 更新时间
                current_time += timedelta(seconds=self.hybrid_time_step)
                hybrid_step_count += 1
                
                # 更新所有节点的时间 - 还是检查所有的node.t == current time？？？
                for node in self.nodes.values():
                    node.state.t = current_time
                    
                # 更新进度条，尾部显示当前仿真时间
                pbar.update(1)
                pbar.set_postfix({
                    'sim_time': str(current_time),
                    'step': hybrid_step_count
                })

        # 最终运行完后，收集每个node._results，整合并输出
        self.save_final_results()
    
    def save_final_results(self):
        """标量 → Parquet，数组/字典 → JSON，两个文件走天下"""
        parquet_records = []
        json_payload = {}
        
        for node_name, node in self.nodes.items():
            for var_str, time_dict in node._results.items():
                # 跳过空字典
                if not time_dict:
                    continue
                
                # 取一个样本判断类型
                sample = next(iter(time_dict.values()))
                
                if isinstance(sample, (np.ndarray, dict, list)):
                    slot = json_payload.setdefault(node_name, {}).setdefault(var_str, {})
                    for dt, val in time_dict.items():
                        key = dt.isoformat()
                        if isinstance(val, np.ndarray):
                            slot[key] = val.tolist()
                        else:
                            slot[key] = val
                else:
                    for dt, val in time_dict.items():
                        parquet_records.append({
                            'node': node_name,
                            'variable': var_str,
                            'time': dt,
                            'value': val,
                        })
        
        # 写 Parquet
        parquet_file = f"simulation_results_{self.name}.parquet"
        if parquet_records:
            pd.DataFrame(parquet_records).to_parquet(parquet_file, index=False)
        
        # 写 JSON
        json_file = f"simulation_results_{self.name}.json"
        if json_payload:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_payload, f, ensure_ascii=False, indent=2)
        # parquet_records = []
        # json_payload = {}  # {node: {variable: {time_iso: value}}}
        
        # for node_name, node in self.nodes.items():
        #     for var_path, time_dict in node._results.items():
        #         var_str = '.'.join(var_path) if isinstance(var_path, tuple) else str(var_path)
                
        #         # 取一个样本判断类型
        #         sample = next(iter(time_dict.values()))
                
        #         if isinstance(sample, (np.ndarray, dict, list)):
        #             # 复杂类型 → JSON
        #             slot = json_payload.setdefault(node_name, {}).setdefault(var_str, {})
        #             for dt, val in time_dict.items():
        #                 key = dt.isoformat()
        #                 if isinstance(val, np.ndarray):
        #                     slot[key] = val.tolist()
        #                 else:
        #                     slot[key] = val
        #         else:
        #             # 标量/字符串 → Parquet
        #             for dt, val in time_dict.items():
        #                 parquet_records.append({
        #                     'node': node_name,
        #                     'variable': var_str,
        #                     'time': dt,
        #                     'value': val,
        #                 })
        
        # # 写 Parquet
        # parquet_file = f"simulation_results_{self.name}.parquet"
        # if parquet_records:
        #     pd.DataFrame(parquet_records).to_parquet(parquet_file, index=False)
        
        # # 写 JSON
        # json_file = f"simulation_results_{self.name}.json"
        # if json_payload:
        #     with open(json_file, 'w', encoding='utf-8') as f:
        #         json.dump(json_payload, f, ensure_ascii=False, indent=2)
        
        # 清内存
        self.results.clear()
        for node in self.nodes.values():
            node._results.clear()

    def load_simulation_results(parquet_file, json_file=None):
        """读取 Parquet + JSON，合并还原完整结果"""
        
        results = {}
        
        # 读 Parquet（标量）
        df = pd.read_parquet(parquet_file)
        for _, row in df.iterrows():
            results.setdefault(row['node'], {}).setdefault(row['variable'], {})[row['time']] = row['value']
        
        # 读 JSON（数组/字典）
        if json_file:
            with open(json_file, 'r', encoding='utf-8') as f:
                complex_data = json.load(f)
            for node, vars_dict in complex_data.items():
                for var, time_dict in vars_dict.items():
                    slot = results.setdefault(node, {}).setdefault(var, {})
                    for time_str, val in time_dict.items():
                        slot[datetime.fromisoformat(time_str)] = (
                            np.array(val) if isinstance(val, list) else val
                        )
        
        return results
    def _check_unconnected_nodes(self):
        """检查未连接的节点"""
        connected_nodes = set()
        
        for arc in self.arcs.values():
            connected_nodes.update(arc.from_node.name)
            connected_nodes.update(arc.to_node.name)
        
        all_nodes = set(self.nodes.keys())
        unconnected_nodes = all_nodes - connected_nodes
        
        if unconnected_nodes:
            print(f"警告：以下节点未连接到任何Arc: {', '.join(unconnected_nodes)}")
    
    def _calculate_hybrid_time_step(self):
        """计算混合时间步长"""
        if not self.nodes:
            return
        
        # 检验所有时间步长可以被相互整除 - 注意判断的时候要考虑时间步长很有可能是小数
        delta_t_values = list(set([node.state.delta_t for node in self.nodes.values()])) # 秒
        # 如果不能，则报错 - 暂时不接受不互相整除的设置
        for i in range(len(delta_t_values)):
            for j in range(i + 1, len(delta_t_values)):
                larger = max(delta_t_values[i], delta_t_values[j])
                smaller = min(delta_t_values[i], delta_t_values[j])
                
                # 检查是否能整除（考虑浮点数精度）
                remainder = larger % smaller if smaller != 0 else 0
                if abs(remainder) > 1e-10:  # 浮点数精度容差
                    raise ValueError(
                        f"时间步长不兼容: {delta_t_values[i]} 和 {delta_t_values[j]} 不能相互整除")

        # 如果能，则混合时间步长 = 最大时间步长
        self.hybrid_time_step = max(delta_t_values)
        
        # 计算每个节点在混合时间步长内需要运行的次数
        for node_name, node in self.nodes.items():
            run_count = int(self.hybrid_time_step / node.state.delta_t)
            self.node_run_counts[node_name] = run_count

    def _validate_run_counts(self):
        """验证运行次数是否匹配"""
        # 验证每一个node的运行次数是否正确
        # 计算每个节点在运行顺序中的出现次数
        actual_counts = defaultdict(int)
        for node_name in self.nodes_running_order:
            actual_counts[node_name] += 1
        
        # 验证实际运行次数是否符合要求
        for node_name in self.node_run_counts:
            required = self.node_run_counts[node_name]
            actual = actual_counts[node_name]
            
            if required != actual:
                # 给出推荐运行顺序
                recommended_order = self._generate_recommended_order()
                raise ValueError(f"节点{node_name}需要运行{required}次，但实际设置了{actual}次, 合格的运行顺序示例: {recommended_order}")

    def _generate_recommended_order(self) -> List[str]:
        """生成推荐运行顺序 - 考虑拓扑依赖关系"""
        # 构建拓扑依赖图
        dependency_graph = self._build_dependency_graph()
        
        # 使用拓扑排序生成运行顺序
        topological_order = self._topological_sort(dependency_graph)
        
        recommended_order = []
        for node_name in topological_order:
            run_count = self.node_run_counts.get(node_name, 0)
            for _ in range(run_count):
                recommended_order.append(node_name)
        
        return recommended_order

    def _build_dependency_graph(self) -> Dict[str, List[str]]:
        """构建节点依赖图"""
        graph = {}
        
        # 基于arc连接关系构建依赖图
        for arc in self.arcs.values():
            from_node = arc.from_node.name
            to_node = arc.to_node.name
            if to_node not in graph:
                graph[to_node] = []
            if from_node not in graph:
                graph[from_node] = []
            if to_node not in graph[from_node]:
                graph[from_node].append(to_node)
        
        return graph

    def _topological_sort(self, graph: Dict[str, List[str]]) -> List[str]:
        """拓扑排序"""
        visited = set()
        temp_visited = set()
        result = []
        
        def visit(node):
            if node in temp_visited:
                raise ValueError(f"检测到循环依赖，包含节点: {node}")
            
            if node not in visited:
                temp_visited.add(node)
                for neighbor in graph.get(node, []):
                    visit(neighbor)
                temp_visited.remove(node)
                visited.add(node)
                result.append(node)
        
        for node in graph:
            if node not in visited:
                visit(node)
        
        return result
    