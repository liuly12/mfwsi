# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:03:19 2026

@author: leyan
"""

import yaml
import importlib
import types
from typing import Any
from pathlib import Path
import inspect
from core.dependencymanager import DependencyManager

class TemplateBase:
    """开发模板基类"""

    def __init__(self):
        self.dep_manager = DependencyManager()
        # 注册默认依赖（纯配置，不加载）
        self.dep_manager.register('utilities', 'core.utilities')
        self.dep_manager.register('constants', 'core.constants')
    
    # --------------------------------- 序列化辅助方法
    def _serialize_value(self, value: Any) -> Any:
        """递归地将值中的 Callable、tuple、自定义对象转换为纯 Python 数据结构"""
        if value is None:
            return None
        if isinstance(value, (bool, int, float, str)):
            return value

        # 1. 处理可调用对象
        if callable(value):
            if hasattr(value, '__module__') and hasattr(value, '__qualname__'):
                return {
                    '__callable__': True,
                    'module': value.__module__,
                    'qualname': value.__qualname__
                }
            else:
                raise ValueError(f"无法序列化可调用对象: {value}")

        # 2. 处理 tuple → list
        if isinstance(value, tuple):
            return {
                '__python_tuple__': True,
                'items': [self._serialize_value(item) for item in value]
            }

        # 3. 处理 list
        if isinstance(value, list):
            return [self._serialize_value(item) for item in value]

        # 4. 处理 dict
        if isinstance(value, dict):
            return {k: self._serialize_value(v) for k, v in value.items()}

        # 5. 处理普通自定义对象 → 转为其 __dict__ 的字典
        if hasattr(value, '__dict__'):
            obj_dict = {}
            for k, v in value.__dict__.items():
                # 跳过内部私有属性（你也可以根据需要保留）
                if k.startswith('_'):
                    continue
                obj_dict[k] = self._serialize_value(v)
            # 可选：保存类型信息，便于反序列化还原
            obj_dict['__class__'] = value.__class__.__name__
            obj_dict['__module__'] = value.__class__.__module__
            return obj_dict

        # 其他类型（如 set 等）暂时原样返回，可按需扩展
        return value

    def _deserialize_value(self, value: Any) -> Any:
        if value is None:
            return None
    
        # 1. 还原可调用对象（原有逻辑，不变）
        if isinstance(value, dict) and value.get('__callable__'):
            module_name = value['module']
            qualname = value['qualname']
            module = importlib.import_module(module_name)
            obj = module
            for part in qualname.split('.'):
                obj = getattr(obj, part)
            return obj
        
        # 2.1 【新增】还原 tuple
        if isinstance(value, dict) and value.get('__python_tuple__'):
            return tuple(
                self._deserialize_value(item) for item in value['items']
            )

        # 2.2 【新增】还原自定义对象（RequestTemplate / HandlerTemplate / IOTemplate 等）
        if isinstance(value, dict) and '__class__' in value and '__module__' in value:
            class_name = value['__class__']
            module_name = value['__module__']
            module = importlib.import_module(module_name)
            cls = getattr(module, class_name)
            instance = cls.__new__(cls)          # 绕过 __init__，避免默认值覆盖
            for k, v in value.items():
                if k in ('__class__', '__module__'):
                    continue
                setattr(instance, k, self._deserialize_value(v))
            
            # 【关键】手动触发 __post_init__，执行依赖注入
            if hasattr(instance, '__post_init__'):
                instance.__post_init__()        # ← 这里会创建 dep_manager → inject_to

            return instance
    
        # 3. 还原普通字典（原有逻辑）
        if isinstance(value, dict):
            result = {}
            for k, v in value.items():
                # 还原 tuple 键
                if isinstance(k, str) and '||' in k:
                    new_key = tuple(k.split('||'))
                else:
                    new_key = k
                result[new_key] = self._deserialize_value(v)
            return result
    
        # 4. 还原列表（原有逻辑）
        if isinstance(value, list):
            return [self._deserialize_value(item) for item in value]
    
        return value

    # --------------------------------- 获取状态（升级版）
    def _get_state(self) -> dict:
        """获取当前实例的完整状态字典（用于序列化），tuple 键自动转字符串"""
        state = {}
        for key, val in self.__dict__.items():
            if key.startswith('_'):
                continue
            # 序列化值
            serialized_val = self._serialize_value(val)
            # 如果键是 tuple，转成 '||' 连接的字符串
            if isinstance(key, tuple):
                key = '||'.join(str(x) for x in key)
            state[key] = serialized_val
        return state

    # --------------------------------- 设置状态（升级版）
    def _set_state(self, state: dict) -> None:
        # 【新增】第一步：还原所有 tuple 键
        restored_state = {}
        for k, v in state.items():
            if isinstance(k, str) and '||' in k:
                new_key = tuple(k.split('||'))
            else:
                new_key = k
            restored_state[new_key] = v
    
        # 第二步：递归反序列化值并设置属性
        for key, val in restored_state.items():
            deserialized = self._deserialize_value(val)
            setattr(self, key, deserialized)

    # --------------------------------- 保存
    def save_to_yaml(self, filename: str):
        # 框架内置模块（不需要导出源码，也不需要重定向路径）
        FRAMEWORK_MODULES = {'core.templates.iotemplate'}  # 按需补充
    
        callable_map = {}
        
        def collect_real_callables(obj, path='', visited=None):
            if visited is None:
                visited = set()
            
            obj_id = id(obj)
            if obj_id in visited:
                return
            visited.add(obj_id)
            
            # 基础类型跳过
            if obj is None:
                return
            if isinstance(obj, (bool, int, float, str)):
                return
            
            # 1. 先收集可调用对象（用户定义的函数）
            if callable(obj) and hasattr(obj, '__module__') and hasattr(obj, '__qualname__'):
                if obj.__module__ in FRAMEWORK_MODULES:
                    return
                key = f"{obj.__module__}.{obj.__qualname__}"
                callable_map[key] = obj
                return  # 已收集，不再深入遍历其内部
            
            # 2. 模块对象直接跳过（不收集，也不深入遍历 sys.modules）
            if isinstance(obj, types.ModuleType):
                return
            
            # 3. 递归遍历容器
            if isinstance(obj, dict):
                for k, v in obj.items():
                    collect_real_callables(v, f"{path}.{k}", visited)
            elif isinstance(obj, (list, tuple)):
                for i, item in enumerate(obj):
                    collect_real_callables(item, f"{path}[{i}]", visited)
            elif hasattr(obj, '__dict__'):
                for k, v in obj.__dict__.items():
                    if k.startswith('_'):
                        continue
                    collect_real_callables(v, f"{path}.{k}", visited)

        for key, val in self.__dict__.items():
            if key.startswith('_'):
                continue
            collect_real_callables(val, key)
    
        # 生成 .py（只包含用户自定义函数）
        py_path = Path(filename).with_suffix('.py')
        with open(py_path, 'w', encoding='utf-8') as f:
            f.write("# Auto-generated behaviors file\n")
            f.write("# User-defined functions extracted from template\n\n")
            for key, func in callable_map.items():
                try:
                    source = inspect.getsource(func)
                    f.write(source)
                    f.write("\n")
                except (TypeError, OSError):
                    print(f"警告：无法获取 {key} 的源代码，已跳过")
    
        # 序列化阶段
        py_module_path = py_path.with_suffix('').as_posix().replace('/', '.')
        original_serialize = self._serialize_value
    
        def custom_serialize(value):
            if callable(value) and hasattr(value, '__module__') and hasattr(value, '__qualname__'):
                # 框架内置函数：保留原始路径
                if value.__module__ in FRAMEWORK_MODULES:
                    return {
                        '__callable__': True,
                        'module': value.__module__,
                        'qualname': value.__qualname__
                    }
                # 用户自定义函数：指向生成的 .py
                return {
                    '__callable__': True,
                    'module': py_module_path,
                    'qualname': value.__qualname__
                }
            return original_serialize(value)
    
        self._serialize_value = staticmethod(custom_serialize)
        try:
            state = self._get_state()
        finally:
            self._serialize_value = original_serialize
    
        # 清洗 tuple 键
        def _convert_tuple_keys(obj):
            if isinstance(obj, dict):
                new = {}
                for k, v in obj.items():
                    new_key = '||'.join(str(x) for x in k) if isinstance(k, tuple) else k
                    new[new_key] = _convert_tuple_keys(v)
                return new
            elif isinstance(obj, list):
                return [_convert_tuple_keys(item) for item in obj]
            return obj
    
        state = _convert_tuple_keys(state)
    
        with open(filename, 'w', encoding='utf-8') as f:
            yaml.dump(state, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    # --------------------------------- 加载
    def load_from_yaml(self, filename: str):
        py_path = Path(filename).with_suffix('.py')
        if not py_path.exists():
            raise FileNotFoundError(f"找不到对应的行为文件: {py_path}")
    
        # 【关键】确保 .py 模块被加载到 sys.modules
        import sys
        sys.path.insert(0, str(py_path.parent))
        module_name = py_path.stem
        if module_name in sys.modules:
            del sys.modules[module_name]
        importlib.import_module(module_name)
    
        with open(filename, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
    
        self._set_state(data)
    