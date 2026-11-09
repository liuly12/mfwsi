# -*- coding: utf-8 -*-
import pytest
from mfwsi.orchestration.assembler import Assembler
from mfwsi.structure.module import Module

class MockModule(Module):
    def __init__(self):
        super().__init__(name="MockMod")
        self.delta_t = 3600

def test_assembler_create_node(tmp_path):
    """Test that Assembler creates a Node with proper IO and Save configs."""
    # Create a dummy IO Template YAML
    io_yaml = tmp_path / "io_config.yaml"
    io_yaml.write_text("request_templates:\n  input_enquire: {}\n  output_notify: {}\nhandler_templates: {}\n")
    
    module = MockModule()
    init_config = {
        "x": 10.0,
        "y": 20.0,
        "save_config": {
            "flow": (None, None, 1) # Simplified mock config
        }
    }
    
    node = Assembler.create_node(module, io_template_path=io_yaml, init_config=init_config)
    
    assert node.name == "MockMod"
    assert node.x == 10.0
    assert node.y == 20.0
    assert node.module is module
    assert node.io_manager is not None
    assert "flow" in node._save_config