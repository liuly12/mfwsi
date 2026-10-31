# -*- coding: utf-8 -*-
"""
Sub-module ordering utilities.
Determines the initialization order of sub-modules within a CompositeModule 
based on their variable dependencies.
"""
from typing import Dict, Set, List
from core.utils.deferred_expression import DeferredExpr

def build_variable_graph(all_configs: Dict[str, dict]) -> Dict[str, Set[str]]:
    """Constructs a variable reference graph to determine sub-module dependencies."""
    graph = {}
    for submodule_name, config in all_configs.items():
        deps = set()
        for val in config.get('init_config', {}).values():
            if isinstance(val, DeferredExpr):
                for dep_path in val.variables:
                    target = dep_path.split('.')[0]
                    if target != 'self':
                        deps.add(target)
        graph[submodule_name] = deps
    return graph

def sort_submodules(graph: Dict[str, Set[str]]) -> List[str]:
    """Performs topological sorting to return a valid sub-module initialization order."""
    resolved = set()
    remaining = set(graph.keys())
    all_nodes = set(graph.keys())  # Cache all nodes currently in the graph
    order = []

    while remaining:
        # Only consider dependencies that are actually within this graph
        # (External dependencies not in 'all_nodes' are safely ignored)
        ready = [
            s for s in remaining 
            if graph.get(s, set()).intersection(all_nodes).issubset(resolved)
        ]
        
        if not ready:
            cycle_detail = find_cycle(graph, remaining)
            raise ValueError(f"Circular reference detected among sub-modules: {cycle_detail}")
            
        for s in sorted(ready):
            order.append(s)
            resolved.add(s)
            remaining.remove(s)
            
    return order

def find_cycle(graph: Dict[str, Set[str]], remaining: Set[str]) -> str:
    """Uses DFS to identify the exact path of a circular reference for error reporting."""
    visited = set()
    def dfs(node, path):
        if node in path:
            return ' → '.join(path[path.index(node):] + [node])
        if node in visited:
            return None
        visited.add(node)
        path.append(node)
        for dep in graph.get(node, set()):
            if dep in remaining or dep in graph:
                result = dfs(dep, path)
                if result: return result
        path.pop()
        return None

    for node in remaining:
        result = dfs(node, [])
        if result: return result
    return "Unknown cycle"