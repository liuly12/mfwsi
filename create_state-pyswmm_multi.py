# -*- coding: utf-8 -*-
"""
Created on Tue Jun  2 10:46:50 2026

@author: leyan
"""

from core.templates import StateTemplate
from core.factory import StateBuilder

# ====================================================================
# 2. PySWMM_Node ContainerState
#    管理多个 PySWMM_Engine 子 State
#    每个引擎在独立子进程中运行
# ====================================================================
statetemplate = StateTemplate(
    class_name='PySWMM_Node',
    base_class='ContainerState'
)

# ----- 核心参数 -----
statetemplate.add_attr(
    attr_name='routing_step', attr_type='parameters',
    attr_value=300.0, attr_unit='s', attr_doc='路由步长（秒）'
)
statetemplate.add_attr(
    attr_name='_sim_end_time', attr_type='parameters',
    attr_value=None, attr_unit='-', attr_doc='模拟结束时间'
)

# ----- Inputs -----
statetemplate.add_attr(
    attr_name='rainfall', attr_type='inputs',
    attr_value={}, attr_unit='mm/h', 
    attr_doc='降雨输入：{engine_name: {gage_id: value}}'
)
statetemplate.add_attr(
    attr_name='inflow', attr_type='inputs',
    attr_value={}, attr_unit='m³/s', 
    attr_doc='入流输入：{engine_name: {node_id: value}}'
)

# ----- Outputs -----
statetemplate.add_attr(
    attr_name='total_outflow_volume', attr_type='outputs',
    attr_value={}, attr_unit='m³', 
    attr_doc='各引擎出水体积：{engine_name: volume}'
)
statetemplate.add_attr(
    attr_name='outfall_flow_rate', attr_type='outputs',
    attr_value={}, attr_unit='L/s', 
    attr_doc='各引擎出水流量：{engine_name: rate}'
)

# ----- 子 State：引擎列表 -----
statetemplate.add_attr(
    attr_name='engines',
    attr_type='states',
    attr_value={
        'family': 'PySWMM_Engine',
        'default_items': [],
        'init_config_per_item': {},
        'items': [],
    },
    attr_doc='SWMM 引擎列表'
)


# ====================================================================
# Node: initialise_behaviours
# ====================================================================
def node_initialise(self):
    """
    初始化 ContainerState：
    1. 为每个引擎创建独立的子进程和通信队列
    2. 注册 acquire_keys
    3. 设置 behaviour_running_order
    """
    if not hasattr(self, 't') or self.t is None:
        raise ValueError(f"[{self.name}] State.t 未设置")
    
    start_time = self.t
    
    # 为每个引擎注册 acquire_keys 和准备子进程
    for engine in self.engines:
        engine_name = engine._name
        
        # 注册输入获取
        acquire_keys = {
            (self._name, f'rainfall_{engine_name}'): 'rainfall',
            (self._name, f'inflow_{engine_name}'): 'inflow',
        }
        self._register_acquire_keys(engine_name, acquire_keys)
        
        # 设置引擎参数
        engine._start_time = start_time
        engine._end_time = self._sim_end_time
        engine.delta_t = self.delta_t
        engine.routing_step = self.routing_step
    
    # 动态构建 behaviour_running_order
    # 先分发输入，再运行各引擎，最后汇总输出
    running_order = ['_distribute_inputs']
    for engine in self.engines:
        running_order.append(f'state:{engine._name}')
    running_order.append('_collect_outputs')
    
    self._behaviour_running_order = running_order
    
    print(f"✅ [{self.name}] PySWMM_Node 初始化完成")
    print(f"   引擎数量: {len(self.engines)}")
    print(f"   运行顺序: {running_order}")


# ====================================================================
# Node: run_behaviours
# ====================================================================
def _distribute_inputs(self):
    """将输入分发到各子引擎"""
    for engine in self.engines:
        engine_name = engine._name
        
        # 分发降雨
        if engine_name in self.rainfall:
            rainfall_data = self.rainfall[engine_name]
        else:
            rainfall_data = {}
        
        # 分发入流
        if engine_name in self.inflow:
            inflow_data = self.inflow[engine_name]
        else:
            inflow_data = {}
        
        # 通过 bulletinboard 发布
        self.publish(
            (self._name, f'rainfall_{engine_name}'), 
            rainfall_data, 
            self._bulletinboard
        )
        self.publish(
            (self._name, f'inflow_{engine_name}'), 
            inflow_data, 
            self._bulletinboard
        )


def _collect_outputs(self):
    """收集各子引擎的输出"""
    self.total_outflow_volume = {}
    self.outfall_flow_rate = {}
    
    for engine in self.engines:
        engine_name = engine._name
        self.total_outflow_volume[engine_name] = engine.total_outflow_volume
        self.outfall_flow_rate[engine_name] = engine.outfall_flow_rate


# ====================================================================
# 辅助方法
# ====================================================================
def get_engine_flow(self, engine_name):
    """获取指定引擎的流量"""
    return self.outfall_flow_rate.get(engine_name, 0.0)


def get_engine_volume(self, engine_name):
    """获取指定引擎的体积"""
    return self.total_outflow_volume.get(engine_name, 0.0)


def is_engine_finished(self, engine_name):
    """检查指定引擎是否完成"""
    for engine in self.engines:
        if engine._name == engine_name:
            return engine._finished
    return True


# ====================================================================
# 注册行为
# ====================================================================
statetemplate.add_behaviours(
    behaviour_type='initialise_behaviours',
    behaviours=[node_initialise]
)
statetemplate.add_behaviours(
    behaviour_type='run_behaviours',
    behaviours=[_distribute_inputs, _collect_outputs]
)
statetemplate.add_behaviours(
    behaviour_type='auxiliary_behaviours',
    behaviours=[get_engine_flow, get_engine_volume, is_engine_finished]
)

statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
statetemplate.dep_manager.register('PySWMM_Engine', 'lib.nodes.pyswmm_engine', 'PySWMM_Engine')

# 生成类
PySWMM_Node = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(PySWMM_Node)
StateBuilder.clean_dynamic_module('PySWMM_Node')