# -*- coding: utf-8 -*-
"""Scheduler: Handles timestep synchronization and running order validation."""
from collections import defaultdict
from typing import List, Dict

class Scheduler:
    """Validates temporal configurations and topological running orders."""

    @staticmethod
    def calculate_hybrid_time_step(nodes: dict) -> float:
        """Calculates the maximum timestep, ensuring all others are divisors."""
        delta_ts = list(set([node.delta_t for node in nodes.values()]))
        if not delta_ts:
            return 0.0
            
        for i in range(len(delta_ts)):
            for j in range(i + 1, len(delta_ts)):
                larger = max(delta_ts[i], delta_ts[j])
                smaller = min(delta_ts[i], delta_ts[j])
                if smaller != 0 and abs(larger % smaller) > 1e-10:
                    raise ValueError(f"Incompatible timesteps: {larger} is not divisible by {smaller}.")
                    
        return max(delta_ts)

    @staticmethod
    def validate_run_counts(nodes: dict, running_order: List[str], hybrid_time_step: float) -> Dict[str, int]:
        """Verifies each node appears the correct number of times in the running order."""
        required_counts = {name: int(hybrid_time_step / node.delta_t) for name, node in nodes.items()}
        
        actual_counts = defaultdict(int)
        for name in running_order:
            actual_counts[name] += 1
            
        for name, required in required_counts.items():
            if actual_counts[name] != required:
                raise ValueError(f"Node '{name}' requires {required} runs per sync-step, but scheduled {actual_counts[name]} times.")
                
        return required_counts