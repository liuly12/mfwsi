# -*- coding: utf-8 -*-
"""Assembler: Factory for creating Nodes from Modules and IOTemplates."""
from pathlib import Path
from mfwsi.structure.module import Module
from mfwsi.communication.io.io_template import IOTemplate
from mfwsi.communication.io.manager import IOManager
from mfwsi.orchestration.node import Node

class Assembler:
    @staticmethod
    def create_node(module: Module, io_template_path: Path = None, init_config: dict = None) -> Node:
        init_config = init_config or {}
        
        io_template = IOTemplate()
        if io_template_path and io_template_path.exists():
            io_template.load_from_yaml(io_template_path)
            
        io_manager = IOManager(module, io_template)
        
        node = Node(
            module=module, 
            io_manager=io_manager, 
            x=init_config.get('x'), 
            y=init_config.get('y')
        )
        
        for attr, settings in init_config.get('save_config', {}).items():
            node.add_save_target(attr, *settings)
            
        return node