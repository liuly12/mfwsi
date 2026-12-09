
# -*- coding: utf-8 -*-
"""Model: The global orchestrator for the integrated simulation.

Usage - programmatic (legacy case script, unchanged behavior):

    model = Model('upper_lea')
    model.add_nodes([...]); model.add_arcs([...])
    model.connect_arcs()
    model.set_time_range(t0, t1)
    model.set_running_order([...])
    model.run()

Usage - YAML one-shot:

    model = Model()
    model.build_nodes_arcs_from_yaml('config.yaml')   # object graph only, no IO binding
    # ---- optional: mutate io_manager lib / add nodes / add arcs ----
    model.initialize()                                # connect + set time + validate order
    model.run()

Config schema (V2 - business variable region + nested '_data_source' markers):

    name: str                                   # optional, defaults to Model() name
    t_start: ISO datetime
    t_end:   ISO datetime
    running_order: [node_name, ...]

    nodes:
        <node_name>:
            _module_type: <ClassName>           # REQUIRED, resolved via modulelib
            delta_t: <seconds>                  # optional, default 86400
            layout: {x: <num>, y: <num>}        # optional, node canvas coordinates
            _save_config:                       # optional
                <attr>: {start: <iso>, end: <iso>, every: <seconds>}

            # --- user-defined business variable region ---
            # Any non-reserved key is forwarded to mod_cls(**kwargs). It is first
            # resolved by mfwsi.utils.config_resolver, which recursively hydrates
            # every nested {'_data_source': <spec>} marker into loaded data and
            # restores any '__xxx__' serialized objects (see that module).
            timeseries_data:
                <var_name>:
                    _data_source: <spec>        # see mfwsi.utils.data_loader
            constant_data:
                <var_name>: <scalar>            # plain static value, kept as-is
                <var_name>:
                    _data_source: <spec>        # static value loaded from a file

    arcs:
        - {from_node: <node_name>, to_node: <node_name>, ratios: {...}}
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging
import warnings

import yaml
from tqdm import tqdm

from mfwsi.communication.arc import Arc
from mfwsi.orchestration.assembler import Assembler
from mfwsi.orchestration.node import Node
from mfwsi.orchestration.scheduler import Scheduler
from mfwsi.orchestration.results_saver import ResultsSaver
from mfwsi.utils.data_hydration import resolve_node_config
from mfwsi.core.module_loader import find_class_in_modulelib
from mfwsi.utils.time_tools import parse_datetime
from mfwsi.utils.visualizers import TopologyVisualiser, RunningOrderVisualiser

logger = logging.getLogger(__name__)

# Keys consumed by Model, not forwarded to mod_cls(**kwargs).
_RESERVED_NODE_KEYS = frozenset({
    '_module_type', '_class', 'name', 't', 'delta_t',
    'layout', '_save_config',
})


class Model:
    """Orchestrates nodes and arcs over a specified simulation timeframe."""

    def __init__(self, name: str = 'Model'):
        self.name = name
        self.output_dir: str = ""

        # Topology
        self.nodes: Dict[str, Node] = {}
        self.arcs: Dict[str, Arc] = {}
        self.running_order: List[str] = []

        # Time Configuration
        self.t_start: Optional[datetime] = None
        self.t_end: Optional[datetime] = None
        self.hybrid_time_step: Optional[float] = None
        self.node_run_counts: Dict[str, int] = {}

    # =================================================================
    # Atom layer (programmatic users; composition layer reuses these)
    # =================================================================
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

    def connect_arcs(self, draw_topology_graph: bool = True):
        """Inject ``self.arcs`` into each node's ``connected_arcs`` and rebuild
        the derived IO templates via ``register_arcs()``.
    
        Derived-state convention
        ------------------------
        ``io_manager.request_templates`` / ``handler_templates`` are **transient
        artefacts** derived by ``register_arcs()`` from ``request_lib`` /
        ``handler_lib`` plus ``connected_arcs``. This method clears them on every
        call before rebuilding, therefore:
    
          * Idempotent: it can be called repeatedly.
          * User-defined IO must be written into the ``io_manager`` **lib**, never
            into ``templates`` directly; the latter is discarded on the next
            ``connect_arcs`` call.
          * After editing the lib, call this method (or ``initialize()``) again
            for the changes to take effect.
        """
        # (1) Clear derived state (cleared together with connected_arcs so that no
        #     stale bindings remain).
        for node in self.nodes.values():
            io = node.io_manager
            io.request_templates = {'input_enquire': {}, 'output_notify': {}}
            io.handler_templates = {}
            io.connected_arcs = {'receiving': {}, 'sending': {}}
    
        # (2) Inject the arc topology.
        for arc in self.arcs.values():
            if arc.from_node.name not in self.nodes or arc.to_node.name not in self.nodes:
                raise KeyError(f"Arc '{arc.name}' references a missing node.")
            self.nodes[arc.from_node.name].io_manager.connected_arcs['sending'][arc.name] = arc
            self.nodes[arc.to_node.name].io_manager.connected_arcs['receiving'][arc.name] = arc
    
        # (3) Re-derive templates from the lib.
        for node in self.nodes.values():
            node.io_manager.register_arcs()
    
        if draw_topology_graph:
            TopologyVisualiser(self.nodes, self.arcs).draw_topology_graph()

    def connect_nodes_arcs(self, draw_topology_graph: bool = True):
        """Deprecated alias of :meth:`connect_arcs`. To be removed next release."""
        warnings.warn(
            "Model.connect_nodes_arcs() is deprecated; use Model.connect_arcs().",
            DeprecationWarning, stacklevel=2,
        )
        return self.connect_arcs(draw_topology_graph=draw_topology_graph)

    def set_time_range(self, start_time, end_time):
        self.t_start = parse_datetime(start_time)
        self.t_end = parse_datetime(end_time)
        if self.t_start >= self.t_end:
            raise ValueError("Start time must be strictly before end time.")

    def set_running_order(self, running_order: List[str], draw_gantt_chart: bool = True):
        self.running_order = list(running_order)
        for name in self.running_order:
            if name not in self.nodes:
                raise ValueError(f"Node '{name}' does not exist in the model.")

        self.hybrid_time_step = Scheduler.calculate_hybrid_time_step(self.nodes)
        self.node_run_counts = Scheduler.validate_run_counts(
            self.nodes, self.running_order, self.hybrid_time_step,
        )

        if draw_gantt_chart:
            timesteps = {name: self.nodes[name].delta_t for name in set(self.running_order)}
            RunningOrderVisualiser.draw_gantt_chart(self.running_order, timesteps)

    # =================================================================
    # Composition layer (YAML one-shot)
    # =================================================================
    def build_nodes_arcs_from_yaml(self, config_path: str) -> None:
        """Read ``config.yaml`` and build the object graph (nodes + arcs).

        **Does NOT trigger any IO binding** - that is deferred to
        :meth:`initialize`. After this call:

          * ``self.nodes`` / ``self.arcs`` are populated;
          * ``self.t_start`` / ``self.t_end`` / ``self.running_order``
            are populated from the config;
          * the user may freely mutate ``io_manager`` lib, add/remove
            nodes, or add/remove arcs before calling ``initialize()``.
        """
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.full_load(f)

        # (1) Metadata - assign BEFORE instantiating nodes (needs self.t_start)
        if 'name' in config:
            self.name = config['name']
        
        if 'output_dir' in config:
            self.output_dir = config['output_dir']
        
        self.t_start = parse_datetime(config['t_start'])
        self.t_end = parse_datetime(config['t_end'])
        self.running_order = list(config.get('running_order', []))

        # (2) Nodes
        built: List[Node] = []
        for node_name, node_cfg in config['nodes'].items():
            built.append(self._instantiate_node(node_name, node_cfg))
        self.add_nodes(built)

        # (3) Arcs - fail fast if endpoints reference unknown nodes
        for spec in config.get('arcs', []):
            for end in (spec['from_node'], spec['to_node']):
                if end not in self.nodes:
                    raise KeyError(
                        f"Arc references unknown node '{end}' "
                        f"(from='{spec['from_node']}', to='{spec['to_node']}')."
                    )
            arc = Arc(
                from_node=self.nodes[spec['from_node']],
                to_node=self.nodes[spec['to_node']],
                ratios=spec.get('ratios'),
                exclude_requests_self_attr=spec.get('exclude_requests_self_attr')
            )
            self.add_arcs([arc])

        logger.info(
            f"Built {len(self.nodes)} nodes and {len(self.arcs)} arcs "
            f"from '{config_path}'."
        )

    def initialize(
        self,
        *,
        draw_topology_graph: bool = False,
        draw_gantt_chart: bool = False,
    ) -> None:
        """Put the model into a runnable node.

        Consumes **current ``self`` values** - i.e. ``self.t_start``,
        ``self.t_end``, ``self.running_order``. Any manual mutations made
        between :meth:`build_nodes_arcs_from_yaml` and this call are honored.

        Idempotent: safe to call multiple times. Re-calling re-derives IO
        templates from ``io_manager`` libs, so any lib edits made in between
        take effect.
        """
        self.connect_arcs(draw_topology_graph=draw_topology_graph)
        self.set_time_range(self.t_start, self.t_end)
        self.set_running_order(self.running_order, draw_gantt_chart=draw_gantt_chart)

    # =================================================================
    # Execution layer (unchanged behavior)
    # =================================================================
    def run(self):
        """Main orchestration loop."""
        if not self.running_order or not self.t_start or not self.t_end:
            raise ValueError("Simulation configuration is incomplete.")

        # 1. Initialize time across all nodes
        for node in self.nodes.values():
            node.module.t = self.t_start
            if hasattr(node.module, '_update_all_module_t'):
                node.module._update_all_module_t()

        # 2. Setup Results Manager
        results_mgr = ResultsSaver(self.name, self.nodes, self.output_dir)

        # 3. Time Stepping
        total_steps = int((self.t_end - self.t_start).total_seconds() / self.hybrid_time_step)
        current_time = self.t_start

        logger.info(f"Starting simulation '{self.name}'...")
        with tqdm(total=total_steps, desc="Simulation", unit="step") as pbar:
            while current_time < self.t_end:
                for node_name in self.running_order:
                    self.nodes[node_name].run_one_timestep()

                current_time += timedelta(seconds=self.hybrid_time_step)

                for node in self.nodes.values():
                    node.module.t = current_time

                pbar.update(1)
                pbar.set_postfix({'time': str(current_time)})

        # 4. Save results
        results_mgr.save_final_results()
        logger.info("Simulation completed successfully.")

    # =================================================================
    # YAML internals
    # =================================================================
    def _instantiate_node(self, node_name: str, node_cfg: dict) -> Node:
        mod_cls = self._resolve_class(node_name, node_cfg)

        # Config deserialization is NOT this class's job: hand the raw node
        # config to config_resolver, which deep-copies it, restores every
        # '__xxx__' object and hydrates every nested '_data_source' marker.
        resolved_cfg = resolve_node_config(node_cfg)

        # Everything not reserved is forwarded to mod_cls(**kwargs); the
        # business variable region (timeseries_data / constant_data) now holds
        # fully loaded data, and plain scalars were kept as-is.
        init_cfg = {
            k: v for k, v in resolved_cfg.items()
            if k not in _RESERVED_NODE_KEYS
        }

        # layout -> node x/y
        layout = resolved_cfg.get('layout') or {}
        node_init_config = {
            'x': layout.get('x', 0),
            'y': layout.get('y', 0),
        }

        # _save_config -> save_config (fixed: old code checked the key 'save'
        # while reading '_save_config', so this branch never fired)
        if resolved_cfg.get('_save_config'):
            node_init_config['save_config'] = self._parse_save_config(
                resolved_cfg['_save_config']
            )

        # Instantiate the module. t is overridden by self.t_start uniformly.
        delta_t = resolved_cfg.get('delta_t', 86400)
        mod = mod_cls(name=node_name, t=self.t_start, delta_t=delta_t, **init_cfg)

        # io_template=None -> Assembler loads the module's io_lib.yaml.
        return Assembler.create_node(mod, io_template=None, init_config=node_init_config)

    @staticmethod
    def _resolve_class(node_name: str, node_cfg: dict):
        for key in ('_module_type', '_class'):
            if key in node_cfg:
                return find_class_in_modulelib(node_cfg[key])
        raise ValueError(
            f"node '{node_name}' is missing '_module_type'. "
            f"Every node must declare its module class explicitly."
        )

    @staticmethod
    def _parse_save_config(save_cfg: dict) -> dict:
        """Convert YAML '_save_config' block into {attr: (start, end, every)} tuples."""
        result = {}
        for attr, spec in save_cfg.items():
            if isinstance(spec, (list, tuple)):
                result[attr] = (parse_datetime(spec[0]), parse_datetime(spec[1]), int(spec[2]))
            elif isinstance(spec, dict):
                result[attr] = (
                    parse_datetime(spec['start']),
                    parse_datetime(spec['end']),
                    int(spec.get('every', 1)),
                )
            else:
                raise ValueError(
                    f"save config for '{attr}' must be a list [start, end, every] "
                    f"or dict {{start, end, every}}, got {type(spec).__name__}."
                )
        return result