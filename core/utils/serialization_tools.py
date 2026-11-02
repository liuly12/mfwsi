# -*- coding: utf-8 -*-
"""
Serialization and deserialization utilities for templates and models.
"""

import importlib
from typing import Any

class SerializationTools:
    """Utility class for serializing and deserializing complex Python objects."""

    @staticmethod
    def serialize_value(value: Any) -> Any:
        """Recursively convert callables, tuples, and custom objects to pure Python structures."""
        if value is None or isinstance(value, (bool, int, float, str)):
            return value

        # 1. Handle Callables
        if callable(value):
            if hasattr(value, '__module__') and hasattr(value, '__qualname__'):
                return {
                    '__callable__': True,
                    'module': value.__module__,
                    'qualname': value.__qualname__
                }
            raise ValueError(f"Cannot serialize callable: {value}")

        # 2. Handle tuple -> list
        if isinstance(value, tuple):
            return {
                '__python_tuple__': True,
                'items': [SerializationTools.serialize_value(item) for item in value]
            }

        # 3. Handle list
        if isinstance(value, list):
            return [SerializationTools.serialize_value(item) for item in value]

        # 4. Handle dict
        if isinstance(value, dict):
            result = {}
            for k, v in value.items():
                # Convert tuple keys to '||' string immediately
                new_key = '||'.join(str(x) for x in k) if isinstance(k, tuple) else k
                result[new_key] = SerializationTools.serialize_value(v)
            return result

        # 5. Handle custom objects
        if hasattr(value, '__dict__'):
            obj_dict = {}
            for k, v in value.__dict__.items():
                if k.startswith('_'):
                    continue
                obj_dict[k] = SerializationTools.serialize_value(v)
            obj_dict['__class__'] = value.__class__.__name__
            obj_dict['__module__'] = value.__class__.__module__
            return obj_dict

        return value

    @staticmethod
    def deserialize_value(value: Any) -> Any:
        """Restore Python objects from serialized structures."""
        if value is None:
            return None

        # 1. Restore Callable
        if isinstance(value, dict) and value.get('__callable__'):
            module = importlib.import_module(value['module'])
            obj = module
            for part in value['qualname'].split('.'):
                obj = getattr(obj, part)
            return obj

        # 2. Restore tuple
        if isinstance(value, dict) and value.get('__python_tuple__'):
            return tuple(SerializationTools.deserialize_value(item) for item in value['items'])

        # 3. Restore custom objects
        if isinstance(value, dict) and '__class__' in value and '__module__' in value:
            module = importlib.import_module(value['__module__'])
            cls = getattr(module, value['__class__'])
            instance = cls.__new__(cls)
            for k, v in value.items():
                if k in ('__class__', '__module__'):
                    continue
                setattr(instance, k, SerializationTools.deserialize_value(v))
            if hasattr(instance, '__post_init__'):
                instance.__post_init__()
            return instance

        # 4. Restore dict (handle tuple keys)
        if isinstance(value, dict):
            result = {}
            for k, v in value.items():
                new_key = tuple(k.split('||')) if isinstance(k, str) and '||' in k else k
                result[new_key] = SerializationTools.deserialize_value(v)
            return result

        # 5. Restore list
        if isinstance(value, list):
            return [SerializationTools.deserialize_value(item) for item in value]

        return value