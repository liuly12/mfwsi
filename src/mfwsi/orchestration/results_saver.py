# -*- coding: utf-8 -*-
"""Results: Handles the extraction and serialization of simulation data."""
import json
import pandas as pd
import numpy as np

class ResultsSaver:
    """Collects data from nodes and saves them to Parquet (scalars) and JSON (complex)."""
    
    def __init__(self, model_name: str, nodes: dict):
        self.model_name = model_name
        self.nodes = nodes

    def save_final_results(self):
        parquet_records = []
        json_payload = {}
        
        for node_name, node in self.nodes.items():
            for var_str, time_dict in node._results.items():
                if not time_dict:
                    continue
                
                sample = next(iter(time_dict.values()))
                if isinstance(sample, (np.ndarray, dict, list)):
                    slot = json_payload.setdefault(node_name, {}).setdefault(var_str, {})
                    for dt, val in time_dict.items():
                        key = dt.isoformat()
                        slot[key] = val.tolist() if isinstance(val, np.ndarray) else val
                else:
                    for dt, val in time_dict.items():
                        parquet_records.append({
                            'node': node_name,
                            'variable': var_str,
                            'time': dt,
                            'value': val,
                        })
                        
        if parquet_records:
            pd.DataFrame(parquet_records).to_parquet(f"results_{self.model_name}.parquet", index=False)
            
        if json_payload:
            with open(f"results_{self.model_name}.json", 'w', encoding='utf-8') as f:
                json.dump(json_payload, f, ensure_ascii=False, indent=2)
                
        # Clean memory
        for node in self.nodes.values():
            node._results.clear()