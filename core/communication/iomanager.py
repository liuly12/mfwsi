# -*- coding: utf-8 -*-
"""
Created on Mon Jan  5 10:19:44 2026

@author: leyan
"""
from core.state import State
from dataclasses import dataclass
from typing import Dict, List, Tuple, Any
from core.templates import HandlerTemplate, RequestTemplate, IOTemplate
import core.utilities as utilities
from datetime import timedelta

@dataclass
class Request:
    """信息交互请求类"""
    _type: str # 'input_enquire'/'output_order'
    self_attr: str
    target_attr_handler: Tuple[str] # (attr, handler)
    valid_until: str
    info: Any
    feedback: Any = None

class RequestTemplateExpanded:
    """模板实例包装器（隔离状态）""" #!!! 真的有必要设计这个吗？能不能有更优雅的不用这么多的类？
    __slots__ = ('core', 'arcs', 'arc_ratios')  # 显式声明可扩展属性
    
    def __init__(self, core: RequestTemplate):
        self.core = core  # 共享不可变核心
        self.arcs: List[str] = []  # 实例专属状态
        self.arc_ratios: Dict = {} 
    
    def __getattr__(self, name):
        """委托访问核心属性"""
        return getattr(self.core, name)

class IOManager:
    """信息进出管理类"""

    def __init__(self, state: 'State', io_template: 'IOTemplate'):
        self.state = state
        
        # 进出入实时变量
        self.inputs = {attr: None for attr in self.state._attr_types['inputs']}
        self.outputs = {attr: None for attr in self.state._attr_types['outputs']}
        for bc_attr_type in ['inputs', 'outputs']:
            self.update_IO_from_state(bc_attr_type)
        
        # 每个时间步长结束时的重置变量状态 - 需要深度拷贝
        self.inputs_endtimestep = {attr: utilities.deep_copy(getattr(self.state, attr)) for attr in self.state._attr_types['inputs']} # 默认初始值
        self.outputs_endtimestep = {attr: utilities.deep_copy(getattr(self.state, attr)) for attr in self.state._attr_types['outputs']}
        
        # 进出入实时变量记录（分arc）
        self.input_records = {attr: {} for attr in self.state._attr_types['inputs']} # {(arc_name, t): value}
        self.output_records = {attr: {} for attr in self.state._attr_types['outputs']}
        # 进出入处理函数
        self.request_templates = {'input_enquire': {attr: {} for attr in self.state._attr_types['inputs']}, 'output_order': {attr: {} for attr in self.state._attr_types['outputs']}}  # 输入输出信息请求
        self.handler_templates = {'input_reception': {attr: {} for attr in self.state._attr_types['inputs']}, 'output_residue': {attr: {} for attr in self.state._attr_types['outputs']}}  # 输入输出信息请求
        self._request_templates_lib = {'input_enquire': {attr: {} for attr in self.state._attr_types['inputs']}, 'output_order': {attr: {} for attr in self.state._attr_types['outputs']}}  # 模板生成器库
        self._handler_templates_lib = {'input_reception': {attr: {} for attr in self.state._attr_types['inputs']}, 'output_residue': {attr: {} for attr in self.state._attr_types['outputs']}}  # 模板生成器库

        if io_template:
            self._load_from_template(io_template)
            
        self.connected_arcs = {'receiving': {},
                               'sending': {}
                               }
    
    # ------------------------------ 连接时添加请求模板
    def _load_from_template(self, io_template: IOTemplate):
        """加载模板至对应lib""" 
        for template_class in ['request_templates', 'handler_templates']:
            io_template_set = getattr(io_template, template_class)
            iomanager_template_lib = getattr(self, '_'+template_class+'_lib')
            for template_type in io_template_set.keys():
                for attr in io_template_set[template_type].keys():
                    # 检查bc_attr是否存在于state中
                    if attr not in iomanager_template_lib[template_type]:
                        raise KeyError(f'IO模板加载错误：{template_class}类的{template_type}模板中属性{attr}未见于iomanager中，应包含于{iomanager_template_lib[template_type].keys()}')
                    else:
                        iomanager_template_lib[template_type][attr] = io_template_set[template_type][attr]
        
    # ------------------------------ 注册并预处理请求生成信息
    def register_arcs(self):
        """基于连接的arcs准备requests/handlers"""
        print(f'------------------为Node {self.state._name}注册iomanager的requests：')
        # 1. requests
        arcs_with_requests = []
        # 检查请求库
        for request_type, bounded_attr_templates in self._request_templates_lib.items(): # {request_type: {bounded_attr: request_template}}
            for bounded_attr, request_key_templates in bounded_attr_templates.items():
                for request_key, request_template in request_key_templates.items():
                    request_template = RequestTemplateExpanded(request_template) # 重新实例化，确保不同的iomanager不共享同一requesttemplate实例
                    to_node_spec = request_template.to_node_spec
                    TEMPLATE_LOADED = False # 标识是否被加载
                    for arc_name, arc in self.connected_arcs['sending'].items():
                        # 检查arc方向与to_node情况（不用验证from_node因为是sending arcs）
                        to_node = arc.to_node
                        if to_node._type == request_template.to_node_type:
                            # 进一步检查to_node设置情况
                            if request_type == 'input_enquire':
                                # to_node_spec即为attrs，逐一检查所enquire的attrs是否都存在于state里面
                                to_node_state_all_attrs = [attr for sublist in list(to_node.state._attr_types.values()) for attr in sublist] + ['_name', 't', 'delta_t'] # 嵌套列表扁平化
                                mis_attrs = [attr for attr in to_node_spec if attr not in to_node_state_all_attrs]
                                if mis_attrs:
                                    raise KeyError(f'{request_type}请求模板预设的属性查阅信息{mis_attrs}在Node {to_node.name}中并不存在，请检查模板设置')
                            elif request_type == 'output_order':
                                # to_node_spec即为(to_node_attr, handler)，检查
                                to_node_attr, handler_name = to_node_spec
                                if (self.state.__class__.__name__, handler_name) not in to_node.iomanager._handler_templates_lib['input_reception'][to_node_attr]:
                                    print(f'警告：{request_type}请求模板预设的to_node_handler {to_node_spec}未见于{to_node}.iomanager._handler_templates_lib[{to_node_attr}]库中，将自动转入默认handler (\'*\')')
                            # 添加arcs并完成注册
                            request_template.arcs.append(arc.name)
                            self.request_templates[request_type][bounded_attr][request_key] = request_template
                            TEMPLATE_LOADED = True
                            arcs_with_requests.append(arc_name)
                    if TEMPLATE_LOADED:
                        # arc_ratios的设置
                        for arc_name in request_template.arcs:
                            attr_arc_ratio = self.connected_arcs['sending'][arc_name].ratios.get(bounded_attr, None)
                            request_template.arc_ratios[arc_name] = attr_arc_ratio
                        # 初步设置完毕后，检查并后处理
                        if request_type == 'output_order' and request_template.distribute_mode == 'parallel': # 'input_enquire'默认没有arc_ratio
                            # 检查是否所有ratio都不是None：
                            # 如果distribute_mode == 'parallel'，而所有的ratio都是None，则均分
                            if all(value is None for value in request_template.arc_ratios.values()):
                                # 所有值都是 None：均分 1
                                value = 1 / len(request_template.arc_ratios)
                                request_template.arc_ratios = {k: value for k in request_template.arc_ratios.keys()}
                            else:
                                # 部分值为 None 或全部非 None
                                # 如果部分值为 None，将 None 替换为 1；如果全部非 None，保持原样
                                request_template.arc_ratios = {k: 1 if v is None else v for k, v in request_template.arc_ratios.items()}

                # 需要检查如果两个request_template除了distribute_mode之外from_node_type/to_node_type/to_node_spec都一样则需要警告说只能从两种模式中手动选一种模式
                # 使用集合来检测重复的组合
                unique_combinations = set()
                duplicates = []
                for template in self.request_templates[request_type][bounded_attr].values():
                    # 创建组合键（排除distribute_mode）
                    combination = (template.self_attr, 
                                   template.to_node_type, 
                                   template.to_node_spec)
                    if combination in unique_combinations:
                        duplicates.append(combination)
                    else:
                        unique_combinations.add(combination)
                if duplicates:
                    print(f"警告：发现{bounded_attr}的request templates出现{len(duplicates)}个重复的组合，这些组合的self_attr、to_node_type、to_node_spec完全相同")
                    print("很大概率是重复requests（如不同的distribute_mode），建议手动检查后只选择一种")
        
        # 检查arcs_with_requests与connected_arcs，有差别的就说connected了但是没有request与其相匹配
        connected_arc_names = set(self.connected_arcs['sending'].keys())
        arcs_with_requests_set = set(arcs_with_requests)
        unmatched_arcs = connected_arc_names - arcs_with_requests_set
        if unmatched_arcs:
            print(f"警告：Node {self.state._name}未找到任何适用于 {unmatched_arcs} 的请求")
        
        # 2. handlers
        print(f'------------------为Node {self.state._name}注册iomanager的handlers：')
        # input reception
        for arc_name, arc in self.connected_arcs['receiving'].items(): # 没有receiving arcs连接就丝毫没有任何handler，是合理的（初筛）
            # input handlers
            from_node_type = arc.from_node._type
            for input_attr in self.inputs.keys():
                # 获取lib里面对应的handler_template集
                handler_templates_attr = self._handler_templates_lib['input_reception'].get(input_attr, None)
                if handler_templates_attr:
                    # 在集里面寻找对应from_node的模板
                    for handler_key, handler_template in handler_templates_attr.items():
                        if from_node_type == handler_key[0]:
                            self.handler_templates['input_reception'][input_attr][handler_key] = handler_template
                # 添加默认
                self.handler_templates['input_reception'][input_attr][('*', '*')] = handler_templates_attr.get(('*', '*'), None)
                if not self.handler_templates['input_reception'][input_attr][('*', '*')]:
                    default_handler_template = HandlerTemplate(
                                                                handler_name = '*',
                                                                handler_type = 'input_reception',
                                                                self_attr = input_attr,
                                                                from_node_type = '*',
                                                                accepted_info_type = 'NoneType', # 暂时跳过检查，正解应为type(self.inputs[input_attr]).__name__, 但是对于新的类（如waterparcel）会报错，需要额外添加dependencies，但是又没有默认的方法添加
                                                                auxiliary_attrs = [],
                                                                handler = HandlerTemplate.default_input_reception_handler,
                                                                )
                    self.handler_templates['input_reception'][input_attr][('*', '*')] = default_handler_template

        # output handlers
        outputs_with_default_residue_handlers = []
        for output_attr in self.outputs.keys():
            # 获取lib里面对应的handler_template集
            handler_templates_attr = self._handler_templates_lib['output_residue'].get(output_attr, None)
            if handler_templates_attr:
                self.handler_templates['output_residue'][output_attr] = handler_templates_attr
            # 没有的话补上默认的并报告
            else:
                default_handler_template = HandlerTemplate(
                                                            handler_name = 'default_'+output_attr+'_residue_handler',
                                                            handler_type = 'output_residue',
                                                            self_attr = output_attr,
                                                            from_node_type = None,
                                                            accepted_info_type = None,
                                                            auxiliary_attrs = [],
                                                            handler = HandlerTemplate.default_output_residue_handler
                                                            )
                self.handler_templates['output_residue'][output_attr] = default_handler_template
                outputs_with_default_residue_handlers.append(output_attr)
        if outputs_with_default_residue_handlers:
            print(f'提示：Outputs属性{outputs_with_default_residue_handlers}没有用户设置的residue处理handlers，任何feedback将被忽略')

        # input request-handler冲突检验
        handler_input_attrs = set([input_attr for input_attr, handler_set in self.handler_templates['input_reception'].items() if handler_set]) # 拥有handlers的，没有的话就没有receiving arcs
        handler_input_attrs_specific = set([input_attr for input_attr, handler_set in self.handler_templates['input_reception'].items() if handler_set if set(list(handler_set.keys())) - set([('*', '*')])]) # 除去默认的handler, 得到拥有特殊handler的input_attrs
        request_input_attrs = set([input_attr for input_attr, request_set in self.request_templates['input_enquire'].items() if request_set])
        # 计算交集 - 如果有交集则报错
        intersection = handler_input_attrs_specific & request_input_attrs
        if intersection:
            print(f"!!![IOWARNING]: Node {self.state._name}iomanager输入属性在被动接收和主动发送中存在冲突: {intersection}既有request又有非默认handler，理论上不可兼有，除非两者修改统一变量的不同部分，请仔细检查！！！")
        # 总结输出
        no_handler_input_attrs = set([input_attr for input_attr, handler_set in self.handler_templates['input_reception'].items() if not handler_set and input_attr not in request_input_attrs])
        print(f'注册结果显示：在所有输入属性中，每时间步长，被动接受的有{handler_input_attrs}(其中有非默认handler的有{handler_input_attrs_specific})，主动发送的有{request_input_attrs}，毫无互动的有{no_handler_input_attrs}')

    
    
    # ------------------------------ 生成/发送请求
    def update_IO_from_state(self, bc_attr_type: str):
        """基于state更新IO"""
        if bc_attr_type not in ['inputs', 'outputs']:
            raise KeyError(f'无效的边界属性类型{bc_attr_type}，应属于["inputs", "outputs"]')
        IO = getattr(self, bc_attr_type)
        for attr in IO:
            IO[attr] = utilities.deep_copy(getattr(self.state, attr), None) # 不会出现不同的attr，因为初始化的时候已经验证过了 # 深度拷贝
    
    def update_state_from_IO(self, bc_attr_type: str):
        """基于state更新IO"""
        if bc_attr_type not in ['inputs', 'outputs']:
            raise KeyError(f'无效的边界属性类型{bc_attr_type}，应属于["inputs", "outputs"]')
        IO = getattr(self, bc_attr_type)
        if bc_attr_type == 'inputs':
            for attr in IO:
                setattr(self.state, attr, utilities.deep_copy(IO[attr], None))  # 不会出现不同的attr，因为初始化的时候已经验证过了
        elif bc_attr_type == 'outputs':
            for attr in IO:
                io_output_attr = IO[attr]
                handler_template = self.handler_templates['output_residue'][attr]#[('*', '*')]
                auxiliary_state_attrs = {auxiliary_attr: getattr(self.state, auxiliary_attr) for auxiliary_attr in handler_template.auxiliary_attrs}
                handler = handler_template.handler
                auxiliary_state_attrs = handler(io_output_attr, auxiliary_state_attrs)
                for attr, attr_value in auxiliary_state_attrs.items():
                    setattr(self.state, attr, attr_value)
    
    def dispatch_requests(self, request_type: str):
        """生成并向arc发送请求"""  
        # 基于State更新IO
        bc_attr_type = request_type.split('_')[0]+'s' # 'input_enquire'/'output_order' transform into 'input'/'output'
        
        # 生成并发送
        for attr, request_templates in self.request_templates[request_type].items():
            for request_key, request_template in request_templates.items():
                distribute_mode = request_template.distribute_mode
                allocator = request_template.allocator
                collector = request_template.collector
                arc_ratios = request_template.arc_ratios

                attr_records = getattr(self, bc_attr_type.rstrip('s')+'_records')[attr] # 会自动更新 # 被动更新的与主动查询的不会交叉，所以不会出现collector处理被动更新的情况
                auxiliary_attrs = self._general_enquire(request_template.auxiliary_attrs)
                for arc_name in request_template.arcs:
                    target_attr = getattr(self, bc_attr_type)[attr] # 每次更新
                    
                    arc_ratio = arc_ratios[arc_name]
                    # 基于IO初始化records并生成request
                    if request_type == 'input_enquire':
                        info = request_template.to_node_spec
                        target_attr_handler = (info, '_general_enquire')
                    if request_type == 'output_order':
                        info = utilities.deep_copy(target_attr, None)
                        target_attr_handler = request_template.to_node_spec
                    info = allocator(info, auxiliary_attrs, arc_ratio)
                    request = Request(_type = request_type,
                                      self_attr = request_template.self_attr,
                                      info = info,
                                      target_attr_handler = target_attr_handler,
                                      valid_until = self.state.t + timedelta(seconds = self.state.delta_t))
                    # arc传送并更新获得feedback储存至records里
                    arc = self.connected_arcs['sending'][arc_name]
                    arc.deliever_request(request)
                    if distribute_mode == 'sequential':
                        # 从records即时更新至exchange
                        auxiliary_attrs = self._general_enquire(request_template.auxiliary_attrs)
                        target_attr_after_feedback = collector(attr_records, auxiliary_attrs)
                        #!!! 貌似应该检查类型是否一致
                        
                        if target_attr_after_feedback: #!!! 目前只是检查是否为None
                            getattr(self, bc_attr_type)[attr] = target_attr_after_feedback # 更新原字典值
                if distribute_mode == 'parallel':
                    # 所有arcs全部运行完毕后从records更新至exchange
                    auxiliary_attrs = self._general_enquire(request_template.auxiliary_attrs)
                    target_attr_after_feedback = collector(attr_records, auxiliary_attrs)
                    #!!! 貌似应该检查类型是否一致
                    
                    if target_attr_after_feedback: #!!! 目前只是检查是否为None
                        getattr(self, bc_attr_type)[attr] = target_attr_after_feedback # 更新原字典值

    def handle_request(self, arc_name: str, from_node_type: str, request: Request):
        """处理请求"""
        request_type = request._type
        if request_type == 'input_enquire':
            request.feedback = self._general_enquire(request.info)

        if request_type == 'output_order':
            target_attr, target_handler = request.target_attr_handler
            # 查找合适的handler
            handler_key = (from_node_type, target_handler) # from_node_type是必须的吗？
            if handler_key in self.handler_templates['input_reception'][target_attr]:
                target_handler_template = self.handler_templates['input_reception'][target_attr][handler_key]
            else:
                target_handler_template = self.handler_templates['input_reception'][target_attr][('*', '*')] # 使用默认handlers
            target_handler = target_handler_template.handler
            target_attr_value = self.inputs[target_attr]
            auxiliary_attrs = self._general_enquire(target_handler_template.auxiliary_attrs)
            # 首先检验request.info是否符合template里面定义的接收数据的形式
            target_handler_template._check_accepted_info_type(request.info)
            # 通过后调用handler处理
            target_attr_value, request = target_handler(target_attr_value, request, auxiliary_attrs)
            self.inputs[target_attr] = target_attr_value  # 更新
            self.input_records[target_attr][(arc_name, request.valid_until)] = utilities.deep_copy(target_attr_value, None) # 复制后更新
            
            # # 打印
            # if 'river' in self.state._name:
            #     print(f'接收时间：{self.state.t}')
            #     record = self.input_records[target_attr][(arc_name, request.valid_until)]
            #     if isinstance(record, dict):
            #         for k, v in record.items():
            #             if hasattr(v, 'volume'):
            #                 print(f"  [{self.state._name}] input_records[{target_attr}][{arc_name}][{k}].volume = {v.volume}")
            #     elif hasattr(record, 'volume'):
            #         print(f"  [{self.state._name}] input_records[{target_attr}][{arc_name}].volume = {record.volume}")
                
        return request
    
    def record_request_feedback(self, arc_name: str, self_attr: str, request: Request):
        """记录feedback请求"""
        target_attr_record = getattr(self, request._type.split('_')[0]+'_records')[self_attr]
        target_attr_record[(arc_name, request.valid_until)] = request.feedback
        
    def _general_enquire(self, attrs: List[str]):
        """提供request需求的属性信息，被每个arc调用"""
        feedback = {}
        for attr in attrs:  # 使用正确的参数名
            # 判断属性是否属于inputs或outputs类型
            is_exchange_attr = False
            for bc_attr_type in ['inputs', 'outputs']:
                if attr in self.state._attr_types[bc_attr_type]:
                    is_exchange_attr = True
                    # 安全获取计划交换值
                    value = getattr(self, bc_attr_type)[attr]
                    break
            if not is_exchange_attr:
                # 对于非inputs/outputs属性，直接从state中获取
                value = getattr(self.state, attr)
            # 对获取的值进行深度复制，确保共享空间的独立性
            feedback[attr] = utilities.deep_copy(value, None)
        return feedback
    
    def change_io_endtimestep(self, bc_attr_type: str, attr_values: Dict):
        """修改每一时间步长io变量的重置状态""" # 暂未正式启用至标准流程
        to_be_changed = getattr(self, bc_attr_type+'_endtimestep')
        for attr, value in attr_values.items():
            if attr not in to_be_changed:
                raise KeyError(f'更改endtimestep时发现与原属性未有的属性名称{attr}')
            else:
                if type(value) != type(to_be_changed[attr]):
                    raise KeyError(f'更改endtimestep时发现与{attr}原属性类型不一致的属性值')
        to_be_changed.update(attr_values)
    
    def IO_reset(self):
        """在每个时间步长开始时重置输入输出状态"""
        # 清除过期 records
        for attr, records in self.input_records.items():
            for key in list(records.keys()):
                valid_until = key[-1] if isinstance(key, tuple) and len(key) >= 2 else None
                if valid_until and valid_until <= self.state.t:
                    del records[key]
        
        # 检查排序：是否按 valid_until 降序（晚过期→早过期）
        for attr, records in self.input_records.items():
            if len(records) > 1:
                keys = list(records.keys())
                valid_untils = [k[-1] for k in keys if isinstance(k, tuple) and len(k) >= 2]
                if valid_untils != sorted(valid_untils, reverse=True):
                    print(f"警告: Node {self.state._name}的 iomanager里面的 {attr} 的 input_records {self.input_records[attr].keys()} 未按到期时间 valid_until 降序排列，可能导致后续交互混乱")
        
        self.output_records = {attr: {} for attr in self.state._attr_types['outputs']} # 暂时全部清除
        
        # 重置self.io
        # inputs 重置为最后一个 record（即有效期最早的那个）
        for attr, records in self.input_records.items():
            if records:
                last_key = list(records.keys())[-1]  # 降序排列后最后一个 = 有效期最早
                self.inputs[attr] = utilities.deep_copy(records[last_key], None)
            else:
                self.inputs[attr] = utilities.deep_copy(self.inputs_endtimestep[attr], None)
        
        self.outputs = utilities.deep_copy(self.outputs_endtimestep, None) # 暂时重置至初始状态