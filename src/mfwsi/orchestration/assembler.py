# -*- coding: utf-8 -*-
"""Assembler: Binds computational modules with communication interfaces."""
import logging
from pathlib import Path
from typing import Optional, Union

from mfwsi.structure.module import Module
from mfwsi.communication.io.io_template import IOTemplate
from mfwsi.communication.io.manager import IOManager
from mfwsi.orchestration.node import Node

logger = logging.getLogger(__name__)


class Assembler:
    """Factory for assembling computational modules into runtime nodes."""

    @staticmethod
    def create_node(
        module: Module,
        io_template: Optional[Union[IOTemplate, str, Path]] = None,
        init_config: dict = None,
    ) -> Node:
        """
        Create a Runtime Node by fusing a Module, an IOManager, and save configs.

        Args:
            module: The physical computational module.
            io_template: The source of the IO configuration. Can be:
                - An ``IOTemplate`` instance (used directly).
                - A ``str`` or ``Path`` pointing to a YAML file (loaded).
                - ``None`` (uses an empty IOTemplate).
            init_config: Configuration dictionary for x, y, and save_config.
        """
        init_config = init_config or {}

        # 1. Resolve the io_template into an IOTemplate
        io_template = Assembler._resolve_io_template(io_template)

        # 2. Build IOManager
        io_manager = IOManager(module, io_template)

        # 3. Assemble into a Node
        node = Node(
            module=module,
            io_manager=io_manager,
            x=init_config.get('x'),
            y=init_config.get('y'),
        )

        # 4. Register save targets
        for attr, settings in init_config.get('save_config', {}).items():
            node.add_save_target(attr, *settings)

        logger.info(f"Assembled Runtime Node '{module._name}' successfully.")
        return node

    @staticmethod
    def _resolve_io_template(io_template: Union[IOTemplate, str, Path, None]) -> IOTemplate:
        """Internal helper to normalize the IO source into an IOTemplate instance."""
        if io_template is None:
            return IOTemplate()

        if isinstance(io_template, IOTemplate):
            return io_template

        if isinstance(io_template, (str, Path)):
            path = Path(io_template)
            if not path.exists():
                raise FileNotFoundError(f"IO template file not found: {path}")
            io_template = IOTemplate()
            io_template.load_from_yaml(path)
            return io_template

        raise TypeError(
            f"io_template must be an IOTemplate instance, a str/Path to a YAML file, "
            f"or None. Got {type(io_template).__name__} instead."
        )