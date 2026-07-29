# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:03:19 2026

@author: leyan
"""

from typing import List, Any, Callable, Dict
import inspect
from core.templates.templatebase import TemplateBase

class StateTemplate(TemplateBase):
    """State类开发模板"""
    def __init__(self, class_name: str, base_class: str = 'State'):
        super().__init__()
        self.class_name = class_name
        self.base_class = base_class
        self.attrs = {
                'inputs': {},
                'outputs': {},
                'states': {}, 
                'parameters': {}
            }
        self.class_attrs = {}  # ★ 新增：类属性存储
        self.behaviours = {
                'initialise_behaviours': [],  # 每个Callable只接受self作为唯一的输入参数
                'run_behaviours': [],  # 每个Callable只接受self作为唯一的输入参数
                'auxiliary_behaviours': []  # 每个Callable可接收外源性输入参数
            }
        self.behaviour_running_order = []
        self._type_defaults = {}       # ★ 新增
        if base_class == 'State':
            self.dep_manager.register('State', 'core.state', 'State')
        
        self.module_level_functions = [] # ★ 新增：模块级函数列表，用于多线程计算
    
    # ---------------------------------- 属性相关方法
    def add_class_attr(self, attr_name: str, attr_value: Any) -> None:
        """添加类级别属性（所有实例共享）"""
        self.class_attrs[attr_name] = attr_value
    
    def add_attr(self, attr_name: str, attr_type: str, attr_value: Any, 
                    attr_unit: str = '', attr_doc: str = '') -> None:
        """添加属性信息"""
        # 检查attr_type只能属于['inputs', 'states', 'parameters', 'outputs']
        valid_types = self.attrs.keys()
        if attr_type not in valid_types:
            raise ValueError(f"StateTemplate添加属性失败：attr_type必须是以下之一: {valid_types}")
        # 检查属性名是否已存在，如果存在则警告同时替换
        for valid_type in valid_types:
            if attr_name in self.attrs[valid_type]:
                print(f"StateTemplate添加属性警告: 属性名 '{attr_name}' 已在 '{valid_type}' 中存在，将进行替换")
        self.attrs[attr_type][attr_name] = {
            'value': attr_value,
            'unit': attr_unit, 
            'doc': attr_doc
        }
    
    def remove_attr(self, attr_type: str, attr_name: str) -> None:
        """移除属性"""
        if attr_type in self.attrs:
            if attr_name in self.attrs[attr_type]:
                del self.attrs[attr_type][attr_name]
            # 如果没有该属性则报错
            else:
                raise ValueError(f"StateTemplate移除属性错误：属性 {attr_name}不存在")
        # 如果没有该属性类型则报错
        else:
            raise ValueError(f"StateTemplate移除属性失败：无效的属性类型: {attr_type}")
    
    def set_type_default(self, class_name: str, default_config: Dict) -> None:
        """为容器内某类子状态设置默认配置。"""
        self._type_defaults[class_name] = default_config
    
    # --------------------------------- 行为相关方法
    def add_behaviours(self, behaviour_type: str, behaviours: List[Callable]) -> None:
        """添加行为"""
        # 检查行为类型，不能超出已经定义的三种
        valid_behaviour_types = self.behaviours.keys()
        if behaviour_type not in valid_behaviour_types:
            raise ValueError(f"StateTemplate添加行为失败：behaviour_type必须是以下之一 {valid_behaviour_types}")
        
        # 按照行为类型检查参数是否符合要求
        for behaviour in behaviours:
            if not callable(behaviour):
                raise TypeError("StateTemplate添加行为失败：所有行为必须是可调用对象")
            
            sig = inspect.signature(behaviour)
            params = list(sig.parameters.values())
            
            if behaviour_type in ['initialise_behaviours', 'run_behaviours']:
                if len(params) != 1 or params[0].name != 'self':
                    raise ValueError("StateTemplate添加行为失败：initialise/run_behaviours中的函数必须只接受self参数，{behaviour.__name__}有多于self的输入参数")
            else:
                # auxiliary_behaviours可以有额外参数，但至少要有一个参数
                if len(params) < 1 or params[0].name != 'self':
                    raise ValueError("StateTemplate添加行为失败：auxiliary_behaviours中的函数至少要接受self参数")
        
        # 添加至相应位置
        self.behaviours[behaviour_type].extend(behaviours)
        # 去除重复
        self.behaviours[behaviour_type] = list(dict.fromkeys(self.behaviours[behaviour_type])) # 不用set因为会打乱顺序
    
    def remove_behaviours(self, behaviour_type: str, behaviour_names: List[str]) -> None:
        """删除行为"""
        if behaviour_type not in self.behaviours:
            raise ValueError(f"StateTemplate移除行为失败：无效的行为类型: {behaviour_type}")
        # 通过函数名或描述来识别和删除行为
        behaviours_to_remove = []
        for behaviour in self.behaviours[behaviour_type]:
            # 检查函数名是否在要删除的列表中
            func_name = behaviour.__name__ if hasattr(behaviour, '__name__') else str(behaviour)
            for target_name in behaviour_names:
                if target_name in func_name:
                    behaviours_to_remove.append(behaviour)
                    break
        # 删除匹配的行为
        for behaviour in behaviours_to_remove:
            self.behaviours[behaviour_type].remove(behaviour)

    def set_behaviour_running_order(self, behaviour_running_order: List):
        """添加行为运行顺序，检查所有项是否合法。"""
        # —— 1. 收集所有合法的 attr 名称（扁平化）——
        all_attrs = set()
        for attr_list in self.attrs.values():
            all_attrs.update(attr_list)
    
        # —— 2. 收集所有已注册的 behaviour 方法 ——
        run_behaviours = [func.__name__ for func in self.behaviours['run_behaviours']]
    
        # —— 3. 逐项校验 ——
        for behaviour in behaviour_running_order:          # ← 修 bug：用单数变量
            if ':' in behaviour:
                # 格式
                parts = behaviour.split(':')
                if len(parts) != 2 or parts[0] != 'state':
                    raise ValueError(
                        f'加载失败："{behaviour}" 格式错误，应为 "state:state_name"'
                    )
                
                state_name = parts[1]
                if state_name not in all_attrs:
                    raise ValueError(
                        f'加载失败："{behaviour}" 引用的属性 "{state_name}"不存在'
                    )
            else:
                # 纯行为名称，比如 "publish" / "acquire" / 某个自定义 run 方法
                if behaviour not in run_behaviours:
                    raise ValueError(
                        f'加载失败：行为 "{behaviour}" 未在 self._behaviours["run_behaviours"] 中注册'
                    )
    
        # —— 4. 全部校验通过后再赋值 ——
        self.behaviour_running_order = behaviour_running_order
        
    # --------------------------------- 其他方法
    def add_module_level_function(self, func: Callable) -> None:
        """添加模块级函数（生成在类外部，用于 multiprocessing 等场景）"""
        if not callable(func):
            raise TypeError(f"模块级函数必须是可调用对象: {func}")
        self.module_level_functions.append(func)