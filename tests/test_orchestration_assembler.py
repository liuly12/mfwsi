# -*- coding: utf-8 -*-
import pytest
from pathlib import Path
from mfwsi.orchestration.assembler import Assembler
from mfwsi.structure.module import Module
from mfwsi.communication.io.io_template import IOTemplate


class MockModule(Module):
    def __init__(self, name="MockMod"):
        super().__init__(name=name)
        self.delta_t = 3600


@pytest.fixture
def valid_io_yaml(tmp_path):
    """Create a valid IO configuration YAML file."""
    content = (
        "request_templates:\n"
        "  input_enquire: {}\n"
        "  output_notify: {}\n"
        "handler_templates: {}\n"
    )
    yaml_file = tmp_path / "io_config.yaml"
    yaml_file.write_text(content)
    return yaml_file


@pytest.fixture
def mock_module():
    return MockModule()


class TestAssemblerCreateNode:
    """Core functionality tests for Assembler.create_node."""

    def test_create_with_yaml_path(self, mock_module, valid_io_yaml):
        """Create a Node using a YAML file path."""
        init_config = {"x": 10.0, "y": 20.0, "save_config": {"flow": (None, None, 1)}}
        node = Assembler.create_node(mock_module, io_template=valid_io_yaml, init_config=init_config)

        assert node.name == "MockMod"
        assert node.x == 10.0
        assert node.y == 20.0
        assert node.module is mock_module
        
        # Verify IOManager was created and bound to the node
        assert node.io_manager is not None

    def test_create_with_iotemplate_instance(self, mock_module, valid_io_yaml):
        """Pass an IOTemplate instance directly."""
        tmpl = IOTemplate()
        tmpl.load_from_yaml(str(valid_io_yaml))
        node = Assembler.create_node(mock_module, io_template=tmpl)

        assert node.io_manager is not None
        assert node.x is None  # init_config not provided
        assert node.y is None

    def test_create_with_none_fallback_empty(self, mock_module):
        """When io_template=None and no io_lib.yaml exists beside the module, fall back to an empty IOTemplate."""
        node = Assembler.create_node(mock_module, io_template=None)
        assert node.io_manager is not None
        # An empty template should not raise any exception

    def test_empty_init_config(self, mock_module, valid_io_yaml):
        """When init_config is empty, x/y should be None and no save_target should be registered."""
        node = Assembler.create_node(mock_module, io_template=valid_io_yaml, init_config={})
        assert node.x is None
        assert node.y is None
        assert not getattr(node, '_save_config', {})


class TestAssemblerResolveErrors:
    """Tests for _resolve_io_template error paths."""

    def test_file_not_found(self, mock_module, tmp_path):
        """Non-existent YAML path should raise FileNotFoundError."""
        bad_path = tmp_path / "nonexistent.yaml"
        with pytest.raises(FileNotFoundError, match="IO lib file not found"):
            Assembler.create_node(mock_module, io_template=bad_path)

    def test_invalid_type(self, mock_module):
        """Invalid io_template type should raise TypeError."""
        with pytest.raises(TypeError, match="io_template must be an IOTemplate"):
            Assembler.create_node(mock_module, io_template=12345)

    def test_invalid_type_list(self, mock_module):
        """Passing a list should also raise TypeError."""
        with pytest.raises(TypeError):
            Assembler.create_node(mock_module, io_template=["not", "valid"])