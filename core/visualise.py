import networkx as nx
import matplotlib.pyplot as plt
import math
from matplotlib.patches import FancyArrowPatch
from typing import Dict, Any, Tuple, List

class TopologyVisualiser:
    """基于真实坐标的节点-弧拓扑关系可视化器"""
    
    # 视觉样式常量
    NODE_RADIUS = 0.3
    NODE_COLOR = 'lightblue'
    NODE_EDGE = 'darkblue'
    ARROW_COLOR = 'green'
    ARROW_WIDTH = 1.5
    ARROW_OFFSET = 0.2  # 箭头错开距离
    
    def __init__(self, nodes: Dict[str, Any], arcs: Dict[str, Any]):
        """
        初始化可视化器
        
        Args:
            nodes: 节点字典，键为节点名称，节点对象需有x,y属性
            arcs: 弧字典，键为弧名称，值需包含from_node和to_node属性
        """
        self.nodes = nodes
        self.arcs = arcs
        self._arc_pairs = {}  # 存储节点对之间的弧列表
    
    def draw_topology_graph(self):
        """绘制基于真实坐标的拓扑关系图"""
        # 创建图形和坐标轴
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # 绘制节点
        self._draw_nodes(ax)
        
        # 分析弧连接关系
        self._analyze_arc_connections()
        
        # 绘制弧（箭头）
        self._draw_arcs(ax)
        
        # 设置坐标轴范围
        self._set_axis_limits(ax)
        
        plt.title("节点-弧拓扑关系图（基于真实坐标）", fontsize=16, pad=20)
        plt.axis('off')
        plt.tight_layout()
        plt.show()
    
    def _draw_nodes(self, ax):
        """绘制所有节点"""
        for node_name, node in self.nodes.items():
            # 检查节点是否有坐标属性
            if not hasattr(node, 'x') or not hasattr(node, 'y'):
                print(f"警告: 节点 {node_name} 缺少坐标属性，使用默认坐标(0,0)")
                x, y = 0, 0
            else:
                x, y = node.x, node.y
            
            # 绘制节点圆形
            circle = plt.Circle((x, y), self.NODE_RADIUS, 
                              facecolor=self.NODE_COLOR, 
                              edgecolor=self.NODE_EDGE, 
                              linewidth=2, zorder=3)
            ax.add_patch(circle)
            
            # 添加节点标签
            ax.text(x, y, node_name, 
                   ha='center', va='center', 
                   fontsize=10, fontweight='bold', zorder=4)
    
    def _analyze_arc_connections(self):
        """分析弧连接关系，统计节点对之间的弧"""
        self._arc_pairs = {}
        
        for arc_name, arc in self.arcs.items():
            if not hasattr(arc, 'from_node') or not hasattr(arc, 'to_node'):
                print(f"警告: 弧 {arc_name} 缺少from_node或to_node属性")
                continue
            
            # 获取起始和结束节点名称
            from_name = self._get_node_name(arc.from_node)
            to_name = self._get_node_name(arc.to_node)
            
            if not from_name or not to_name:
                continue
            
            # 创建节点对键
            pair_key = (from_name, to_name)
            
            # 统计该节点对上的弧
            if pair_key not in self._arc_pairs:
                self._arc_pairs[pair_key] = []
            self._arc_pairs[pair_key].append(arc_name)
    
    def _get_node_name(self, node_obj) -> str:
        """安全获取节点名称"""
        if not node_obj:
            return None
        
        if hasattr(node_obj, 'name'):
            return node_obj.name
        elif isinstance(node_obj, str):
            return node_obj
        else:
            return str(node_obj)
    
    def _draw_arcs(self, ax):
        """绘制所有弧（箭头）"""
        for (from_name, to_name), arc_names in self._arc_pairs.items():
            # 获取节点坐标
            if from_name not in self.nodes or to_name not in self.nodes:
                continue
            
            from_node = self.nodes[from_name]
            to_node = self.nodes[to_name]
            
            # 检查坐标属性
            if not hasattr(from_node, 'x') or not hasattr(from_node, 'y') or \
               not hasattr(to_node, 'x') or not hasattr(to_node, 'y'):
                continue
            
            start_x, start_y = from_node.x, from_node.y
            end_x, end_y = to_node.x, to_node.y
            
            # 计算方向向量
            dx = end_x - start_x
            dy = end_y - start_y
            distance = math.sqrt(dx*dx + dy*dy)
            
            if distance == 0:
                continue
            
            # 归一化方向向量
            dx_unit = dx / distance
            dy_unit = dy / distance
            
            # 计算垂直方向（用于错开箭头）
            perp_dx = -dy_unit
            perp_dy = dx_unit
            
            # 计算起点和终点的偏移（从节点边缘开始/结束）
            start_x += dx_unit * self.NODE_RADIUS
            start_y += dy_unit * self.NODE_RADIUS
            end_x -= dx_unit * self.NODE_RADIUS
            end_y -= dy_unit * self.NODE_RADIUS
            
            # 绘制该节点对上的所有弧
            arc_count = len(arc_names)
            
            for i, arc_name in enumerate(arc_names):
                # 计算箭头偏移（使多个箭头错开）
                if arc_count > 1:
                    # 多个箭头时错开排列
                    offset = (i - (arc_count - 1) / 2) * self.ARROW_OFFSET
                else:
                    # 单个箭头时不偏移
                    offset = 0
                
                # 计算偏移后的起点和终点
                offset_start_x = start_x + perp_dx * offset
                offset_start_y = start_y + perp_dy * offset
                offset_end_x = end_x + perp_dx * offset
                offset_end_y = end_y + perp_dy * offset
                
                # 绘制箭头
                arrow = FancyArrowPatch(
                    (offset_start_x, offset_start_y), 
                    (offset_end_x, offset_end_y),
                    arrowstyle='->',
                    color=self.ARROW_COLOR,
                    linewidth=self.ARROW_WIDTH,
                    mutation_scale=20,
                    zorder=2,
                    alpha=0.8
                )
                ax.add_patch(arrow)
                
                # 在箭头中间添加弧名称（可选，根据需求）
                # mid_x = (offset_start_x + offset_end_x) / 2
                # mid_y = (offset_start_y + offset_end_y) / 2
                # ax.text(mid_x, mid_y, arc_name, 
                #        ha='center', va='center', 
                #        fontsize=8, color='darkgreen', zorder=3)
    
    def _set_axis_limits(self, ax):
        """根据节点坐标设置坐标轴范围"""
        if not self.nodes:
            ax.set_xlim(-5, 5)
            ax.set_ylim(-5, 5)
            return
        
        # 收集所有节点坐标
        x_vals = []
        y_vals = []
        
        for node in self.nodes.values():
            if hasattr(node, 'x') and hasattr(node, 'y'):
                x_vals.append(node.x)
                y_vals.append(node.y)
        
        if not x_vals or not y_vals:
            ax.set_xlim(-5, 5)
            ax.set_ylim(-5, 5)
            return
        
        # 计算边界
        x_min, x_max = min(x_vals), max(x_vals)
        y_min, y_max = min(y_vals), max(y_vals)
        
        # 添加边距
        x_range = x_max - x_min
        y_range = y_max - y_min
        
        x_margin = max(2.0, x_range * 0.2) if x_range > 0 else 2.0
        y_margin = max(2.0, y_range * 0.2) if y_range > 0 else 2.0
        
        ax.set_xlim(x_min - x_margin, x_max + x_margin)
        ax.set_ylim(y_min - y_margin, y_max + y_margin)
        ax.set_aspect('equal')

class RunningOrderVisualiser:
    """混合时长运行顺序可视化"""
    
    def draw_gantt_chart(nodes_running_order: List, timesteps: Dict):
        """绘制分行显示的Gantt图，合并连续任务并标注运行次序"""
        if not nodes_running_order:
            return

        # 创建图形
        fig, ax = plt.subplots(figsize=(5, 3))
        # 添加网格线（可选，增强视觉效果）
        ax.set_axisbelow(True)
        ax.grid(axis='x', linestyle='--', alpha=0.3, zorder=0)

        # 生成颜色映射
        # 获取唯一的节点名称
        unique_nodes = list(set(nodes_running_order))
        # 为每个唯一节点分配颜色
        node_colors = {}
        for i, node in enumerate(unique_nodes):
            node_colors[node] = plt.cm.tab20(i / max(1, len(unique_nodes) - 1))
        # 根据running_order生成对应的颜色列表
        colors = [node_colors[node] for node in nodes_running_order]
        
        # 生成运行顺序
        labels = [i+1 for i in range(len(nodes_running_order))]
        
        # 计算bar起始坐标
        lefts = []
        end_times = {}
        
        for node in nodes_running_order:
            # 获取当前节点的步长
            step = timesteps[node]
            if node in end_times:
                # 节点已存在：从上次结束时间开始
                start_time = end_times[node]
                end_times[node] = start_time + step
            else:
                # 新节点：从时间0开始
                start_time = 0
                end_times[node] = step
            lefts.append(start_time)
        
        # 绘制时间步长条形
        for node, left, color, label in zip(nodes_running_order, lefts, colors, labels):
            ax.barh(
                y=node,  # Y轴位置(组ID)
                width=timesteps[node],  # 条形宽度(时间步长)
                left=left,  # 从0开始
                height=0.6,  # 条形高度
                color=color,  # 颜色
                edgecolor='black',  # 添加黑色实线边框
                #linewidth=1.5  # 边框线宽
            )
            # 添加文本标注
            ax.text(
                left+timesteps[node]/2,  # X轴居中位置
                node,  # Y轴位置
                label,  # 显示步长和迭代次数
                ha='center',  # 水平居中
                va='center',  # 垂直居中
                color='k',  # 白色文字
                # fontsize = 12
            )
        # 设置Y轴刻度
        ax.set_yticks(unique_nodes)
        # ax.set_yticklabels([f"组 {g}" for g in self.running_sequences['t_group']])
        ax.set_ylabel('Nodes')
        ax.set_xlabel('时间步长 (秒)')
        ax.set_title('时间步长配置可视化')
        
        # 添加图例
        ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        plt.tight_layout()
        plt.show()