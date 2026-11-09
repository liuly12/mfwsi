# -*- coding: utf-8 -*-
"""Directed connection between two modules."""
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class Arc:
    """Directed link for external communication."""

    def __init__(self, from_node, to_node, ratios: Dict[str, float] = None, exclude_requests_self_attr: List = None):
        if from_node._type == to_node._type and from_node.name == to_node.name:
            raise ValueError(f"Arc cannot connect a node to itself: {from_node._type} '{from_node.name}'")
            
        self.from_node = from_node
        self.to_node = to_node
        self.name = f"{from_node.name}-to-{to_node.name}"
        
        self.ratios = ratios or {}
        self.exclude_requests_self_attr = exclude_requests_self_attr or []
        self._validate_ratios()

    def _validate_ratios(self):
        for attr, ratio in self.ratios.items():
            if not isinstance(ratio, (int, float)):
                raise TypeError(f"Ratio for '{attr}' must be numeric.")
            if attr not in self.from_node.io_manager.outputs:
                raise ValueError(f"Ratio attribute '{attr}' is not a valid output of '{self.from_node.name}'.")

    def deliver_request(self, request):
        """Pass the request to the receiving module's IO manager."""
        if request.self_attr in self.exclude_requests_self_attr:
            return
            
        request = self.to_node.io_manager.handle_request(self.name, self.from_node._type, request)
        self.from_node.io_manager.record_request_feedback(self.name, request.self_attr, request)