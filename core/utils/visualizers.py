# -*- coding: utf-8 -*-
"""
Visualisation utilities for model topology and execution schedules.
"""
import math
from typing import Dict, Any, List
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch


class TopologyVisualiser:
    """
    Topology visualiser based on real node coordinates.
    Draws nodes and directed arcs (arrows) between them.
    """
    
    # Visual styling constants
    NODE_RADIUS = 0.3
    NODE_COLOR = 'lightblue'
    NODE_EDGE = 'darkblue'
    ARROW_COLOR = 'green'
    ARROW_WIDTH = 1.5
    ARROW_OFFSET = 0.2  # Offset distance to separate multiple arrows
    
    def __init__(self, nodes: Dict[str, Any], arcs: Dict[str, Any]):
        """
        Initializes the visualiser.

        Args:
            nodes: Dictionary of nodes. Keys are node names, values must have 'x' and 'y' attributes.
            arcs: Dictionary of arcs. Keys are arc names, values must have 'from_node' and 'to_node'.
        """
        self.nodes = nodes
        self.arcs = arcs
        self._arc_pairs: Dict[tuple, List[str]] = {}  # Maps node pairs to a list of arc names
    
    def draw_topology_graph(self) -> None:
        """Draws the topology graph based on real coordinates."""
        fig, ax = plt.subplots(figsize=(12, 8))
        
        self._draw_nodes(ax)
        self._analyze_arc_connections()
        self._draw_arcs(ax)
        self._set_axis_limits(ax)
        
        plt.title("Node-Arc Topology (Based on Real Coordinates)", fontsize=16, pad=20)
        plt.axis('off')
        plt.tight_layout()
        plt.show()
    
    def _draw_nodes(self, ax: plt.Axes) -> None:
        """Draws all nodes on the given axes."""
        for node_name, node in self.nodes.items():
            # Check for coordinate attributes
            if not hasattr(node, 'x') or not hasattr(node, 'y'):
                print(f"Warning: Node '{node_name}' lacks x or y coordinates. Defaulting to (0,0).")
                x, y = 0, 0
            else:
                x, y = node.x, node.y
            
            # Draw node circle
            circle = plt.Circle((x, y), self.NODE_RADIUS, 
                                facecolor=self.NODE_COLOR, 
                                edgecolor=self.NODE_EDGE, 
                                linewidth=2, zorder=3)
            ax.add_patch(circle)
            
            # Add node label
            ax.text(x, y, node_name, 
                    ha='center', va='center', 
                    fontsize=10, fontweight='bold', zorder=4)
    
    def _analyze_arc_connections(self) -> None:
        """Analyzes arc connections and groups them by node pairs."""
        self._arc_pairs = {}
        
        for arc_name, arc in self.arcs.items():
            if not hasattr(arc, 'from_node') or not hasattr(arc, 'to_node'):
                print(f"Warning: Arc '{arc_name}' lacks 'from_node' or 'to_node' attributes.")
                continue
            
            from_name = self._get_node_name(arc.from_node)
            to_name = self._get_node_name(arc.to_node)
            
            if not from_name or not to_name:
                continue
            
            pair_key = (from_name, to_name)
            if pair_key not in self._arc_pairs:
                self._arc_pairs[pair_key] = []
            self._arc_pairs[pair_key].append(arc_name)
    
    @staticmethod
    def _get_node_name(node_obj: Any) -> str:
        """Safely extracts the node name."""
        if not node_obj:
            return None
        
        if hasattr(node_obj, 'name'):
            return node_obj.name
        elif isinstance(node_obj, str):
            return node_obj
        else:
            return str(node_obj)
    
    def _draw_arcs(self, ax: plt.Axes) -> None:
        """Draws all arcs (arrows) between nodes."""
        for (from_name, to_name), arc_names in self._arc_pairs.items():
            if from_name not in self.nodes or to_name not in self.nodes:
                continue
            
            from_node = self.nodes[from_name]
            to_node = self.nodes[to_name]
            
            if not all(hasattr(n, attr) for n in (from_node, to_node) for attr in ('x', 'y')):
                continue
            
            start_x, start_y = from_node.x, from_node.y
            end_x, end_y = to_node.x, to_node.y
            
            # Calculate directional vector and distance
            dx = end_x - start_x
            dy = end_y - start_y
            distance = math.hypot(dx, dy)
            
            if distance == 0:
                continue
            
            # Normalize direction vector
            dx_unit = dx / distance
            dy_unit = dy / distance
            
            # Calculate perpendicular direction (for offsetting arrows)
            perp_dx = -dy_unit
            perp_dy = dx_unit
            
            # Offset start and end points to the edges of the node circles
            start_x += dx_unit * self.NODE_RADIUS
            start_y += dy_unit * self.NODE_RADIUS
            end_x -= dx_unit * self.NODE_RADIUS
            end_y -= dy_unit * self.NODE_RADIUS
            
            arc_count = len(arc_names)
            
            for i, _ in enumerate(arc_names):
                # Calculate arrow offset to prevent overlapping
                if arc_count > 1:
                    offset = (i - (arc_count - 1) / 2) * self.ARROW_OFFSET
                else:
                    offset = 0
                
                offset_start_x = start_x + perp_dx * offset
                offset_start_y = start_y + perp_dy * offset
                offset_end_x = end_x + perp_dx * offset
                offset_end_y = end_y + perp_dy * offset
                
                # Draw arrow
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
                
                # Optional: Add arc name at the midpoint
                # mid_x = (offset_start_x + offset_end_x) / 2
                # mid_y = (offset_start_y + offset_end_y) / 2
                # ax.text(mid_x, mid_y, arc_names[i], 
                #         ha='center', va='center', 
                #         fontsize=8, color='darkgreen', zorder=3)
    
    def _set_axis_limits(self, ax: plt.Axes) -> None:
        """Sets axis limits based on node coordinates."""
        if not self.nodes:
            ax.set_xlim(-5, 5)
            ax.set_ylim(-5, 5)
            return
        
        x_vals = [n.x for n in self.nodes.values() if hasattr(n, 'x')]
        y_vals = [n.y for n in self.nodes.values() if hasattr(n, 'y')]
        
        if not x_vals or not y_vals:
            ax.set_xlim(-5, 5)
            ax.set_ylim(-5, 5)
            return
        
        x_min, x_max = min(x_vals), max(x_vals)
        y_min, y_max = min(y_vals), max(y_vals)
        
        x_range = x_max - x_min
        y_range = y_max - y_min
        
        x_margin = max(2.0, x_range * 0.2) if x_range > 0 else 2.0
        y_margin = max(2.0, y_range * 0.2) if y_range > 0 else 2.0
        
        ax.set_xlim(x_min - x_margin, x_max + x_margin)
        ax.set_ylim(y_min - y_margin, y_max + y_margin)
        ax.set_aspect('equal')


class RunningOrderVisualiser:
    """
    Visualiser for mixed-timestep execution schedules.
    """
    
    @staticmethod
    def draw_gantt_chart(nodes_running_order: List[str], timesteps: Dict[str, float]) -> None:
        """
        Draws a Gantt chart for the execution order.
        Merges consecutive tasks (same node) and annotates the execution sequence.
        
        Args:
            nodes_running_order: A list of node names in the exact order they execute.
            timesteps: Dictionary mapping node names to their execution duration (in seconds).
        """
        if not nodes_running_order:
            return

        fig, ax = plt.subplots(figsize=(5, 3))
        ax.set_axisbelow(True)
        ax.grid(axis='x', linestyle='--', alpha=0.3, zorder=0)

        # Color mapping for unique nodes
        unique_nodes = list(set(nodes_running_order))
        node_colors = {}
        for i, node in enumerate(unique_nodes):
            # Use max(1, ...) to avoid division by zero if there is only 1 unique node
            node_colors[node] = plt.cm.tab20(i / max(1, len(unique_nodes) - 1))
            
        colors = [node_colors[node] for node in nodes_running_order]
        labels = [str(i + 1) for i in range(len(nodes_running_order))]
        
        lefts = []
        end_times = {}
        
        for node in nodes_running_order:
            step = timesteps[node]
            if node in end_times:
                # If node was executed before, start from its last end time
                start_time = end_times[node]
                end_times[node] = start_time + step
            else:
                # First execution starts at time 0
                start_time = 0
                end_times[node] = step
            lefts.append(start_time)
        
        # Draw the bars
        for node, left, color, label in zip(nodes_running_order, lefts, colors, labels):
            ax.barh(
                y=node,
                width=timesteps[node],
                left=left,
                height=0.6,
                color=color,
                edgecolor='black'
            )
            # Add sequence number label
            ax.text(
                left + timesteps[node] / 2,
                node,
                label,
                ha='center',
                va='center',
                color='black'
            )
            
        ax.set_yticks(unique_nodes)
        ax.set_ylabel('Nodes')
        ax.set_xlabel('Timestep (seconds)')
        ax.set_title('Execution Order and Timestep Configuration')
        
        plt.tight_layout()
        plt.show()