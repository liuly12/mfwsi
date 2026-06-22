# -*- coding: utf-8 -*-
"""
Created on Tue May  5 10:03:38 2026

@author: leyan
"""

# 循环复制方法
import copy
import numpy as np

def deep_copy(obj, memo=None):
    """通用深度拷贝：自动处理任意嵌套对象、容器、基础类型"""
    if memo is None:
        memo = {}

    # 循环引用保护
    obj_id = id(obj)
    if obj_id in memo:
        return memo[obj_id]

    # 1. 基础不可变类型：直接返回（零开销）
    if isinstance(obj, (int, float, str, bytes, bool, type(None), tuple, frozenset, np.generic)):
        return obj

    # 2. 容器类型：递归拷贝元素
    obj_type = type(obj)
    if obj_type is dict:
        copy_obj = {deep_copy(k, memo): deep_copy(v, memo) for k, v in obj.items()}
    elif obj_type is list:
        copy_obj = [deep_copy(item, memo) for item in obj]
    elif obj_type is set:
        copy_obj = {deep_copy(item, memo) for item in obj}
    elif obj_type is tuple:
        copy_obj = tuple(deep_copy(item, memo) for item in obj)
    else:
        # 6. 自定义对象 / 特殊对象
        try:
            # 尝试用 __new__ 创建空壳（适用于大多数普通类）
            copy_obj = obj.__class__.__new__(obj.__class__)
            memo[obj_id] = copy_obj
            for attr, value in obj.__dict__.items():
                setattr(copy_obj, attr, deep_copy(value, memo))
            return copy_obj
        except TypeError:
            # __new__ 需要参数时（如 pandas Timestamp），回退用 copy.copy
            copy_obj = copy.copy(obj)
            memo[obj_id] = copy_obj
            # 如果对象有 __dict__，仍然递归复制其属性
            if hasattr(obj, '__dict__'):
                for attr, value in obj.__dict__.items():
                    setattr(copy_obj, attr, deep_copy(value, memo))
            return copy_obj

    memo[obj_id] = copy_obj
    return copy_obj

#!!! 需不需要创立一个config模块？
# def _copy_config(self, config: dict) -> dict:
#     """配置复制（零deepcopy）-暂时独立于self.behaviours"""
#     if isinstance(config, dict):
#         return {
#             key: (
#                 self._copy_config(value) 
#                 if isinstance(value, dict) 
#                 else value
#             )
#             for key, value in config.items()
#         }
#     return config

from typing import Dict, Any
def recursive_override_dicts(base_config: Dict, override: Dict) -> Dict:
    """深度合并配置（支持嵌套覆盖）"""
    merged = base_config.copy()
    for key, val in override.items():
        # 嵌套字典递归合并
        if isinstance(val, dict) and key in merged and isinstance(merged[key], dict):
            merged[key] = recursive_override_dicts(merged[key], val)
        # 直接覆盖
        else:
            merged[key] = val
    
    return merged
# %%
"""延迟表达式工具模块，提供声明式参数依赖的能力。"""
import math
from typing import List, Dict, Any


class ExpressionError(Exception):
    """表达式求值异常"""
    pass


class DeferredExpr:
    """
    延迟求值表达式。
    
    在 StateTemplate 的 attr_value 中使用，表示某属性的值需要从容器上下文中计算。
    框架在 ContainerState._auto_resolve() 阶段统一求值。
    
    用法:
        DeferredExpr('{self.area} * {self.depression_storage_depth}',
                      depends={'self.area', 'self.depression_storage_depth'})
    """

    def __init__(self, expression: str, depends: set):
        self.expression = expression
        self.depends = depends
    
    def evaluate(self, context: Dict[str, Any], extra_namespace: Dict[str, Any] = None) -> Any:
        """
        在给定上下文中安全求值。
        
        Args:
            context: 变量名到值的映射，形如 {'self.area': 2000, 'soil.thickness': 0.5}
        
        Returns:
            表达式计算结果
        
        Raises:
            ExpressionError: 缺少必要变量或表达式非法
        """
        # 检查依赖完整性
        missing = [dep for dep in self.depends if dep not in context]
        if missing:
            raise ExpressionError(
                f"表达式 '{self.expression}' 缺少依赖变量: {missing}"
            )

        try:
            # 替换所有依赖占位符
            resolved = self.expression
            for dep in self.depends:
                resolved = resolved.replace(f'{{{dep}}}', repr(context[dep]))

            safe_namespace = {
                '__builtins__': {},
                'min': min,
                'max': max,
                'abs': abs,
                'round': round,
                'int': int,
                'float': float,
                'bool': bool,
                'math': math,
            }
            if extra_namespace:
                safe_namespace.update(extra_namespace)
            return eval(resolved, {'__builtins__': {}}, safe_namespace)
        except Exception as e:
            raise ExpressionError(
                f"表达式 '{self.expression}' 求值失败: {str(e)}"
            ) from e

    def __repr__(self):
        return f"utilities.DeferredExpr({self.expression!r}, depends={self.depends!r})"
