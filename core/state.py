# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:02:52 2026

@author: leyan
"""
from typing import Dict, Tuple, List, Type, Optional, Any, Set
import sys
from datetime import timedelta
import inspect
import core.utilities as utilities
import importlib
from pathlib import Path

class State:
    """状态类，完全封装，不具备自主内外沟通功能，可脱离外界输入自行运行""" #!!! 考虑Frozen与__setattr__区分只有调用自己的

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
        
        self._behaviour_running_order = kwargs.get('behaviour_running_order', self._behaviours['run_behaviours']) # List - 允许运行时临时调整，因为像waterparcel这种情况下只有加入了waterqualityidicators之后才知道运行顺序是什么
        
        # 时间与时间步长
        self.t = kwargs.get('t', None)
        self.delta_t = kwargs.get('delta_t', None)
        # 保存初始config的副本
        self._init_config = utilities.deep_copy(kwargs)
        # 存储所有需要延迟解析的属性名
        self._deferred_attrs: List[str] = []
    
    # ---------------------------- 延迟初始化
    def has_unresolved_expressions(self) -> bool:
        """是否还有未解析的延迟表达式"""
        return len(self._deferred_attrs) > 0

    def resolve_expressions(self, context: Dict[str, Any]) -> None:
        """
        解析本 State 内所有延迟表达式。
        
        调用方（ContainerState._auto_resolve）负责构建 context，
        context 中的 key 必须为 'namespace.attr' 格式。
        
        Args:
            context: 包含所有依赖变量值的字典
        
        Raises:
            ValueError: 依赖缺失或表达式求值失败
        """
        if not self._deferred_attrs:
            return

        still_deferred = []

        for attr_name in self._deferred_attrs:
            expr = getattr(self, f'__deferred_{attr_name}', None)
            if expr is None:
                continue

            # 检查所有依赖是否都在 context 中
            missing = [dep for dep in expr.depends if dep not in context]
            if missing:
                still_deferred.append(attr_name)
                continue

            try:
                resolved_value = expr.evaluate(context)
                setattr(self, attr_name, resolved_value)
            except utilities.ExpressionError as e:
                raise ValueError(
                    f"延迟初始化失败：State '{self._name}' 中属性 '{attr_name}' 的表达式求值失败: {str(e)}"
                ) from e

        self._deferred_attrs = still_deferred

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
    def publish(self, key: Tuple[str], value: Any, bulletinboard: Dict):
        """发布属性信息到公告板"""
        bulletinboard[key] = value
    
    def acquire(self, key: Tuple[str], bulletinboard: Dict, receive_attr: str):
        """从公告板获取其他状态的属性信息"""
        try:
            # 获取值并设置到当前实例
            value = bulletinboard[key]
            setattr(self, receive_attr, value) # 感觉这里需要验证value类型与原类型是否一致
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
        self._defined_states = {'static': [], 'dynamic': []}           # 所有子 State 的引用名
        self._state_index: Dict[str, 'State'] = {}        # ← 名字 → State 实例的扁平索引
        # self._export_map: Dict[str, str] = {}           # 导出映射: {导出属性名: 子State引用名}
        self._dynamic_configs: Dict[str, Dict] = {}     # 动态组件配置暂存
        self._type_defaults: Dict[str, Dict] = {}
        self._init_type_defaults(kwargs)
        self._pending_state_configs: Dict[str, Dict] = {} # 所有子 State 的暂存区，无论有没有 DeferredExpr
    # -------------------------- 统一设置type_defaults
    
    def _init_type_defaults(self, kwargs: dict) -> None:
        """将模板级和运行时 type_defaults 注入 self._type_defaults。
        
        模板级：来自类属性 _template_type_defaults（由 generate_class_code 生成）
        运行时：来自 kwargs 中的 type_defaults 参数（用户创建时传入）
        两级配置深度合并，运行时覆盖模板级。
        """

        # 1. 注入模板级配置（类属性 → 实例属性）
        if hasattr(self.__class__, '_template_type_defaults'):
            for class_name, defaults in self.__class__._template_type_defaults.items():
                if class_name in self._type_defaults:
                    self._type_defaults[class_name] = self._deep_merge_for_state(
                        self._type_defaults[class_name], defaults
                    )
                else:
                    self._type_defaults[class_name] = defaults
        
        # 2. 注入运行时配置（用户传入，覆盖模板）
        runtime_defaults = kwargs.pop('type_defaults', {})
        for class_name, defaults in runtime_defaults.items():
            if class_name in self._type_defaults:
                self._type_defaults[class_name] = self._deep_merge_for_state(
                    self._type_defaults[class_name], defaults
                )
            else:
                self._type_defaults[class_name] = defaults
        
    # -------------------------- 从statefamily里动态加入尚未确定的states
    def _auto_resolve(self) -> None:
        """按拓扑顺序：resolve → 创建 → 最后 post_init（已自动执行）"""
        
        self._resolve_dynamic_states()
        
        # ── Phase 1: 收集所有待创建的子 State 配置 ──
        # 静态 State
        static_configs = self._pending_state_configs.copy() if hasattr(self, '_pending_state_configs') else {}
        
        # 动态 State（已经由 _resolve_dynamic_states 展开）
        dynamic_configs = {}
        for list_ref in self._defined_states['dynamic']:
            child_list = getattr(self, list_ref, [])
            if isinstance(child_list, list):
                for item in child_list:
                    # 动态 State 也需要暂存 init_config？这里取决于你的动态 State 如何传递配置
                    #!!! 暂时不开通
                    pass
        
        all_configs = {**static_configs, **dynamic_configs}

        # ── Phase 2: 构建依赖图 + 拓扑排序 ──
        graph = self._build_resolve_graph(all_configs)
        order = self._topo_sort(graph)

        # ── Phase 3: 按拓扑顺序 resolve DeferredExpr 并创建实例 ──
        # 注意：此时 self 身上还没有子 State 属性（它们是 None）
        # 所有已 resolve 的值从 _state_index 获取
        for state_name in order:
            if state_name not in all_configs:
                continue  # 无 DeferredExpr 需要 resolve，跳过

            config = all_configs[state_name]
            init_config = config.get('init_config', {})
            
            # resolve 所有 DeferredExpr
            resolved_init = {}
            for key, val in init_config.items():
                if isinstance(val, utilities.DeferredExpr):
                    # 用当前已创建的 State 构建上下文
                    try:
                        resolved_val = self._try_resolve_expr(val)
                        resolved_init[key] = resolved_val
                    except Exception as e:
                        raise RuntimeError(
                            f"无法 resolve State '{state_name}.{key}' 的 DeferredExpr: {e}"
                        )
                else:
                    resolved_init[key] = val
            
            # 创建实例——post_init 在这里自动执行，属性全是真实值 ✅
            config_with_resolved = {**config, 'init_config': resolved_init}
            self._create_state_instance(state_name, config_with_resolved)
            
        # ── Phase 4: 递归处理嵌套 ContainerState + 注册 publish_keys ──
        for state_name in order:
            child = self._state_index.get(state_name)
            if isinstance(child, ContainerState):
                child._auto_resolve()
            self._resolve_single_state(state_name, child)
        
        #!!! 自动注册所有子state的output作为publish_keys - 临时位置，不知道以后会不会换
        for state_name, state in self._state_index.items():
            output_attrs = state._attr_types['outputs']
            self._register_publish_keys(state_name, output_attrs)
    
    def _build_resolve_graph(self, all_configs: Dict[str, dict]) -> Dict[str, Set[str]]:
        graph = {}
    
        for state_name, config in all_configs.items():
            init_config = config.get('init_config', {})
            deps = set()
    
            for key, val in init_config.items():
                if isinstance(val, utilities.DeferredExpr):
                    for dep_path in val.depends:          # depends 是 list
                        target = dep_path.split('.')[0]       # 取 State 名
                        if target != 'self':
                            deps.add(target)
    
            graph[state_name] = deps
    
        return graph
    
    def _topo_sort(self, graph: Dict[str, Set[str]]) -> List[str]:
        """
        对依赖图进行拓扑排序。
        如果检测到循环依赖，抛出 ValueError 并给出清晰的错误信息。
        不在图中的 State 按原有顺序追加到末尾。
        """
        # 收集所有需要排序的节点
        nodes = set(graph.keys())
        # 收集所有作为依赖被引用的节点（可能不在 graph 中，即无需 resolve 的 State）
        all_deps_in_graph = set()
        for deps in graph.values():
            all_deps_in_graph.update(deps)
    
        # 拓扑排序
        resolved = set()
        remaining = set(nodes)
        order = []
    
        while remaining:
            # 找出所有依赖都已满足的节点
            ready = [
                    s for s in remaining
                    if graph.get(s, set()).issubset(resolved)  # 只比较已 resolve 的节点
                    ]
                    # ↓ 同时确保图中引用了自身不存在的节点时也视为满足
                    # 在构建 graph 时已经过滤掉了 'self'，所以只要依赖目标不在 nodes 里，就不影响排序

            if not ready:
                # 存在循环依赖
                cycle_states = sorted(remaining)
                # 构建详细的循环路径
                cycle_detail = self._detect_cycle(graph, remaining)
                raise ValueError(
                    f"State 之间存在循环依赖，无法确定解析顺序。\n"
                    f"涉及的 State: {cycle_states}\n"
                    f"依赖环路: {cycle_detail}\n"
                    f"建议: 循环依赖通常意味着 State 耦合过紧，考虑合并为一个 State 或引入中间参数解耦。"
                )
            for s in sorted(ready):  # 排序保证确定性
                order.append(s)
                resolved.add(s)
                remaining.remove(s)
    
        # # 将不在图中的 State 追加到末尾（按原顺序）
        # all_refs = self._defined_states['static'] + self._defined_states['dynamic']
        # for ref in all_refs:
        #     if ref not in order:
        #         order.append(ref)
    
        return order
    
    def _detect_cycle(self, graph: Dict[str, Set[str]], remaining: Set[str]) -> str:
        """
        检测循环依赖的具体路径，用于生成可读的报错信息。
        """
        visited = set()
        stack = []
    
        def dfs(node, path):
            if node in path:
                cycle_start = path.index(node)
                return ' → '.join(path[cycle_start:] + [node])
            if node in visited:
                return None
            visited.add(node)
            path.append(node)
            for dep in graph.get(node, set()):
                if dep in remaining or dep in graph:
                    result = dfs(dep, path)
                    if result:
                        return result
            path.pop()
            return None
    
        for node in remaining:
            result = dfs(node, [])
            if result:
                return result
        return "无法确定具体环路"

    def _try_resolve_expr(self, expr: 'DeferredExpr') -> Any:
        context = {}
        for dep in expr.depends:
            parts = dep.split('.')
            source_name = parts[0]
            obj = self if source_name == 'self' else self._state_index[source_name] # ContainerState 自身属性一般不参与依赖链
            val = obj
            for attr in parts[1:]:
                val = getattr(val, attr)
            context[dep] = val
        return expr.evaluate(context)
    
    # def _try_resolve_expr(self, expr: 'DeferredExpr') -> Any:
    #     print(f"DEBUG _try_resolve_expr: depends = {expr.depends!r}, type = {type(expr.depends)}")
    #     context = {}
    #     for dep in expr.depends:
    #         print(f"  dep = {dep!r}, type = {type(dep)}")
    #         parts = dep.split('.')
    #         source_name = parts
    #         print(f"  parts = {parts}, source_name = {source_name!r}")
    #         obj = self if source_name == 'self' else self._state_index[source_name]
    #         val = obj
    #         for attr in parts[1:]:
    #             val = getattr(val, attr)
    #         context[dep] = val
    #     return expr.evaluate(context)

    # -------------------------------------
    def _resolve_single_state(self, ref_name: str, child: State) -> bool:
        """解析单个 State 的 DeferredExpr，返回是否已完全解析。"""
        if not hasattr(child, 'has_unresolved_expressions'):
            return True
        if not child.has_unresolved_expressions():
            return True
    
        required_vars = self._collect_required_vars(child)
        context = self._build_context(ref_name, required_vars)
        still_needed = [v for v in required_vars if v not in context]
        if still_needed:
            return False
    
        child.resolve_expressions(context)
        return not child.has_unresolved_expressions()

    def _resolve_dynamic_states(self):
        # ★ 初始化已解析集合（只执行一次）
        if not hasattr(self, '_resolved_dynamic_lists'):
            self._resolved_dynamic_lists = set()
        
        for list_attr, config in self._dynamic_configs.items():
            # ★ 已解析过则跳过
            if list_attr in self._resolved_dynamic_lists:
                continue
            
            family = config['family']
            init_config_per_item = config.get('init_config_per_item', {})
            items = config.get('items', [])
            default_items = config.get('default_items', [])
    
            available_classes = self._scan_family_classes(family)
    
            resolved_items = self._merge_items_with_defaults(default_items, items)
            created_list = []
    
            for idx, item_cfg in enumerate(resolved_items):
                cls_name = item_cfg.get('_class')
                if cls_name not in available_classes:
                    raise KeyError(f"组件族 '{family}' 中未找到 '{cls_name}'")
    
                # ── 构建 state_config ──
                # 1. init_config = per_item 默认 + item 自己的覆盖
                item_init = {k: v for k, v in item_cfg.items()
                             if k not in ('_class', 'name', 'acquire_keys')}
                merged_init = {**init_config_per_item, **item_init}
    
                # 2. acquire_keys：优先用 item 自己的，否则用 per_item 全局的
                acquire_keys = item_cfg.get('acquire_keys') or init_config_per_item.get('acquire_keys')
    
                # 3. name：优先 item 指定的，否则生成
                instance_name = item_cfg.get('name', f"{list_attr}_{idx}")
    
                state_config = {
                    'init_config': merged_init,
                    'acquire_keys': acquire_keys,
                }
    
                # ── ★ 统一走 _create_state_instance ──
                instance = self._create_state_instance(
                    state_name=instance_name,
                    state_config=state_config,
                    state_class=available_classes[cls_name],
                    skip_attr_registration=True,   # 不挂到 self 属性
                    state_category='dynamic'
                )
                created_list.append(instance)
    
            # 把列表挂到 self 属性（替换占位的空列表）
            setattr(self, list_attr, created_list)
    
            # 注册到 _defined_states
            if list_attr not in self._defined_states.get('dynamic', []):
                self._defined_states.setdefault('dynamic', []).append(list_attr)
            
            self._resolved_dynamic_lists.add(list_attr)  # ★ 标记已解析

    def _scan_family_classes(self, family: str) -> Dict[str, type]:
    
        family_lower = family.lower().replace('.', '/')
        base_path = Path('lib/states') / family_lower
        family_as_module = f"lib.states.{family.lower().replace('.', '.')}"
    
        # ===== 1. 主动加载 =====
        if base_path.is_dir():
            # 目录：扫描所有 .py 文件
            for py_file in base_path.glob('*.py'):
                if py_file.name.startswith('_'):
                    continue
                full_module = f"{family_as_module}.{py_file.stem}"
                if full_module not in sys.modules:
                    try:
                        importlib.import_module(full_module)
                    except ImportError:
                        pass
        else:
            # 可能是单文件：尝试补 .py 后缀加载
            py_path = Path(str(base_path) + '.py')
            if py_path.exists():
                if family_as_module not in sys.modules:
                    try:
                        importlib.import_module(family_as_module)
                    except ImportError:
                        pass
    
        # ===== 2. 扫描 sys.modules =====
        available = {}
        for module_name, module in sys.modules.items():
            if module is None:
                continue
            module_lower = module_name.lower().replace('.', '/')
            if family_lower not in module_lower:
                continue
            for attr_name in dir(module):
                obj = getattr(module, attr_name)
                if (isinstance(obj, type)
                        and issubclass(obj, State)
                        and obj is not State
                        and obj.__module__ == module_name):
                    available[attr_name] = obj
    
        if not available:
            raise RuntimeError(
                f"ContainerState {self._name} 解析 StateFamily 失败：未发现任何 '{family}' 族组件类"
            )
        return available

    def _merge_items_with_defaults(self, default_items, user_items):
        """
        以 default_items 为基准结构，user_items 覆盖或追加。
        """
        if not default_items:
            return list(user_items) if user_items else []
    
        # 用户 items 按类名索引
        user_by_class = {}
        extra_items = []
        for item in user_items:
            cls_name = item.get('_class', '')
            if cls_name in default_items:
                user_by_class[cls_name] = item
            else:
                extra_items.append(item)  # 用户追加了 default_items 中没有的类
    
        merged = []
        for cls_name in default_items:
            if cls_name in user_by_class:
                merged.append(user_by_class[cls_name].copy())  # 用户覆盖
            else:
                merged.append({'_class': cls_name})            # 纯默认
    
        merged.extend(extra_items)  # 追加新类
        return merged

    def _collect_required_vars(self, child: State) -> List[str]:
        """收集子 State 所有未解析表达式需要的依赖变量。"""
        all_deps = set()
        for attr_name in child._deferred_attrs:
            expr = getattr(child, f'__deferred_{attr_name}', None)
            if expr:
                all_deps.update(expr.depends)
        return list(all_deps)

    def _has_var_in_context(self, var_path: str) -> bool:
        """
        检查形如 'self.attr' 或 'state_ref.attr' 或 'state_ref.sub.attr' 的路径是否可解析。
        支持嵌套 ContainerState 的逐级穿越。
        """
        parts = var_path.split('.')
        if len(parts) < 2:
            return False
    
        # 确定起点
        first = parts[0]
        if first == 'self':
            current = self
            remaining = parts[1:]
        elif first in self._defined_states['static'] or first in self._defined_states['dynamic']:
            current = getattr(self, first)
            remaining = parts[1:]
        else:
            return False
    
        # 逐级检查，支持穿越 ContainerState 的 _defined_states
        for part in remaining:
            if not hasattr(current, part):
                return False
            current = getattr(current, part)
    
        return True

    def _resolve_from(self, root_obj, remaining_parts: List[str], full_path: str):
        """
        从 root_obj 出发，逐级解析 remaining_parts，返回最终值。
        remaining_parts 的第一段必须是 root_obj 的直接属性，
        后续段可能穿越 ContainerState 的 _defined_states。
        """
        current = root_obj
        walked = []  # 已经走过的路径片段
    
        for i, part in enumerate(remaining_parts):
            walked.append(part)
            partial_path = '.'.join(walked)
            
            # ── 列表索引访问 ──
            if isinstance(current, list) and part.isdigit():
                idx = int(part)
                if idx >= len(current):
                    raise IndexError(
                        f"列表索引 {idx} 超出范围（长度 {len(current)}），"
                        f"完整依赖路径 '{full_path}' 解析到 '{partial_path}' 时失败"
                    )
                current = current[idx]
                continue
        
            if not hasattr(current, part):
                raise AttributeError(
                    f"在对象 '{current.name if hasattr(current, 'name') else current.__class__.__name__}' "
                    f"上找不到属性 '{part}'，完整依赖路径 '{full_path}' 解析到 '{partial_path}' 时失败"
                )
    
            current = getattr(current, part)
    
            # 如果还没走到最后一级，且当前对象是 ContainerState，
            # 则后续的 part 必须从它的子 State 里找
            if i < len(remaining_parts) - 1:
                # 当前对象可能是叶子 State，不允许继续穿透
                if not hasattr(current, '_defined_states'):
                    raise AttributeError(
                        f"对象 '{partial_path}' (类型 {current.__class__.__name__}) 不是 ContainerState，"
                        f"不能继续解析 '{full_path}' 的剩余路径"
                    )
    
        return current
    
    def _build_context(self, requesting_state_ref: str, required_vars: List[str]) -> Dict[str, Any]:
        """
        为指定子 State 构建上下文。
        按完整路径 'a.b.c...' 逐级解析，支持嵌套 ContainerState。
        """
        context = {}
        for var_path in required_vars:
            parts = var_path.split('.')
            if len(parts) < 2:
                raise ValueError(
                    f"无效的依赖声明 '{var_path}'，至少需要 'namespace.attr' 格式"
                )
    
            # 确定起点
            first = parts[0]
            if first == 'self':
                start_obj = self
                remaining = parts[1:]
            elif first in self._defined_states['static'] or first in self._defined_states['dynamic']:
                start_obj = getattr(self, first)
                remaining = parts[1:]
            else:
                raise NameError(
                    f"ContainerState '{self._name}' 中没有名为 '{first}' 的子State，"
                    f"无法满足依赖 '{var_path}'"
                )
    
            # 通用路径解析
            value = self._resolve_from(start_obj, remaining, var_path)
            context[var_path] = value
    
        return context

    # def _setup_exports(self, state_ref: str, exports: List[str]) -> None:
    #     """建立子 State 属性的导出映射。"""
    #     for attr in exports:
    #         self._export_map[attr] = state_ref

    # def __getattr__(self, name: str):
    #     """重写属性访问，支持 export 代理。"""
    #     if name.startswith('_'):
    #         raise AttributeError(name)
    #     if '_export_map' in self.__dict__ and name in self._export_map:
    #         source = self._export_map[name]
    #         child = object.__getattribute__(self, source)
    #         return getattr(child, name)
    #     raise AttributeError(f"'{type(self).__name__}' 没有属性 '{name}'")

    # ========== ★ 新增三个方法 ★ ==========

    def _create_state_instance(
        self,
        state_name: str,
        state_config: Dict,
        state_class=None,            # ★ 新增：外部可直接传入已解析的类
        skip_attr_registration=False,  # ★ 新增：跳过 setattr + _defined_states
        state_category='static'
    ):
        """创建子状态实例，自动注入 type_defaults 并深度合并。"""
        
        # 1. 解析类（外部传入优先）
        if state_class is None:
            state_class = state_config.get('_class')
            if isinstance(state_class, str):
                state_class = self._resolve_state_class(state_class)
        class_name = state_class.__name__
    
        # 2. 获取类型默认配置
        type_default = self._type_defaults.get(class_name, {})
        
        # 3. 深度合并
        instance_init = state_config.get('init_config', {})
        if type_default:
            final_init = self._deep_merge_for_state(type_default, instance_init)
        else:
            final_init = instance_init.copy()
    
        # 4. 补充运行时参数
        final_init['t'] = self.t
        final_init['delta_t'] = self.delta_t
        
        # 5. 创建
        instance = state_class(name=state_name, **final_init)
    
        # 6. 注册（可由 skip_attr_registration 跳过）
        if not skip_attr_registration:
            setattr(self, state_name, instance)
            self._defined_states[state_category].append(state_name)
    
        # 7. ★ 扁平索引：始终写入
        self._state_index[state_name] = instance
        if state_name == 'NH4':
            print(self._name, instance.mass, instance.concentration)
    
        # 8. acquire_keys
        acquire_keys = state_config.get('acquire_keys')
        if acquire_keys:
            self._register_acquire_keys(state_name, acquire_keys)
    
        return instance

    def _deep_merge_for_state(self, base: Dict, override: Dict) -> Dict:
        """
        专为 State 配置设计的深度合并。
        递归遍历，对每个叶子属性根据 attr_value 的类型决定合并策略。
          ├── key='t' → 普通值，else 覆盖
          ├── key='additive_indicators' → list → 路径 B（_merge_list_by_class）
          └── key='processes' → dict → isinstance(dict) → 路径 A（_merge_dynamic_state_config）
        """
        result = base.copy()
        for key, value in override.items():
            if key not in result:
                result[key] = value
            elif isinstance(result[key], dict) and isinstance(value, dict):
                if self._is_dynamic_state_config(result[key]) and self._is_dynamic_state_config(value):
                    result[key] = self._merge_dynamic_state_config(result[key], value)
                elif '_class' in result[key] and '_class' in value:
                    result[key] = self._deep_merge_for_state(result[key], value)
                else:
                    result[key] = self._deep_merge_for_state(result[key], value)
            # ← 唯一新增
            elif self._is_class_keyed_list(result[key]) and self._is_class_keyed_list(value):
                result[key] = self._merge_list_by_class(result[key], value)
            else:
                result[key] = value
        return result
    
    def _is_class_keyed_list(self, val) -> bool:
        return isinstance(val, list) and len(val) > 0 and all(# ★ 检查每一个元素
            isinstance(item, dict) and '_class' in item
            for item in val
        ) # val = [{...}, {...}]

    def _merge_list_by_class(self, base_list, override_list):
        merged = {item['_class']: item.copy() for item in base_list}
        for item in override_list:
            cls = item.get('_class')
            if cls in merged:
                merged[cls].update(item)
            else:
                merged[cls] = item.copy()
        return list(merged.values())
    
    def _is_dynamic_state_config(self, config: Dict) -> bool:
        """判断一个 attr_value 是否是动态 State 集合的配置"""
        return isinstance(config, dict) and 'family' in config and 'default_items' in config
    
    def _merge_dynamic_state_config(self, base: Dict, override: Dict) -> Dict:
        """
        合并动态 State 集合的配置。
        - default_items: 列表去重拼接
        - init_config_per_item: 深度合并
        - family / items: 覆盖
        """
        merged = base.copy()
    
        # default_items 列表拼接去重
        base_items = base.get('default_items', [])
        override_items = override.get('default_items', [])
        seen = set(base_items)
        combined = list(base_items)
        for item in override_items:
            if item not in seen:
                combined.append(item)
                seen.add(item)
        merged['default_items'] = combined
    
        # init_config_per_item 深度合并
        base_init = base.get('init_config_per_item', {})
        override_init = override.get('init_config_per_item', {})
        if base_init or override_init:
            merged['init_config_per_item'] = self._deep_merge_for_state(base_init, override_init)
    
        # family / items：直接覆盖
        if 'family' in override:
            merged['family'] = override['family']
        if 'items' in override:
            merged['items'] = override['items']
    
        return merged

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
    
    def _resolve_bulletinboard_state(self, state_name: str) -> 'State':
        """根据 state_name 解析 State 实例"""
        # 1. 是否是自己
        if state_name == self.__class__.__name__:
            return self
    
        # 2. 查扁平索引（子 State 按 _name 查）
        if state_name in self._state_index:
            return self._state_index[state_name]
    
        #!!! 3. 查固定属性（static_states 里的属性名）多此一举？？？
        for attr in self._defined_states.get('static', []):
            if attr == state_name:
                return getattr(self, attr, None)
    
        raise KeyError(
            f"ContainerState {self._name} 中未找到状态 '{state_name}'"
        )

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
            self._register_publish_keys(publish_state, [publish_attr])
    
    def _register_publish_keys(self, state_name: str, publish_attrs: List):
        """注册状态发布关系"""
        # ── 注册发布请求 ──
        self._info_publish_requests.setdefault(state_name, [])
        for publish_attr in publish_attrs:
            if publish_attr not in self._info_publish_requests[state_name]:
                self._info_publish_requests[state_name].append(publish_attr)
    
    def _validate_publish_keys(self):
        """验证所有publish_attrs都存在"""
        for publish_state, publish_attrs in self._info_publish_requests.items():
            # ── 验证发布方 ──
            publish_state_obj = self._resolve_bulletinboard_state(publish_state)
            for publish_attr in publish_attrs: # list
                if not hasattr(publish_state_obj, publish_attr):
                    print(
                        f'ContainerState {self._name}注册 publish keys 警告，{publish_state} 不存在属性 {publish_attr}，需要手动在run_behaviours中发布'
                    )
                value = getattr(publish_state_obj, publish_attr, None)
                # 初始化bulletinboard
                publish_state_obj.publish((publish_state, publish_attr), value, self._bulletinboard)
   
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

        # ★ 展平所有"已定义的状态名"
        all_defined = set(self._defined_states.get('static', [])
                          # + self._defined_states.get('dynamic', [])
                          + list(self._state_index.keys()))  # 动态子 State 的 _name
    
        undefined_in_order = set(ordered_states) - all_defined
        if undefined_in_order:
            raise ValueError(
                f"ContainerState {self._name}运行顺序中包含未定义的状态: {undefined_in_order}"
            )
    
        undefined_in_definitions = all_defined - set(ordered_states)
        if undefined_in_definitions:
            print(
                f"警告：ContainerState {self._name}"
                f"以下属性已定义为State但未指定运行顺序: {undefined_in_definitions}"
            )

    def run_behaviours(self):
        """运行行为（增强版）：运行子组件"""
        # 首次运行时验证状态运行顺序
        if not hasattr(self, '_states_validated'):
            self._validate_behaviour_running_order()
            self._validate_publish_keys()
            self._states_validated = True
        
        # 预先发布所有有属性的信息（非属性的灵活发布跳过）
        for state_name in self._info_publish_requests.keys():
            state = self._resolve_bulletinboard_state(state_name)
            for publish_attr in self._info_publish_requests[state_name]:
                # 只发布有attr的，不存在的属性属于behaviour单独处理，不参与这里的自动发布
                if hasattr(state, publish_attr):
                    state.publish(
                        (state_name, publish_attr),
                        getattr(state, publish_attr),
                        self._bulletinboard
                    )
        
        # 按照运行顺序依次运行
        for behaviour_name in self._behaviour_running_order:
            if ':' in behaviour_name:
                # ── 子 State 行为：state_name:method ──
                _, state_name = behaviour_name.split(':', 1)
                state = self._resolve_bulletinboard_state(state_name)
    
                # 1. 获取信息
                if state._name in self._info_acquire_requests:
                    acquire_requests = self._info_acquire_requests[state._name]
                    for acquire_key, receive_attr in acquire_requests.items():
                        acquire_state_name, acquire_attr = acquire_key
                        state.acquire(
                            (acquire_state_name, acquire_attr),
                            bulletinboard=self._bulletinboard,
                            receive_attr=receive_attr
                        )
    
                # 2. 运行
                state.run_behaviours()
    
                # 3. 发布信息
                if state._name in self._info_publish_requests:
                    for publish_attr in self._info_publish_requests[state._name]:
                        # 只发布有attr的，不存在的属性属于behaviour单独处理，不参与这里的自动发布
                        #!!! 这个功能是containerstate的特权吗？还是其他的子state不允许这么干？？？
                        if hasattr(state, publish_attr):
                            state.publish(
                                (state_name, publish_attr),
                                getattr(state, publish_attr),
                                self._bulletinboard
                            )
    
                # 4. 时间推进
                state.t += timedelta(seconds=state.delta_t)
    
            else:
                # ── ContainerState 自身行为 ──
                my_name = self.__class__.__name__
    
                # 1. 获取信息
                if my_name in self._info_acquire_requests:
                    acquire_requests = self._info_acquire_requests[my_name]
                    for acquire_key, receive_attr in acquire_requests.items():
                        acquire_state_name, acquire_attr = acquire_key
                        self.acquire(
                            (acquire_state_name, acquire_attr),
                            bulletinboard=self._bulletinboard,
                            receive_attr=receive_attr
                        )
    
                # 2. 运行
                getattr(self, behaviour_name)()
    
                # 3. 发布信息
                if my_name in self._info_publish_requests:
                    for publish_attr in self._info_publish_requests[my_name]:
                        # 只发布有attr的，不存在的属性属于behaviour单独处理，不参与这里的自动发布
                        if hasattr(self, publish_attr):
                            self.publish(
                                (my_name, publish_attr),
                                getattr(self, publish_attr),
                                self._bulletinboard
                            )

    def _update_all_state_t(self):
        """所有state属性的t同频""" # delta_t 已经在建立state实例的时候同频了，见self._create_state_instance()
        for state_name, state in self._state_index.items():
            state.t = self.t
            if hasattr(state, '_update_all_state_t'): # 处理嵌套
                state._update_all_state_t()
