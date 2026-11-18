# -*- coding: utf-8 -*-
"""
Base class for all templates.
"""
import yaml
import inspect
from mfwsi.core.dependency_manager import DependencyManager
from mfwsi.core.serialization_tools import SerializationTools

class TemplateBase:
    """Base class for development templates."""
    
    _rebindable_attrs: tuple = ()   # e.g. ('preprocessor', 'postprocessor')

    def __init__(self):
        self.dep_manager = DependencyManager()
        self.dep_manager.register('constants', 'mfwsi.utils.constants')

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

    # TemplateBase
    def _apply_state(self, state: dict) -> None:
        """Inverse of _get_state. Symmetric entry point for state restoration."""
        for key, val in state.items():
            restored = SerializationTools.deserialize_value(val)          # ① 先 deserialize
            restored = self._resolve_loaded_value(key, restored)          # ② 再后处理
            setattr(self, key, restored)                                  # ③ 最后应用
    
    @classmethod
    def from_state(cls, state: dict) -> 'TemplateBase':
        """Reconstruct from a state dict (used by SerializationTools.deserialize_value)."""
        instance = cls.__new__(cls)
        TemplateBase.__init__(instance)
        instance._apply_state(state)
        if hasattr(instance, '__post_init__'):        # ← 加这段
            instance.__post_init__()
        return instance
    
    def load_from_yaml(self, filename: str) -> None:
        with open(filename, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        # 顶层 tuple key 还原（当前逻辑，OK）
        restored_state = {}
        for k, v in data.items():
            new_key = tuple(k.split('||')) if isinstance(k, str) and '||' in k else k
            restored_state[new_key] = v
        self._apply_state(restored_state)         # ← 用 _apply_state，不再拼凑
    
    def _resolve_loaded_value(self, key, val):
        """Post-process a deserialized value before setattr.

        Default: rebind unbound functions for attributes declared in
        ``_rebindable_attrs``. Subclasses may override for custom logic.
        """
        if key in self._rebindable_attrs and inspect.isfunction(val):
            params = list(inspect.signature(val).parameters)
            if params and params[0] == 'self':
                return val.__get__(self, type(self))
        return val