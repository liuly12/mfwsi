# -*- coding: utf-8 -*-
"""
Created on Sun May 10 09:38:37 2026

@author: leyan
"""
import importlib
import types
import functools
from typing import Callable, Dict, Any

class DependencyManager:
    """可热替换的模块依赖管理器（无状态版）
    
    只存储注册配置，不缓存任何模块实例。
    每次注入时现场加载，序列化/反序列化零损耗。
    """

    def __init__(self):
        self.registry = {}   # alias -> {module_path, module_class, init_params}

    # -------------------- 注册 --------------------
    def register(self, alias: str, module_path: str,
                 module_class: str = '', init_params: dict = None):
        """注册一个依赖（纯配置收集，不做加载）"""
        self.registry[alias] = {
            'module_path': module_path,
            'module_class': module_class,
            'init_params': init_params or {}
        }

    def remove(self, alias: str):
        """移除一个已注册的依赖"""
        if alias not in self.registry:
            raise KeyError(f"依赖 '{alias}' 未注册，无法移除")
        del self.registry[alias]

    # -------------------- 加载（现场执行，不缓存） --------------------
    def _load_dependencies(self) -> Dict[str, Any]:
        """现场加载所有已注册依赖，返回 {别名: 实例} 映射"""
        loaded = {}
        for alias, dep in self.registry.items():
            module_path = dep.get('module_path')
            module_class = dep.get('module_class')
            init_params = dep.get('init_params', {})
    
            if not module_path:
                continue
    
            try:
                module = importlib.import_module(module_path)
    
                if module_class:
                    target = getattr(module, module_class, None)
                    if target is None:
                        raise AttributeError(
                            f"模块 '{module_path}' 中找不到 '{module_class}'"
                        )
                else:
                    target = module
    
                # 修复：只有提供了 init_params 才实例化
                if callable(target) and init_params:
                    loaded[alias] = target(**init_params)
                else:
                    loaded[alias] = target      # 保留类/模块本身，不实例化
    
            except Exception as e:
                raise ImportError(
                    f"依赖加载失败 [{alias}]: {type(e).__name__}: {e}"
                )
        return loaded

    # -------------------- 注入 --------------------
    def inject_to(self, method: Callable) -> Callable:
        """现场加载依赖，注入到函数的全局命名空间"""
        dependencies = self._load_dependencies()

        new_globals = {**method.__globals__, **dependencies}

        new_func = types.FunctionType(
            code=method.__code__,
            globals=new_globals,
            name=method.__name__,
            argdefs=method.__defaults__,
            closure=method.__closure__
        )

        return functools.wraps(method)(new_func)
