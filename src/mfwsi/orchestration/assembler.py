# -*- coding: utf-8 -*-
"""Assembler: Binds computational modules with communication interfaces."""
import inspect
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
                - ``None`` (tries to load 'io_lib.yaml' from module's directory;
                  falls back to an empty IOTemplate if not found).
            init_config: Configuration dictionary for x, y, and save_config.
        """
        init_config = init_config or {}

        # 1. Resolve the io_template into an IOTemplate
        io_template = Assembler._resolve_io_template(io_template, module)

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
    def _resolve_io_template(io_template, module):
        """Normalize the IO source into an IOTemplate.

        - IOTemplate instance: used directly.
        - str / Path: loaded from the YAML file.
        - None: auto-search ``io_lib.yaml`` next to the module's ``module.py``;
                falls back to an empty IOTemplate if not found.
        """
        if isinstance(io_template, IOTemplate):
            return io_template

        if isinstance(io_template, (str, Path)):
            path = Path(io_template)
            if not path.exists():
                raise FileNotFoundError(f"IO lib file not found: {path}")
            tmpl = IOTemplate()
            tmpl.load_from_yaml(str(path))
            return tmpl

        if io_template is None:
            try:
                module_file = inspect.getfile(module.__class__)
                candidate = Path(module_file).parent / "io_lib.yaml"
                if candidate.exists():
                    tmpl = IOTemplate()
                    tmpl.load_from_yaml(str(candidate))
                    logger.info(f"Auto-loaded IO lib from: {candidate}")
                    return tmpl
            except (TypeError, OSError):
                pass
            return IOTemplate()

        raise TypeError(
            f"io_template must be an IOTemplate, str, Path, or None. "
            f"Got {type(io_template).__name__}."
        )