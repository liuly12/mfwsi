from core.iomanager import Request
from typing import Tuple, Dict, List

class Arc:
    """Arc"""

    def __init__(self, from_node = 'Node', to_node = 'Node', ratios: {'attr_name': float} = {}, exclude_requests_self_attr: List = []): # ratios 一定是from_node的attr_name
        if from_node._type == to_node._type and from_node.name == to_node.name:
            raise ValueError('Arc初始化失败，from_node与to_node是同一node {from_node._type, from_node.name}，请检查')
        self.from_node = from_node
        self.to_node = to_node        
        self.name = self.from_node.name+'-to-'+self.to_node.name
        
        self._validate_ratios(ratios)
        self.ratios = ratios
        self.exclude_requests_self_attr = exclude_requests_self_attr  # ← 新增

    def _validate_ratios(self, ratios: Dict):
        """验证ratios"""
        # 检查 ratios 是否为字典
        if not isinstance(ratios, dict):
            raise TypeError(f"Arc {self.name} ratios必须是一个字典。")
    
        # 1. 验证值类型
        for attr_name, ratio in ratios.items():
            if not isinstance(ratio, (int, float)):
                raise TypeError(f"Arc {self.name} ratios的键 '{attr_name}' 对应的比例值必须是整数或浮点数，当前类型为 {type(ratio)}。")
    
        # 2. 验证键的有效性
        # 假设 self.from_node.iomanager.outputs 是一个可迭代对象（如列表、集合或字典的键视图）
        valid_attrs = self.from_node.iomanager.outputs  # 例如，这是一个列表 ['output1', 'output2', ...]
        for attr_name in ratios.keys():
            if attr_name not in valid_attrs:  #
                raise ValueError(f"Arc {self.name} ratios的键 '{attr_name}' 不在有效的输出列表 {valid_attrs} 中。")
        
    def deliever_request(self, request: 'Request'):
        """发送请求"""
        # 过滤：跳过被排除的 request
        if request.self_attr in self.exclude_requests_self_attr:
            return
        
        request = self.to_node.iomanager.handle_request(self.name, self.from_node._type, request)
        if self.name == 'lstm-to-river':
            print(request.t, 
                  request.feedback['outflow'].volume
                  )
        self.from_node.iomanager.record_request_feedback(self.name, request.self_attr, request)