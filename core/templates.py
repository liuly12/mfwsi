# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:03:19 2026

@author: leyan
"""

from typing import List, Dict, Any, Callable, Tuple, Optional
import inspect
from dataclasses import dataclass, field
import functools
import types
import core.utilities as utilities
# 
class TemplateBase:
    """开发模板基类"""
    def __init__(self):
        self._module_dependencies = {}
        self.add_module_dependencies('untilities', 'core.utilities') # 默认依赖
    # --------------------------------- 依赖相关方法
    def add_module_dependency(self, alias: str, module_path: str, module_class: str = '', init_params: dict = None):
        """注册可热替换的模块依赖"""
        self._module_dependencies[alias] = {
            'module_path': module_path,
            'module_class': module_class,
            'init_params': init_params or {}
        }
    
    def remove_module_dependencies(self, aliases: List[str]) -> None:
        """删除依赖包"""
        # 验证输入类型
        if not isinstance(aliases, list):
            raise TypeError(f"Template 依赖删除错误：要删除的aliases {aliases}必须是列表类型")
        # 移除指定依赖
        removed_deps = []
        for alias in aliases:
            if alias in self._module_dependencies:
                removed_deps.append(alias)
                del self._module_dependencies[alias]
        # 提供操作反馈
        if removed_deps:
            print(f"Template 已删除依赖: {removed_deps}")
        else:
            print("Template 删除依赖失败：未找到匹配的依赖项")
    
    # ----------------------------------- load/save to yaml
    def load_from_yaml(self, filename: str):
        pass

    def save_to_yaml(self, filename: str):
        pass   
#########################################################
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
        self.behaviours = {
                'initialise_behaviours': [],  # 每个Callable只接受self作为唯一的输入参数
                'run_behaviours': [],  # 每个Callable只接受self作为唯一的输入参数
                'auxiliary_behaviours': []  # 每个Callable可接收外源性输入参数
            }
        
        if base_class == 'State':
            self.add_module_dependency('State', 'core.state', 'State')
    
    # ---------------------------------- 属性相关方法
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
        self.behaviours[behaviour_type] = list(set(self.behaviours[behaviour_type]))
    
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
#######################################################
@dataclass
class RequestTemplate(TemplateBase):
    """request模板"""
    request_name: str
    request_type: str # 'input_enquire'/'output_order'
    self_attr: str
    to_node_type: str 
    to_node_spec: Tuple[str] # to_node_attr_name(s)/(to_node_attr_name, handler_name)
    distribute_mode: str = 'sequential'
    allocator: Optional[Callable] = None # IO_attr -> records
    collector: Optional[Callable] = None # records -> IO_attr
    auxiliary_attrs: List[str] = field(default_factory=list)
    module_dependencies: Dict[str, Any] = field(default_factory=dict) # 必须是形如self._module_dependencies[alias] = {
                                                                            #     'module_path': module_path,
                                                                            #     'module_class': module_class,
                                                                            #     'init_params': init_params or {}
                                                                            # }
    
    #关键设计原则：
    #1.作用域隔离‌：每个handler_template实例拥有‌专属的执行环境‌，通过动态创建函数副本实现
    #2.‌依赖生命周期‌
    #阶段	行为
    #首次调用	动态加载声明依赖，‌缓存至函数闭包‌
    #后续调用	直接使用闭包缓存
    #函数执行结束	‌依赖保留在闭包中‌，不主动卸载
    #模板销毁	随Python垃圾回收自动释放
    
    def __post_init__(self):
        """自动验证"""
        super().__init__()
        self.validate()

        if self.module_dependencies:
            for alias, dep_info in self.module_dependencies.items():
                self.add_module_dependency(alias, dep_info['module_path'], dep_info['module_class'], dep_info['init_params'])
                self._module_dependencies = self._load_module_dependencies(self._module_dependencies) # !!! 变为{alias: type} - 与statetemplate里面貌似类型不一致了，需要重新设计
            
            if self.allocator: 
                self.allocator = self._create_injected_method(self.allocator)
            if self.collector:
                self.collector = self._create_injected_method(self.collector)
        
        self.set_default_methods()
    
    def _create_injected_method(self, method: Callable):
        """创建自动注入依赖的函数闭包"""
        # 创建函数副本
        func_code = method.__code__
        
        # 构建新的全局命名空间（合并原始全局空间+依赖）
        new_globals = {
            **method.__globals__, 
            **self._module_dependencies
        }
        
        # 创建新函数对象
        new_func = types.FunctionType(
            code=func_code,
            globals=new_globals,  # 关键：注入依赖到全局空间
            name=method.__name__,
            argdefs=method.__defaults__,
            closure=method.__closure__
        )
        
        # 保留原始函数元数据
        return functools.wraps(method)(new_func)
    
    def validate(self):
        """验证模板配置的有效性。"""
        errors = []

        # 1. 验证 request_type
        valid_request_types = {'input_enquire', 'output_order'}
        if self.request_type not in valid_request_types:
            errors.append(f"无效的 request_type: '{self.request_type}'。有效值为: {valid_request_types}")

        # 2. 验证 to_node_spec 与 request_type 的匹配
        if self.request_type == 'input_enquire':
            # 应为属性名列表
            if not isinstance(self.to_node_spec, tuple):
                errors.append(f"当 request_type 为 'inputs' 时，to_node_spec 应为tuple，但得到 {type(self.to_node_spec)}。")
            elif not all(isinstance(item, str) for item in self.to_node_spec):
                errors.append("当 request_type 为 'inputs' 时，to_node_spec 列表中的所有元素代表to_node.state的属性，都应为字符串。")
        elif self.request_type == 'output_order':
            # 应为处理器名称字符串
            if not isinstance(self.to_node_spec, tuple):
                errors.append(f"当 request_type 为 'outputs' 时，to_node_spec 应为tuple，但得到 {type(self.to_node_spec)}。")
            elif not len(self.to_node_spec) == 2:
                errors.append(f"当 request_type 为 'outputs' 时，to_node_spec 作为tuple其长度应为2，代表对应处理的（to_node_attr_name名称， handler_name），但得到长度为{len(self.to_node_spec)}。")
                if not all(isinstance(item, str) for item in self.to_node_spec):
                    errors.append("当 request_type 为 'outputs' 时，to_node_spec 列表代表对应处理的（to_node_attr_name名称， handler_name），都应为字符串。")

        # 3. 验证 distribute_mode
        valid_distribute_modes = {'sequential', 'parallel'}
        if self.distribute_mode not in valid_distribute_modes:
            errors.append(f"无效的 distribute_mode: '{self.distribute_mode}'。有效值为: {valid_distribute_modes}")

        # 4. 验证处理器函数（如果提供）
        if self.allocator is not None and not callable(self.allocator):
            errors.append("allocator 必须是一个可调用对象（函数）。")
        if self.collector is not None and not callable(self.collector):
            errors.append("collector 必须是一个可调用对象（函数）。")

        # 如果有错误，抛出异常
        if errors:
            error_msg = f"RequestTemplate {self.request_name}验证失败:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)
            
    def set_default_methods(self):
        """对于未设置的methods添加默认方法"""
        if not self.allocator:
            method_name = 'default_'+self.request_type+'_allocator'
            self.allocator = getattr(self, method_name)
        if not self.collector:
            method_name = 'default_'+self.request_type+'_collector' # !!! 一点也不优雅!!!
            if self.request_type == 'output_order':
                method_name = 'default_'+self.distribute_mode+'_'+self.request_type+'_collector'
            self.collector = getattr(self, method_name)
        
    @staticmethod
    def default_input_enquire_allocator(attr_record_value, arc_ratio = None):
        """对于每一个input_enquire attr，默认的iomanager IO records分配至request info的方法"""
        return {attr: None for attr in attr_record_value} # attr_record_value = List[str]
    
    @staticmethod
    def default_output_order_allocator(attr_record_value, arc_ratio = None):
        """对于每一个output_order attr，默认的iomanager IO records分配至request info的方法"""
        if not arc_ratio:
            return attr_record_value
        else:
            try:
                return attr_record_value * arc_ratio # attr_record_value = Any
            except Exception as e:
                raise TypeError(f'在运行default_allocator时出错，貌似{attr_record_value}不是一个可以直接做相乘的数据类型，{e}')

    @staticmethod
    def default_input_enquire_collector(attr_record: Dict, auxiliary_attrs = None):
        """对于每一个input_enquire attr，默认的iomanager IO records聚合至IO的处理方法"""
        values = list(attr_record.values())
        if len(values) == 1:
            return utilities.recursive_copy(list(values[0].values())[0], None) # values在input_enquire下一定是dict，如果只有一个则返回一个
        else:
            raise ValueError(f'input_enquire请求多个属性{attr_record.keys()}，不适用默认collector，请重新设计collector加入request_template模板')
    
    @staticmethod
    def default_sequential_output_order_collector(attr_record: Dict, auxiliary_attrs = None):
        """对于每一个sequential output_order attr，默认的iomanager IO records聚合至IO的处理方法"""
        values = list(attr_record.values())
        return utilities.recursive_copy(values[-1], None) # 直接返回最新的record值
    
    @staticmethod
    def default_parallel_output_order_collector(attr_record: Dict, auxiliary_attrs = None):
        """对于每一个parallel output_order attr，默认的iomanager IO records聚合至IO的处理方法"""
        values = list(attr_record.values())
        return sum(values) # attr_record = {(arc_name, t): Any} 返回和

@dataclass
class HandlerTemplate(TemplateBase):
    """handler模板""" # 感觉这个跟request的区别在于这里只有需要的时候才会添加，如果没有就不会添加;request outputs是每个都要有，inputs是需要的时候有
    handler_name: str
    handler_type: str # ['input_reception'/'output_residue']
    self_attr: str
    handler: Callable # def handler_name(data, auxiliary_attrs_values): return handled_attr
    from_node_type: str = None
    accepted_info_type: str = None
    auxiliary_attrs: List[str] = field(default_factory=list)
    module_dependencies: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """自动执行字段验证"""
        super().__init__()
        self.validate()
        if self.module_dependencies:
            for alias, dep_info in self.module_dependencies.items():
                self.add_module_dependency(alias, dep_info['module_path'], dep_info['module_class'], dep_info['init_params'])
                self._module_dependencies = self._load_module_dependencies(self._module_dependencies) # 变为{alias: type} - 与statetemplate里面貌似类型不一致了，需要重新设计
            if self.handler:
                self.handler = self._create_injected_handler()
    
    def _create_injected_handler(self):
        """创建自动注入依赖的函数闭包"""
        # 创建函数副本
        func_code = self.handler.__code__
        
        # 构建新的全局命名空间（合并原始全局空间+依赖）
        new_globals = {
            **self.handler.__globals__, 
            **self._module_dependencies
        }
        
        # 创建新函数对象
        new_func = types.FunctionType(
            code=func_code,
            globals=new_globals,  # 关键：注入依赖到全局空间
            name=self.handler.__name__,
            argdefs=self.handler.__defaults__,
            closure=self.handler.__closure__
        )
        
        # 保留原始函数元数据
        return functools.wraps(self.handler)(new_func)

    def validate(self):
        """类型敏感的字段验证"""
        errors = []
        
        # 1. 验证 request_type
        valid_handler_types = {'input_reception', 'output_residue'}
        if self.handler_type not in valid_handler_types:
            errors.append(f"无效的 handler_type: '{self.handler_type}'。有效值为: {valid_handler_types}")

        if self.handler_type == 'input_reception':
            if not all([self.from_node_type, self.accepted_info_type]):
                raise ValueError("input_order类型必须设置from_node_type和accepted_info_type")
        elif self.handler_type == 'output_residue':
            if self.from_node_type or self.accepted_info_type:
                print(f'提示：output_residue handler {self.handler_name}不需要设置from_node_type及accepted_info_type，该两项将被重置')
            # 显式清理非必要字段
            self.from_node_type = '*'
            self.accepted_info_type = None
        if self.from_node_type == '*': # 只要默认node类型，就默认handler_name
            print(f'警告：由于Handler {self.handler_name}的from_node_type = \'*\'，其handler_name也被设置为\'*\'')
            self.handler_name = '*'
            
        # 验证处理器函数（如果提供）
        if self.handler is not None and not callable(self.handler):
            errors.append("handler 必须是一个可调用对象（函数）。")
        
        # 如果有错误，抛出异常
        if errors:
            error_msg = "HandlerTemplate {self.handler_name}验证失败:\n" + "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)
        
    def _check_accepted_info_type(self, request_info: Any):
        """检查输入的数据类型是否与接收的类型一致"""
        # 找出accepted_info_type
        # 如果是str就在module_dependencies里面寻找，如果不是就直接用
        if isinstance(self.accepted_info_type, str):
            accepted_info_type = self._module_dependencies[self.accepted_info_type]
        # 检验一致性
        if not isinstance(request_info, accepted_info_type):
            expected_name = getattr(accepted_info_type, '__name__', str(accepted_info_type))
            actual_name = type(request_info).__name__
            raise TypeError(
                f'Handler {self.handler_name}要求 {expected_name} 类型，但收到 {actual_name} 类型'
            )

class IOTemplate(TemplateBase):
    """IOManager类开发模板"""
    def __init__(self):
        super().__init__()
        self.request_templates = {'input_enquire': {}, 'output_order': {}}
        self.handler_templates = {'input_reception': {}, 'output_residue': {}}

    # --------------------------------- request相关设定
    def add_request_templates(self, request_templates: List[RequestTemplate]):
        """添加请求配置"""
        for request_template in request_templates:
            # 提取相关信息形成request_key便于iomanager调用
            bounded_attr = request_template.self_attr
            request_key = (request_template.to_node_type, request_template.request_name)
            # 添加到配置
            target_request_templates_set = self.request_templates[request_template.request_type]
            if bounded_attr not in target_request_templates_set:
                target_request_templates_set[bounded_attr] = {}
                target_request_templates_set[bounded_attr][request_key] = request_template
            else:
                if request_key in target_request_templates_set[bounded_attr]:
                    print(f'请求添加警告：向IOTemplate加入请求模板时请求模板{request_key}已存在，将被替换')
                target_request_templates_set[bounded_attr][request_key] = request_template
    
    def remove_request_templates(self, request_type: str, bounded_attr: str, request_keys: List[Tuple[str, str]]):
        """移除请求配置"""
        target_request_templates_set = self.request_templates[request_type]
        if bounded_attr not in target_request_templates_set:
            raise KeyError(f'请求模板移除错误：{bounded_attr}不存在与{request_type}中')
        else:
            for request_key in request_keys:
                if request_key in target_request_templates_set[bounded_attr]:
                    del target_request_templates_set[bounded_attr][request_key]
                else:
                    print(f"请求模板移除警告: 请求模板'{request_key}'不存在")
    
    # --------------------------------- handlers相关设定
    def add_handler_templates(self, handler_templates: List['HandlerTemplate']):
        """添加被动处理器配置"""
        for handler_template in handler_templates:
            bounded_attr = handler_template.self_attr
            handler_name = handler_template.handler_name
            from_node_type = handler_template.from_node_type
            handler_key = (from_node_type, handler_name)
            
            # 检查是否已经存在，存在则会被替换
            target_handlers_set = self.handler_templates[handler_template.handler_type]
            if bounded_attr not in target_handlers_set:
                target_handlers_set[bounded_attr] = {}
            else:
                if handler_key in target_handlers_set[bounded_attr]:
                    print(f'handler添加警告：向IOTemplate加入handler模板时handler模板{handler_key}已存在，将被替换')
            # 添加方法代码
            target_handlers_set[bounded_attr][handler_key] = handler_template
    
    def remove_handler_templates(self, handler_type: str, bounded_attr: str, handler_keys: List[Tuple[str, str]]):
        """移除被动处理器配置"""
        target_handler_templates_set = self.handler_templates[handler_type]
        if bounded_attr not in target_handler_templates_set:
            raise KeyError(f'handler模板移除错误：{bounded_attr}不存在与{handler_type}中')
        else:
            for handler_key in handler_keys:
                if handler_key in target_handler_templates_set[bounded_attr]:
                    del target_handler_templates_set[bounded_attr][handler_key]
                else:
                    print(f"handler移除警告: handler模板'{handler_key}' 不存在")
    
    # ------------------------------------ 收集dependencies
    def collect_module_dependencies(self):
        """将handler/request的templates里的dependencies收集更新"""
        merged_dependencies = {}
        
        # 获取所有模板的module_dependencies
        all_dependencies = []
        for template in (*self.request_templates.values().values().values(), 
                        *self.handler_templates.values().values().values()):
            all_dependencies.append(template._module_dependencies) # list of dict
        
        # 合并所有依赖字典
        for deps in all_dependencies:
            for key, value in deps.items():
                # 检查键是否已存在
                if key in merged_dependencies:
                    # 键存在但值不同 → 报错
                    if merged_dependencies[key] != value:
                        raise ValueError(f"模块依赖冲突: 键 '{key}' 已有值 '{merged_dependencies[key]}'，"
                                         f"尝试添加不同值 '{value}'")
                    # 值相同但键不同 → 报错
                    
                    # 键值完全相同 → 跳过（自动去重）
                else:
                    # 新键 → 直接添加
                    merged_dependencies[key] = value
        
        self._module_dependencies = merged_dependencies
