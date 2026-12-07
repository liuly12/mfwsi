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

        # 1. DynamicFunction must be checked BEFORE the generic callable branch.
        # DynamicFunction implements __call__, so callable(value) is True, but it
        # is a class instance (not a function) and therefore lacks __qualname__.
        # The generic branch would wrongly raise "Cannot serialize callable".
        #
        # Imported lazily to avoid a static dependency from the core layer to
        # the communication layer. Since `value` is already an instance of
        # DynamicFunction at this point, the communication package is guaranteed
        # to be loaded, making this import effectively free.
        from mfwsi.communication.io.dynamic_function import DynamicFunction
        if isinstance(value, DynamicFunction):
            return {
                '__dynamic_function__': True,
                'code': value.code,
                'dependencies': SerializationTools.serialize_value(value.dependencies),
            }

        # 2. Generic callables (functions, lambdas)
        if callable(value):
            if hasattr(value, '__module__') and hasattr(value, '__qualname__'):
                return {
                    '__callable__': True,
                    'module': value.__module__,
                    'qualname': value.__qualname__,
                }
            raise ValueError(f"Cannot serialize callable: {value}")

        # 3. Tuple (immutable container, but may hold mutable items)
        if isinstance(value, tuple):
            return {
                '__python_tuple__': True,
                'items': [SerializationTools.serialize_value(item) for item in value],
            }

        # 4. List
        if isinstance(value, list):
            return [SerializationTools.serialize_value(item) for item in value]

        # 5. Dict (tuple keys are joined into '||'-separated strings)
        if isinstance(value, dict):
            result = {}
            for k, v in value.items():
                new_key = '||'.join(str(x) for x in k) if isinstance(k, tuple) else k
                result[new_key] = SerializationTools.serialize_value(v)
            return result

        # 6. Custom objects (only public attributes are serialized)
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

        # 1. DynamicFunction must be checked BEFORE the generic callable branch.
        # Imported lazily for the same reason as in serialize_value.
        if isinstance(value, dict) and value.get('__dynamic_function__'):
            from mfwsi.communication.io.dynamic_function import DynamicFunction
            dependencies = SerializationTools.deserialize_value(
                value.get('dependencies', [])
            )
            return DynamicFunction(code=value['code'], dependencies=dependencies)

        # 2. Generic callable
        if isinstance(value, dict) and value.get('__callable__'):
            module = importlib.import_module(value['module'])
            obj = module
            for part in value['qualname'].split('.'):
                obj = getattr(obj, part)
            return obj

        # 3. Tuple
        if isinstance(value, dict) and value.get('__python_tuple__'):
            return tuple(
                SerializationTools.deserialize_value(item) for item in value['items']
            )

        # 4. Custom objects
        if isinstance(value, dict) and '__class__' in value and '__module__' in value:
            module = importlib.import_module(value['__module__'])
            cls = getattr(module, value['__class__'])
            
            # TemplateBase subclass: from_state
            from mfwsi.core.template_base import TemplateBase   # delayed import to aviod cycling
            if issubclass(cls, TemplateBase):
                state = {k: v for k, v in value.items() if k not in ('__class__', '__module__')}
                return cls.from_state(state)
            
            instance = cls.__new__(cls)
            for k, v in value.items():
                if k in ('__class__', '__module__'):
                    continue
                setattr(instance, k, SerializationTools.deserialize_value(v))
            if hasattr(instance, '__post_init__'):
                instance.__post_init__()
            return instance

        # 5. Dict (restore tuple keys from '||'-separated strings)
        if isinstance(value, dict):
            result = {}
            for k, v in value.items():
                new_key = tuple(k.split('||')) if isinstance(k, str) and '||' in k else k
                result[new_key] = SerializationTools.deserialize_value(v)
            return result

        # 6. List
        if isinstance(value, list):
            return [SerializationTools.deserialize_value(item) for item in value]

        return value