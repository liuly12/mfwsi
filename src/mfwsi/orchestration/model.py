# -*- coding: utf-8 -*-
"""Model: The global orchestrator for the integrated simulation."""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging
from tqdm import tqdm

from mfwsi.orchestration.node import Node
from mfwsi.communication.arc import Arc
from mfwsi.orchestration.scheduler import Scheduler
from mfwsi.orchestration.results_saver import ResultsSaver
from mfwsi.utils.time_tools import parse_datetime
from mfwsi.utils.visualizers import TopologyVisualiser, RunningOrderVisualiser

logger = logging.getLogger(__name__)

class Model:
    """Orchestrates nodes and arcs over a specified simulation timeframe."""

    def __init__(self, name: str = 'Model'):
        self.name = name
        
        # Topology
        self.nodes: Dict[str, Node] = {}
        self.arcs: Dict[str, Arc] = {}
        self.running_order: List[str] = []
        
        # Time Configuration
        self.t_start: Optional[datetime] = None
        self.t_end: Optional[datetime] = None
        self.hybrid_time_step: Optional[float] = None
        self.node_run_counts: Dict[str, int] = {}

    def add_nodes(self, nodes: List[Node]):
        for node in nodes:
            if node.name in self.nodes:
                logger.warning(f"Node '{node.name}' already exists, overwriting.")
            self.nodes[node.name] = node

    def add_arcs(self, arcs: List[Arc]):
        for arc in arcs:
            if arc.name in self.arcs:
                logger.warning(f"Arc '{arc.name}' already exists, overwriting.")
            self.arcs[arc.name] = arc

    def connect_nodes_arcs(self, draw_topology_graph: bool = True):
        """Injects arcs into nodes and compiles communication routing."""
        for arc in self.arcs.values():
            if arc.from_node.name not in self.nodes or arc.to_node.name not in self.nodes:
                raise KeyError(f"Arc '{arc.name}' references a missing node.")
                
            self.nodes[arc.from_node.name].io_manager.connected_arcs['sending'][arc.name] = arc
            self.nodes[arc.to_node.name].io_manager.connected_arcs['receiving'][arc.name] = arc

        if draw_topology_graph:
            vis = TopologyVisualiser(self.nodes, self.arcs)
            vis.draw_topology_graph()

        # Compile request-handler bindings
        for node in self.nodes.values():
            node.io_manager.register_arcs()

    def set_time_range(self, start_time, end_time):
        self.t_start = parse_datetime(start_time)
        self.t_end = parse_datetime(end_time)
        if self.t_start >= self.t_end:
            raise ValueError("Start time must be strictly before end time.")

    def set_running_order(self, running_order: List[str], draw_gantt_chart: bool = True):
        self.running_order = running_order
        for name in running_order:
            if name not in self.nodes:
                raise ValueError(f"Node '{name}' does not exist in the model.")
                
        # Delegate to Scheduler
        self.hybrid_time_step = Scheduler.calculate_hybrid_time_step(self.nodes)
        self.node_run_counts = Scheduler.validate_run_counts(self.nodes, self.running_order, self.hybrid_time_step)
        
        if draw_gantt_chart:
            timesteps = {name: self.nodes[name].delta_t for name in set(running_order)}
            RunningOrderVisualiser.draw_gantt_chart(self.running_order, timesteps)

    def run(self):
        """Main orchestration loop."""
        if not self.running_order or not self.t_start or not self.t_end:
            raise ValueError("Simulation configuration is incomplete.")
            
        # 1. Initialize time across all nodes (Fix: assign to module.t)
        for node in self.nodes.values():
            node.module.t = self.t_start
            if hasattr(node.module, '_update_all_module_t'):
                node.module._update_all_module_t()
                
        # 2. Setup Results Manager
        results_mgr = ResultsSaver(self.name, self.nodes)
        
        # 3. Time Stepping
        total_steps = int((self.t_end - self.t_start).total_seconds() / self.hybrid_time_step)
        current_time = self.t_start
        
        logger.info(f"Starting simulation '{self.name}'...")
        with tqdm(total=total_steps, desc="Simulation", unit="step") as pbar:
            while current_time < self.t_end:
                # Execute nodes according to running order
                for node_name in self.running_order:
                    self.nodes[node_name].run_one_timestep()
                    
                current_time += timedelta(seconds=self.hybrid_time_step)
                
                # Sync global time (Fix: assign to module.t)
                for node in self.nodes.values():
                    node.module.t = current_time
                    
                pbar.update(1)
                pbar.set_postfix({'time': str(current_time)})

        # 4. Save results
        results_mgr.save_final_results()
        logger.info("Simulation completed successfully.")