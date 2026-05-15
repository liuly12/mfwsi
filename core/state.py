# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:02:52 2026

@author: leyan
"""
from typing import Dict, Tuple, List, Type, Optional
import sys
from datetime import timedelta
import inspect
import core.utilities as utilities

class State:
    """状态类，完全封装，不具备自主内外沟通功能，可脱离外界输入自行运行"""

    def __init__(self, **kwargs):
        self._name = kwargs.get('name', '')
        self._attr_types = {'states': [], # 状态变量名称
                            'parameters': [], # 参数变量名称
                            'inputs': [], # 输入变量名称
                            'outputs': [] # 输出变量名称
                            }
        self._behaviours = {
                            'initialise_behaviours': [], # 初始化行为，初始化时被调用
                            'run_behaviours': [], # 每个时间步长都会被调用
                            'auxiliary_behaviours': ['publish', 'acquire'] # 事件驱动，需要调用时才会被调用
                            } # 行为
        
        self._behaviour_running_order = kwargs.get('behaviour_running_order', self._behaviours['run_behaviours']) # List
        
        # 时间与时间步长
        self.t = kwargs.get('t', None)
        self.delta_t = kwargs.get('delta_t', None)
        # 保存初始config的副本
        self._init_config = utilities.deep_copy(kwargs)

    # ---------------------------- 运行方法
    def run_behaviours(self):
        """按照run_behaviours顺序运行"""
        # 首次运行时验证状态运行顺序
        if not hasattr(self, '_states_validated'):
            # 理论上应该检查是否都属于run_behaviours
            unknown_run_behaviours = [behaviour for behaviour in self._behaviour_running_order if behaviour not in self._behaviours['run_behaviours']] # 未知run_behaviours
            if unknown_run_behaviours:
                raise ValueError(f'State {self._name}行为运行顺序中以下未被注册至run_behaviours：{unknown_run_behaviours}')
            self._states_validated = True
        
        for behaviour_name in self._behaviour_running_order:
            # 找到self.{behaviour_name}并运行
            getattr(self, behaviour_name)()
    
    # ---------------------------- 基础附属行为
    def publish(self, key: Tuple[str], bulletinboard: Dict):
        """发布属性信息到公告板"""
        # 不需要限定attr_name必须属于outputs，因为本质是general_enquire_handler
        try:
            # 获取当前实例的属性值
            attr_name = key[-1]
            attr_value = getattr(self, attr_name)
            bulletinboard[key] = attr_value
        except Exception as e:
            raise RuntimeError(f"State {self._name}发布属性 '{attr_name}' 失败: {str(e)}") from e
    
    def acquire(self, key: Tuple[str], bulletinboard: Dict, receive_attr: str):
        """从公告板获取其他状态的属性信息"""
        try:
            # 获取值并设置到当前实例
            value = bulletinboard[key]
            setattr(self, receive_attr, value)
        except Exception as e:
            raise ValueError(f"警告：State {self._name}从公告牌获取{key}信息失败: {str(e)}")
    
class ContainerState(State):
    """支持Factory动态生成的容器类State"""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._bulletinboard = {} # 公告牌
        self._info_acquire_requests = {} # 获取请求的注册信息 {receive_state_name: (publish_state_name, attr_name)}
        self._info_publish_requests = {} # 发布请求的注册信息 {publish_state_name: [attr_name]}
 
        # 动态创建状态定义存储
        self._defined_states = []

    def _create_state_instance(self, state_name: str, state_config: Dict):
        """根据状态定义递归创建实例"""
        
        # 1. 动态解析类对象
        state_class = state_config.get('_class') # str
        state_class = self._resolve_state_class(state_class) # class
        
        # 2. 获取基础初始化配置
        init_config = state_config.get('init_config', {})
        
        # 3. 补充运行时参数（通过_post_init或类似机制设置）
        # 获取运行时配置（如果存在）
        init_config['t'] = self.t
        init_config['delta_t'] = self.delta_t # 目前不支持containerstate的内部state差异化时间步长计算，后续根据需求决定是否开发

        # 5. 创建状态实例
        state_instance = state_class(
            name=state_name,
            **init_config
        ) #!!! 需要检查如果属性不符合template里面定义的属性初始值类型，要报错 - 在哪报错？？？ post_init???貌似需要，但是目前不做

        # 6. 设置为实例属性
        setattr(self, state_name, state_instance)
        self._defined_states.append(state_name)
        # 7. 添加acquire_keys
        # 注册acquire_keys（如果存在）
        acquire_keys = state_config.get('acquire_keys')
        if acquire_keys:
            self._register_acquire_keys(state_name, acquire_keys)
        
        return state_instance

    def _resolve_state_class(self, class_path: str):
        """解析点分隔的类路径（如'submodule.ClassName'）"""
        # 当前模块回退查找
        parts = class_path.split('.')
        current = sys.modules[self.__class__.__module__]
        
        # 从顶级模块开始解析
        for i, part in enumerate(parts):
            current = getattr(current, part, None)
            if current is None:
                raise ImportError(f"在{'.'.join(parts[:i])}中找不到属性: {part}")

        return current
    
    def _resolve_bulletinboard_state(self, state_name: str):
        """根据名称解析公告牌记录的状态对象（self 或嵌套 state）"""
        if state_name == self.__class__.__name__:
            return self
        if hasattr(self, state_name):
            return getattr(self, state_name)
        raise KeyError(f'State {state_name} 不存在于 ContainerState {self._name}')
    
    def _register_acquire_keys(self, state_name: str, acquire_keys: Dict):
        """注册状态间的信息获取关系"""
        if not acquire_keys:
            return
    
        self._info_acquire_requests[state_name] = acquire_keys # {(publish_state, publish_attr), receive_attr}
        receive_state = self._resolve_bulletinboard_state(state_name)
        is_self = state_name == self.__class__.__name__ # 判断是否是containerstate自己
    
        for (publish_state, publish_attr), receive_attr in acquire_keys.items():
            # ── 验证接收方 ──
            if not hasattr(receive_state, receive_attr):
                raise KeyError(
                    f'ContainerState {self._name}注册 acquire keys 失败，{state_name} 不存在属性 {receive_attr}，无法接收'
                )
            if not is_self and receive_attr not in receive_state._attr_types.get('inputs', []):
                raise ValueError(
                    f'ContainerState {self._name}注册 acquire keys 失败，State {state_name} 的 {receive_attr} '
                    f'不是 inputs 属性，不能接收查阅的信息'
                )

            # ── 注册发布请求 ──
            self._info_publish_requests.setdefault(publish_state, [])
            if publish_attr not in self._info_publish_requests[publish_state]:
                self._info_publish_requests[publish_state].append(publish_attr)
    
    def _validate_publish_keys(self):
        """验证所有publish_attrs都存在"""
        for publish_state, publish_attrs in self._info_publish_requests.items():
            # ── 验证发布方 ──
            publish_state_obj = self._resolve_bulletinboard_state(publish_state)
            for publish_attr in publish_attrs: # list
                if not hasattr(publish_state_obj, publish_attr):
                    raise KeyError(
                        f'ContainerState {self._name}注册 publish keys 失败，{publish_state} 不存在属性 {publish_attr}，无法发布'
                    )
                # 初始化bulletinboard
                publish_state_obj.publish((publish_state, publish_attr), self._bulletinboard)
   
    def _validate_behaviour_running_order(self):
        """验证运行顺序列表是否完整包含states"""
        # 筛选self._behaviour_running_order里面的所有tuple， 并提取tuple[1]出来整合为list
        ordered_states = []
        for behaviour_name in self._behaviour_running_order:
            if ':' in behaviour_name:
                # 调用state的run_behaviours
                ordered_states.append(behaviour_name.split(':')[1])
            else:
                # 检查behaviour的源代码，里面不能包含run_behaviour()字样，否则报错
                # 尝试获取源代码
                try:
                    method = getattr(self, behaviour_name)
                    if callable(method):
                        source = inspect.getsource(method)
                    else:
                        raise ValueError(f'ContainerState {self._name}的运行行为顺序中的{behaviour_name}不是可调用的python方法，请检查')
                except (TypeError, OSError):
                    # 内置方法、C 扩展、lambda 等无法获取源代码，跳过检查
                    print(f'警告：未能获取ContainerState {self._name}的运行行为顺序中的{behaviour_name}方法的源代码，跳过检查')
                    return
                
                # 检查是否包含直接调用 run_behaviour 的代码
                if '.run_behaviours()' in source or '.run_behaviours(' in source:
                    raise ValueError(
                        f"ContainerState {self._name} 的行为 '{behaviour_name}' 源代码中包含了直接调用"
                        f"State.run_behaviours() 的语句，这是被禁止的。"
                        f"请通过 _behaviour_running_order 统一编排所有状态的执行顺序，"
                        f"使用 'state_name:run_behaviours()' 格式声明。"
                    )

        # 检查是否有未定义的状态出现在运行顺序中
        undefined_in_order = set(ordered_states) - set(self._defined_states)
        if undefined_in_order:
            raise ValueError(f"ContainerState {self._name}运行顺序中包含未定义的状态: {undefined_in_order}")
        
        # 检查是否有已定义的状态未出现在运行顺序中（可选，根据需求决定是否报错）
        # 如果希望所有定义的状态都必须有运行顺序，可以取消注释以下代码
        undefined_in_definitions = set(self._defined_states) - set(ordered_states)
        if undefined_in_definitions:
            print(f"警告：ContainerState {self._name}以下属性已定义为State但未指定运行顺序: {undefined_in_definitions}")
        
    def run_behaviours(self):
        """运行行为（增强版）：运行子组件"""
        # 首次运行时验证状态运行顺序
        if not hasattr(self, '_states_validated'):
            self._validate_behaviour_running_order()
            self._validate_publish_keys()
            self._states_validated = True
        
        for behaviour_name in self._behaviour_running_order:
            # state.run_behaviours
            if ':' in behaviour_name:
                state_name = behaviour_name.split(':')[1]
                state = getattr(self, state_name)

                # 1. 获取信息
                if state._name in self._info_acquire_requests:
                    acquire_requests = self._info_acquire_requests[state._name]
                    for acquire_key, receive_attr in acquire_requests.items():
                        acquire_state_name, acquire_attr = acquire_key
                        state.acquire((acquire_state_name, acquire_attr), bulletinboard=self._bulletinboard, receive_attr=receive_attr)
                    
                # 2. 运行
                state.run_behaviours()
                
                # 3. 发布信息
                if state._name in self._info_publish_requests:
                    for publish_attr in self._info_publish_requests[state._name]:
                        state.publish((state_name, publish_attr), self._bulletinboard)
                
                state.t += timedelta(seconds = state.delta_t) #!!! 时间处理不够优雅，在不同层级出现
            # 普通run_behaviours
            else:
                # 1. 获取信息
                if self.__class__.__name__ in self._info_acquire_requests:
                    acquire_requests = self._info_acquire_requests[self.__class__.__name__]
                    for acquire_key, receive_attr in acquire_requests.items():
                        acquire_state_name, acquire_attr = acquire_key
                        self.acquire((acquire_state_name, acquire_attr), bulletinboard=self._bulletinboard, receive_attr=receive_attr)
                    
                getattr(self, behaviour_name)()
                
                # 检查自己的属性是否需要publish，如果有的话publish
                if self.__class__.__name__ in self._info_publish_requests:
                    for publish_attr in self._info_publish_requests[self.__class__.__name__]:
                        self.publish((self.__class__.__name__, publish_attr), self._bulletinboard)

    def _update_all_state_t(self):
        """所有state属性的t同频""" # delta_t 已经在建立state实例的时候同频了，见self._create_state_instance()
        for state_name in self._defined_states:
            state = getattr(self, state_name)
            state.t = self.t