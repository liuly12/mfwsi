# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:03:29 2026

@author: leyan
"""

from typing import Dict, List, Any, Callable, Type
import inspect
import types
import sys
from core.templates import StateTemplate
import core.utilities as utilities
from pathlib import Path

class StateBuilder:
    """动态节点工厂，根据配置生成节点类"""

    @classmethod
    def create_state_class(cls, state_template: 'StateTemplate') -> Type:
        """根据模板创建新的 State 类"""
        class_name = state_template.class_name
        
        # 创建动态模块
        module = types.ModuleType(class_name)
        sys.modules[class_name] = module

        # 注入依赖
        module_deps = state_template.dep_manager._load_dependencies()
        for alias, dep in module_deps.items():
            setattr(module, alias, dep)

        base_class = module_deps[state_template.base_class]

        # 构建类字典
        class_dict = {
            '__module__': class_name,
            '__doc__': f"动态生成的节点类: {class_name}",
            '_template': state_template,
            '_template_type_defaults': dict(state_template._type_defaults),  # ★ 注入
        }
        
        # ★ 注入类属性（在 _build_class_dict 之前）
        for attr_name, attr_value in state_template.class_attrs.items():
            class_dict[attr_name] = attr_value

        # 添加属性访问器和 __init__
        cls._build_class_dict(
            class_dict, base_class, state_template.attrs, state_template.behaviours, state_template.behaviour_running_order,
            state_template.class_attrs  # ★ 传入类属性信息
        )
        
        # 创建类
        new_class = type(class_name, (base_class,), class_dict)
        setattr(module, class_name, new_class)
        
        # ★ 新增：将模块级函数注入到模块中
        for func in state_template.module_level_functions:
            setattr(module, func.__name__, func)
        
        return new_class

    @classmethod
    def _build_class_dict(
        cls,
        class_dict: Dict,
        base_class: Any,
        attrs: dict,
        behaviours: Dict[str, List[Callable]],
        behaviour_running_order: List,
        class_attrs: Dict = None,  # ★ 新增参数
    ) -> None:
        """动态生成 __init__，处理普通属性、固定子 State、动态组件和 DeferredExpr。"""
        
        # ─────────────────────────
        # 第一部分：绑定行为函数到 class_dict
        # ─────────────────────────
        behaviour_names_by_category = {}
        
        for category, func_list in behaviours.items():
            names = []
            for i, behaviour in enumerate(func_list):
                func_name = (
                    behaviour.__name__
                    if hasattr(behaviour, '__name__')
                    else f"{category}_{i}"
                )
                if func_name in class_dict:
                    print(f"警告：行为 '{func_name}' 将覆盖基类同名方法。")
                class_dict[func_name] = behaviour
                names.append(func_name)
            behaviour_names_by_category[category] = names
    
        # ─────────────────────────
        # 第二部分：生成 __init__（闭包捕获 attrs 和 behaviour_names_by_category）
        # ─────────────────────────
        # 判断最终生成的类是否是 ContainerState 的子类
        is_container = hasattr(base_class, '_create_state_instance')
    
        def __init__(self, **kwargs):
            base_class.__init__(self, **kwargs)
            
            # ── 三级优先级（不污染 kwargs，不影响子 state 创建）──
            if 'behaviour_running_order' not in kwargs and behaviour_running_order:
                self._behaviour_running_order = behaviour_running_order

            # 遍历所有属性模板
            for attr_type, attributes in attrs.items():
                for attr_name, attr_template in attributes.items():
                    # ★ 跳过类属性：类属性通过类定义直接可用，不需要 setattr
                    if attr_name in class_attrs:
                        continue
                    
                    default_value = attr_template.get('value')

                    # ================================================
                    # 分支1：动态 State 集合（attr_value 包含 family + default_items）
                    # ================================================
                    if isinstance(default_value, dict) and 'family' in default_value and 'default_items' in default_value:
                        family = default_value.get('family')
                        init_config_per_item = default_value.get('init_config_per_item', {})
                        self._dynamic_configs[attr_name] = {
                            'family': family,
                            'init_config_per_item': init_config_per_item,
                            'default_items': default_value.get('default_items', []),
                            'items': kwargs.get(attr_name, []),
                        }
                        setattr(self, attr_name, [])  # 占位空列表，等 _resolve_dynamic_states 填充
    
                    # ================================================
                    # 分支2：固定子 State ———— 改为暂存，不立即创建
                    # ================================================
                    elif isinstance(default_value, dict) and '_class' in default_value:
                        sub_config = default_value.copy()
                        runtime_override = kwargs.get(attr_name, {})
                        if runtime_override:
                            if 'init_config' in runtime_override:
                                sub_config['init_config'] = utilities.recursive_override_dicts(
                                    sub_config.get('init_config', {}),
                                    runtime_override['init_config']
                                )
                            if 'acquire_keys' in runtime_override:
                                sub_config['acquire_keys'] = runtime_override['acquire_keys']
                        
                        # ★ 不在这里创建，暂存到 _pending_state_configs
                        if not hasattr(self, '_pending_state_configs'):
                            self._pending_state_configs = {}
                        self._pending_state_configs[attr_name] = sub_config
                        self._defined_states['static'].append(attr_name)
                        setattr(self, attr_name, None)  # 占位

                    # ================================================
                    # 分支3：普通属性（不含 DeferredExpr）
                    #!!! 父类属性还需要deferred吗？感觉没有意义
                    # ================================================
                    else:
                        setattr(self, attr_name, kwargs.get(attr_name, default_value))
                    
                # 注册属性名称
                self._attr_types[attr_type] = list(attributes.keys())
            
            # ★ 第一部分（续） 注册 behaviours（直接用闭包捕获的名字表）
            for category, names in behaviour_names_by_category.items():
                for name in names:
                    if name not in self._behaviours[category]:
                        self._behaviours[category].append(name)
            
            # ================================================
            # 自动解析收尾（仅 ContainerState 子类）
            # ================================================
            if is_container and hasattr(self, '_auto_resolve'):
                self._auto_resolve()
    
        class_dict['__init__'] = __init__
    
    @classmethod # !!! 是该在这里吗？还是再utilities里面？
    def clean_dynamic_module(cls, module_name: str) -> None:
        """测试、输出代码完毕后清理module"""
        if module_name in sys.modules:
            del sys.modules[module_name]

    # --------------------------------------- 代码输出方法
    @classmethod
    def generate_class_code(cls, state_class: type, folder_path: str = None) -> str:
        """将类对象生成为Python源代码"""
        source_lines = []
        template = state_class._template if hasattr(state_class, '_template') else {}
        class_name = template.class_name
        base_class = state_class.__bases__[0]
        
        # 判断是否为ContainerState或其子类
        is_container_state = False
        try:
            # 检查继承链中是否有ContainerState
            mro = state_class.__mro__
            for cls_in_mro in mro:
                if cls_in_mro.__name__ == 'ContainerState':
                    is_container_state = True
                    break
        except:
            pass
        
        # ★ 新增：生成模块级函数代码（在 import 之后、class 之前）
        if hasattr(template, 'module_level_functions') and template.module_level_functions:
            for func in template.module_level_functions:
                source_lines.append('')
                source_lines.append(f'# 模块级函数: {func.__name__}')
                try:
                    source_lines.append(inspect.getsource(func))
                except Exception:
                    source_lines.append(f'# 无法获取 {func.__name__} 的源代码')
                source_lines.append('')
            
        # 添加依赖代码（直接执行）
        for alias, dep_template in template.dep_manager.registry.items():
            if dep_template['module_class']:
                dep_code = f"from {dep_template['module_path']} import {dep_template['module_class']} as {alias}"
            else:
                dep_code = f"import {dep_template['module_path']} as {alias}"
            source_lines.append(dep_code)
        
        # 在代码生成时分析父类参数
        try:
            parent_sig = inspect.signature(base_class.__init__)
            parent_params = [param.name for param in parent_sig.parameters.values() if param.name != 'self']
        except:
            parent_params = []
        
        # ========== 2. 类头 ==========
        source_lines.append('')
        source_lines.append(f'class {class_name}({base_class.__name__}):')
        source_lines.append('    """动态生成的节点类"""')
        source_lines.append('')
        
        # ★ 新增：如果模板定义了 type_defaults，生成类属性
        if hasattr(state_class, '_template_type_defaults') and state_class._template_type_defaults:
            td_code = cls._serialize_type_defaults(state_class._template_type_defaults)
            source_lines.append(f'    _template_type_defaults = {td_code}')
            source_lines.append('')
        
        # 其他类属性：
        if hasattr(state_class, '_template'):
            class_attrs = state_class._template.class_attrs
            if class_attrs:
                source_lines.append('    # ===== 类属性（所有实例共享） =====')
                for attr_name, attr_value in class_attrs.items():
                    source_lines.append(f'    {attr_name} = {repr(attr_value)}')
                source_lines.append('')
        # ========== 3. __init__ 方法体 ==========
        source_lines.append('    def __init__(self, **kwargs):')
        source_lines.append('        super().__init__(**kwargs)')
        if template.behaviour_running_order:
            source_lines.append('        if "behaviour_running_order" not in kwargs:')
            source_lines.append(f'            self._behaviour_running_order = {template.behaviour_running_order}')
        source_lines.append('')

        # ---- 3a. 初始化属性分类容器 ----
        source_lines.append('        # 初始化属性分类容器')
        for attr_type, attr_names in template.attrs.items():
            if isinstance(attr_names, dict):
                name_list = list(attr_names.keys())
            else:
                name_list = attr_names if isinstance(attr_names, list) else []
            if name_list:
                source_lines.append(
                    f'        self._attr_types.setdefault("{attr_type}", [])'
                    f'.extend([attr for attr in {repr(name_list)} '
                    f'if attr not in self._attr_types["{attr_type}"]])'
                )
    
        source_lines.append('')
    
        # ---- 3b. 遍历属性，分类型生成代码 ----
        for attr_type, attributes in template.attrs.items():
            if not attributes:
                continue
            
            source_lines.append(f'        # NEW {attr_type.upper()} ATTRIBUTES')
            
            # ★ 每个属性独立判断，if-elif-else 互斥
            for attr_name, attr_template in attributes.items():
                default_value = attr_template.get('value')

                # ==================== 分支1：动态 State 集合 ====================
                if isinstance(default_value, dict) and 'family' in default_value and 'default_items' in default_value:
                    source_lines.append(f'        # DYNAMIC STATE COLLECTION: {attr_name}')
                    family = default_value.get('family')
                    init_config_per_item = default_value.get('init_config_per_item', {})
                    source_lines.append(f'        self._dynamic_configs[{attr_name!r}] = {{')
                    source_lines.append(f'            "family": {family!r},')
                    source_lines.append(f'            "init_config_per_item": {init_config_per_item!r},')
                    source_lines.append(f'            "items": kwargs.get({attr_name!r}, [])')
                    source_lines.append('        }')
                    source_lines.append(f'        setattr(self, {attr_name!r}, [])')
                    source_lines.append('')
                
                # ==================== 分支2：固定子 State ====================
                elif isinstance(default_value, dict) and '_class' in default_value:
                    sub_config = default_value.copy()
                    sub_class = sub_config.pop('_class')
                    sub_init_config = sub_config.pop('init_config', {})
                    sub_exports = sub_config.pop('exports', [])
                
                    # 构建 _cfg_{attr_name} 的初始字典（包含 _class、init_config 及 sub_config 中剩余键）
                    cfg_dict_repr = f"{{'_class': {repr(sub_class)}, 'init_config': {repr(sub_init_config)}"
                    if sub_config:
                        for k, v in sub_config.items():
                            cfg_dict_repr += f", {repr(k)}: {repr(v)}"
                    cfg_dict_repr += "}"
                    
                    # 生成代码
                    source_lines.append(f'        _cfg_{attr_name} = {cfg_dict_repr}')
                    source_lines.append(f'        _ovr_{attr_name} = kwargs.get("{attr_name}", {{}})')
                    source_lines.append(f'        if isinstance(_ovr_{attr_name}, dict):')
                    source_lines.append(f'            _cfg_{attr_name}["init_config"] = utilities.recursive_override_dicts(')
                    source_lines.append(f'                _cfg_{attr_name}["init_config"],')
                    source_lines.append(f'                _ovr_{attr_name}')
                    source_lines.append('            )')
                    # ★ 以下三行替换原来的 _create_state_instance
                    source_lines.append(f'        self._pending_state_configs["{attr_name}"] = _cfg_{attr_name}')
                    source_lines.append(f'        self._defined_states["static"].append("{attr_name}")')
                    source_lines.append(f'        setattr(self, "{attr_name}", None)')

                    if sub_exports:
                        source_lines.append(f'        self._setup_exports("{attr_name}", {repr(sub_exports)})')
                    source_lines.append('')
                # ==================== 分支3：普通属性 / DeferredExpr ====================
                else:
                    if default_value is None:
                        source_lines.append(f'        self.{attr_name} = kwargs.get("{attr_name}")')
                    elif isinstance(default_value, (int, float, str, bool)):
                        source_lines.append(f'        self.{attr_name} = kwargs.get("{attr_name}", {repr(default_value)})')
                    else:
                        source_lines.append(f'        self.{attr_name} = kwargs.get("{attr_name}", {repr(default_value)})')
                    source_lines.append('')
                
                # 名称注释
                source_lines.append(f'        # {attr_template.get("unit")} - {attr_template.get("doc")}')

        # ---- 3c. 行为方法注册（post_initialise_behaviours） ----
        # 更新行为汇总
        source_lines.append('        # 初始化方法分类容器')
        # 提取template内新增方法名称并合并至父类的self._behaviours上
        source_lines.append('        # 合并父类方法与新配置方法列表')
        for behaviour_type, behaviours in template.behaviours.items():
            if behaviours:  # 只处理有属性的类型
                source_lines.append(f'        self._behaviours["{behaviour_type}"].extend('
                    f'[behaviour_name for behaviour_name in {list(behaviour.__name__ for behaviour in behaviours)} if behaviour_name not in self._behaviours["{behaviour_type}"]])')
        
        # ★ ===== 先解析动态组件（让列表填充实际实例）=====
        if is_container_state:
            source_lines.append('        # ===== 自动解析所有延迟依赖和动态组件 =====')
            source_lines.append('        self._auto_resolve()')
            source_lines.append('')
            
        # 执行初始化行为
        if hasattr(template, 'behaviours'):
            initialise_behaviours = template.behaviours.get('initialise_behaviours', [])
            if initialise_behaviours:
                source_lines.append('        # 执行初始化行为')
                for behaviour in initialise_behaviours:
                    func_name = behaviour.__name__ if hasattr(behaviour, '__name__') else "behaviour"
                    source_lines.append(f'        self.{func_name}()')
                source_lines.append('')

        # 添加行为方法定义
        if hasattr(template, 'behaviours'):
            for behaviour_type in ['initialise_behaviours', 'run_behaviours', 'auxiliary_behaviours']:
                behaviours = template.behaviours.get(behaviour_type, [])
                if behaviours:
                    source_lines.append(f'    # ----------------- NEW {behaviour_type.upper()} 方法')
                    for behaviour in behaviours:
                        func_name = behaviour.__name__ if hasattr(behaviour, '__name__') else "behaviour"
                        # 获取函数的源代码
                        try:
                            source = inspect.getsource(behaviour)
                            # 逐行处理，添加缩进
                            lines = source.split('\n')
                            for line in lines:
                                source_lines.append('    ' + line)
                        except (TypeError, OSError):
                            source_lines.append(f'    def {func_name}(self):')
                            source_lines.append('        pass')

        source_code = '\n'.join(source_lines)
        
        # 保存到文件
        folder_path = Path(folder_path) if folder_path else Path('lib') / 'nodes' / class_name.lower()
        file_path = folder_path / f'{class_name.lower()}.py'
        
        folder_path.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(source_code)
        print(f"类 {class_name} 代码已保存到: {file_path}")
        
        # ★ 自动级联创建所有上级目录的 __init__.py（纯包标记，不写导入）
        cls._ensure_package_chain(folder_path, project_root='lib')
        
        # 保存 YAML 模板
        yaml_path = folder_path / f'{class_name.lower()}_state_template.yaml' \
                    if 'nodes' not in str(folder_path) \
                    else folder_path / 'state_template.yaml'
        state_class._template.save_to_yaml(yaml_path)

    @classmethod
    def _serialize_init_config(cls, config: dict) -> str:
        """序列化 init_config 字典，正确处理 DeferredExpr 对象，供代码生成复用"""
        if not config:
            return "{}"
        parts = []
        for k, v in config.items():
            if isinstance(v, utilities.DeferredExpr):
                parts.append(
                    f'        "{k}": utilities.DeferredExpr({repr(v.expression)}, '
                    f'depends={repr(v.depends)})'
                )
            else:
                parts.append(f'        "{k}": {repr(v)}')
        return "{\n" + ",\n".join(parts) + "\n    }"

    @classmethod
    def _serialize_type_defaults(cls, type_defaults: dict) -> str:
        """序列化 type_defaults 字典，处理 DeferredExpr 等特殊类型。"""
        result = {}
        for cls_name, defaults in type_defaults.items():
            serialized = {}
            for key, value in defaults.items():
                if isinstance(value, dict):
                    # 递归处理 dynamic_states 等嵌套结构
                    serialized[key] = cls._serialize_type_defaults_value(value)
                else:
                    serialized[key] = value
            result[cls_name] = serialized
    
        # 用 repr 生成代码，DeferredExpr 的序列化需要特殊处理
        return repr(result)
    
    @classmethod
    def _serialize_type_defaults_value(cls, value):
        """递归序列化 type_defaults 中的值，处理 DeferredExpr。"""
        if isinstance(value, dict):
            return {k: cls._serialize_type_defaults_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [cls._serialize_type_defaults_value(v) for v in value]
        elif hasattr(value, '_serialize'):  # DeferredExpr 有这个方法
            return f"utilities.DeferredExpr({value._serialize()})"  # 占位，需要能转回可执行代码
        else:
            return value

    @classmethod
    def _ensure_package_chain(cls, folder_path: Path, project_root: str = 'lib'):
        """
        确保从 project_root 到 folder_path 的每一级目录都有空的 __init__.py。
        """
        project_root_path = Path(project_root).resolve()
        current = folder_path.resolve()
    
        while current != project_root_path and current != current.parent:
            init_file = current / '__init__.py'
            if not init_file.exists():
                init_file.touch()
                print(f"  已创建包标记: {init_file}")
            current = current.parent


    