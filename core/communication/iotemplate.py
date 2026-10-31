# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:03:19 2026

@author: leyan
"""

from typing import List, Dict, Any, Callable, Tuple, Optional
from dataclasses import dataclass, field
import core.utilities as utilities
from core.templates.templatebase import TemplateBase
import builtins

#关键设计原则：
#1.作用域隔离‌：每个template内的方法（allocator/collector/handler）实例拥有‌专属的执行环境‌，通过动态创建函数副本实现
#2.‌依赖生命周期‌
#阶段	行为
#首次调用	动态加载声明依赖，‌缓存至函数闭包‌
#后续调用	直接使用闭包缓存
#函数执行结束	‌依赖保留在闭包中‌，不主动卸载
#模板销毁	随Python垃圾回收自动释放

@dataclass
class RequestTemplate(TemplateBase):
    """request模板"""
    request_name: str
    request_type: str # 'input_enquire'/'output_order'
    self_attr: str # 关联于自我属性
    to_node_type: str # 接收request的node类型
    to_node_spec: Tuple[str] # 对于input_enquire：to_node_attr_name(s)/对于output_order：(to_node_attr_name, handler_name)
    distribute_mode: str = 'sequential' # 'sequential' 或 'parallel'
    allocator: Optional[Callable] = None # IO_attr -> records
    collector: Optional[Callable] = None # records -> IO_attr
    auxiliary_attrs: List[str] = field(default_factory=list) # allocator/collector需要参与运算的自我属性（但不能被更改）
    dependencies: List[Tuple[str, str, str]] = field(default_factory=list)  # 额外的模块依赖

    def __post_init__(self):
        """自动验证"""
        super().__init__()
        # 注册依赖项
        for dep in self.dependencies:
            alias, module_path = dep[:2]
            class_name = dep[2] if len(dep) == 3 else ''
            self.dep_manager.register(alias, module_path, class_name)
        # 验证
        self.validate()

        # 通过依赖管理器注入
        if self.allocator:
            self.allocator = self.dep_manager.inject_to(self.allocator)
        if self.collector:
            self.collector = self.dep_manager.inject_to(self.collector)        
        self.set_default_methods()
    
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
    def default_input_enquire_allocator(attr_record_value, auxiliary_attrs = None, arc_ratio = None):
        """对于每一个input_enquire attr，默认的iomanager IO records分配至request info的方法"""
        return {attr: None for attr in attr_record_value} # attr_record_value = List[str]
    
    @staticmethod
    def default_output_order_allocator(attr_record_value, auxiliary_attrs = None, arc_ratio = None):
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
        values = list(attr_record.values()) # attr_records = {(from_node_name, time): {attr_name: value}}
        if len(values) == 1:
            return utilities.deep_copy(list(values[0].values())[0], None) # values在input_enquire下一定是dict，如果只有一个则返回一个
        else:
            raise ValueError(f'input_enquire请求多个属性{attr_record.keys()}，不适用默认collector，请重新设计collector加入request_template模板')
    
    @staticmethod
    def default_sequential_output_order_collector(attr_record: Dict, auxiliary_attrs = None):
        """对于每一个sequential output_order attr，默认的iomanager IO records聚合至IO的处理方法"""
        values = list(attr_record.values())
        return utilities.deep_copy(values[-1], None) # 直接返回最新的record值
    
    @staticmethod
    def default_parallel_output_order_collector(attr_record: Dict, auxiliary_attrs = None):
        """对于每一个parallel output_order attr，默认的iomanager IO records聚合至IO的处理方法"""
        values = list(attr_record.values())
        #!!! 如果values里面有None怎么办？默认报错还是警告？
        if any(v is None for v in values):
            return None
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
    dependencies: List[Tuple[str, str, str]] = field(default_factory=list)  # 额外的模块依赖

    def __post_init__(self):
        """自动执行字段验证"""
        super().__init__()
        # （重新）加载依赖项
        for dep in self.dependencies:
            alias, module_path = dep[:2]
            class_name = dep[2] if len(dep) == 3 else ''
            self.dep_manager.register(alias, module_path, class_name)
        # 验证
        self.validate()
        # 如果需要延迟注入，只声明不执行
        if self.handler:
            self.handler = self.dep_manager.inject_to(self.handler)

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
        if self.accepted_info_type != 'NoneType': #!!! 如果是NoneType就不检查，因为没有意义 —— 也就是说，如果设定为NoneType，就在后续handle request的时候不会检查变量类型
            # ---- 第一层 try：先试内置类型 ----
            try:
                accepted_info_type = getattr(builtins, self.accepted_info_type)
            except AttributeError:
                # ---- 第二层 try：再试依赖管理器 ----
                try:
                    loaded_dependencies = self.dep_manager._load_dependencies()
                    accepted_info_type = loaded_dependencies[self.accepted_info_type]
                except KeyError:
                    raise ValueError(
                        f"属性{self.self_attr} 对应的Handler '{self.handler_name}' 对应的变量 {self.self_attr} 声明的类型标识 '{self.accepted_info_type}' "
                        f"既不是 Python 内置类型，也未在模块依赖中找到。"
                    )
            # 检验一致性
            if not isinstance(request_info, accepted_info_type):
                expected_name = getattr(accepted_info_type, '__name__', str(accepted_info_type))
                actual_name = type(request_info).__name__
                raise TypeError(
                    f'Handler {self.handler_name} 对应的变量 {self.self_attr} 要求 {expected_name} 类型，但收到 {actual_name} 类型'
                )
    
    @staticmethod 
    def default_input_reception_handler(input_attr, request, auxiliary_attrs = None):
        """默认input接收handler"""
        input_attr = request.info
        request.feedback = None
        return input_attr, request
    
    @staticmethod
    def default_output_residue_handler(io_output_attr, auxiliary_state_attrs):
        """默认residue不处理"""
        return {}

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
