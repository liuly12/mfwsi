# -*- coding: utf-8 -*-
"""
Base class for all templates.
"""
import yaml
from core.utils.dependency_manager import DependencyManager
from core.utils.serialization_tools import SerializationTools

class TemplateBase:
    """Base class for development templates."""

    def __init__(self):
        self.dep_manager = DependencyManager()
        self.dep_manager.register('utilities', 'core.utilities')
        self.dep_manager.register('constants', 'core.constants')

    def _get_state(self) -> dict:
        """Extract current state, excluding private attributes and dep_manager."""
        state = {}
        for key, val in self.__dict__.items():
            # Exclude private attributes and dependency manager
            if key.startswith('_') or key == 'dep_manager':
                continue
            state[key] = SerializationTools.serialize_value(val)
        return state

    def save_to_yaml(self, filename: str) -> None:
        """Save template state to a YAML file."""
        state = self._get_state()
        with open(filename, 'w', encoding='utf-8') as f:
            yaml.dump(state, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    def load_from_yaml(self, filename: str) -> None:
        """Load template state from a YAML file."""
        with open(filename, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        restored_state = {}
        for k, v in data.items():
            new_key = tuple(k.split('||')) if isinstance(k, str) and '||' in k else k
            restored_state[new_key] = v

        for key, val in restored_state.items():
            setattr(self, key, SerializationTools.deserialize_value(val))