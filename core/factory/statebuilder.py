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
    def create_state_class(cls, state_template: StateTemplate) -> Type:
        """根据配置创建新的节点类"""
        class_name = state_template.class_name
        
        # 创建专属动态模块
        module = types.ModuleType(class_name)
        sys.modules[class_name] = module

        # 添加依赖代码
        module_dependencies = state_template.dep_manager._load_dependencies()
        for alias, dep in module_dependencies.items():
            setattr(module, alias, dep)  # 关键：模块级注入

        base_class = module_dependencies[state_template.base_class]
        
        # 创建类字典
        class_dict = {
            '__module__': class_name,
            '__doc__': f"动态生成的节点类: {class_name}",
            '_template': state_template,
        }
        
        # 添加属性访问器
        cls._add_attribute_accessors(class_dict, base_class, state_template.attrs, state_template.behaviours)
        
        # 添加行为方法
        cls._add_behaviour_methods(class_dict, state_template.behaviours)
        
        # 动态创建类
        new_class = type(class_name, (base_class,), class_dict)
        setattr(module, class_name, new_class)

        return new_class
    
    @classmethod
    def _add_attribute_accessors(cls, class_dict: Dict, base_class: Any, attrs: Dict[str, Any], behaviours: Dict[str, List[Callable]]) -> None:
        """添加属性访问器
        attrs = {attr_type: {attr_name, attr_template}}
        """
        
        def __init__(self, **kwargs):
            # 父类初始化
            base_class.__init__(self, **kwargs)

            # 初始化属性默认值
            for attr_type, attributes in attrs.items():
                for attr_name, attr_template in attributes.items():
                    #!!! 需要检查是否base_class已有同名属性，警告会被覆盖
                    default_value = attr_template.get('value')
                    # 区分普通属性与子类属性
                    if isinstance(default_value, dict) and '_class' in default_value:
                        # 子类属性
                        init_config = default_value.get('init_config', {})
                        runtime_config = kwargs.get(attr_name, {})
                        default_value['init_config'] = utilities.recursive_override_dicts(init_config, runtime_config) # 支持嵌套覆盖
                        self._create_state_instance(attr_name, default_value)
                    else:
                        # 普通属性
                        setattr(self, f"{attr_name}", kwargs.get(attr_name, default_value))
                    # 分类至self._inputs/_states/_parameters
                    self._attr_types[attr_type].append(attr_name)
        
            # 注册行为到分类容器
            for category in ['initialise_behaviours', 'run_behaviours', 'auxiliary_behaviours']:
                if category in behaviours:
                    for behaviour_func in behaviours[category]:
                        #!!! 需要检查是否base_class已有同名行为，警告会被覆盖
                        self._behaviours[category].append(behaviour_func.__name__)

            # 执行初始化行为（post_init）
            for behaviour in behaviours['initialise_behaviours']:
                try:
                    behaviour(self)
                except Exception as e:
                    print(f"初始化行为执行失败: {e}")

        class_dict['__init__'] = __init__
    
    @classmethod
    def _add_behaviour_methods(cls, class_dict: Dict, behaviours: Dict[str, Any]) -> None:
        """直接绑定行为方法到类"""
        
        for category in behaviours:
            for i, behaviour in enumerate(behaviours[category]):
                # 保留原始函数名或生成唯一标识
                func_name = (
                    behaviour.__name__ 
                    if hasattr(behaviour, '__name__') 
                    else f"{category}_{i}"
                )
                #!!! 需要检查是否base_class已有同名方法，警告会被覆盖
                class_dict[func_name] = behaviour
    
    @classmethod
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
    
        source_lines.append('')
        source_lines.append(f'class {class_name}({base_class.__name__}):')
        source_lines.append('    """动态生成的节点类"""')
        source_lines.append('')

        source_lines.append('    def __init__(self, **kwargs):')
        source_lines.append('        super().__init__(**kwargs)')
        source_lines.append('')
        
        # 更新属性汇总
        source_lines.append('        # 初始化属性分类容器')
        # 提取template内新增变量名称并合并至父类的self._attr_types上
        source_lines.append('        # 合并父类属性与新配置属性')
        for attr_type, attr_names in template.attrs.items():
            if attr_names:  # 只处理有属性的类型
                source_lines.append(f'        self._attr_types["{attr_type}"].extend('
                                    f'[attr for attr in {list(attr_names)} if attr not in self._attr_types["{attr_type}"]])')
        # 根据属性类型分类初始化
        for attr_type, attrs in template.attrs.items():
            if not attrs:
                continue
                
            source_lines.append(f'        # NEW {attr_type.upper()} ATTRIBUTES')
            
            for attr_name in attrs:
                attr_template = template.attrs[attr_type][attr_name]
                default_value = attr_template.get('value')
                unit = attr_template.get('unit', '')
                doc = attr_template.get('doc', '')
                
                # 处理默认值
                # 处理类属性（单层）
                if isinstance(default_value, dict) and '_class' in default_value:
                    # 提取类名和配置
                    subclass_name = default_value['_class']
                    init_config = default_value.pop('init_config', {})
                    
                    # 生成显式初始化代码
                    source_lines.append(f'        # 初始化{attr_name}子状态')
                    source_lines.append(f'        self._create_state_instance("{attr_name}",')
                    source_lines.append('             utilities.recursive_override_dicts(')
                    source_lines.append(f'            {repr(default_value)},')
                    source_lines.append('             {"init_config": utilities.recursive_override_dicts(')
                    source_lines.append(f'            {repr(init_config)},')
                    source_lines.append(f'            kwargs.get("{attr_name}", {{}}))')
                    source_lines.append('             })')
                    source_lines.append(f'        )  # {unit} - {doc}')

                # 处理非类属性
                else:
                    if default_value is None:
                        default_repr = 'None'
                    elif isinstance(default_value, (str, int, float, bool, list, tuple)):
                        default_repr = repr(default_value)
                    elif isinstance(default_value, dict):
                        default_repr = repr(default_value)
                    elif hasattr(default_value, '__origin__'):
                        # 处理类型注解
                        default_repr = f'{default_value.__origin__.__name__}()'
                    else:
                        default_repr = repr(default_value)
                    
                    # 生成属性初始化代码
                    source_lines.append(f'        self.{attr_name} = kwargs.get("{attr_name}", {default_repr})  # {unit} - {doc}')
            source_lines.append('')
        
        # 更新行为汇总
        source_lines.append('        # 初始化方法分类容器')
        # 提取template内新增方法名称并合并至父类的self._behaviours上
        source_lines.append('        # 合并父类方法与新配置方法列表')
        for behaviour_type, behaviours in template.behaviours.items():
            if behaviours:  # 只处理有属性的类型
                source_lines.append(f'        self._behaviours["{behaviour_type}"].extend('
                    f'[behaviour_name for behaviour_name in {list(behaviour.__name__ for behaviour in behaviours)} if behaviour_name not in self._behaviours["{behaviour_type}"]])')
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
        # 确保目录存在
        folder_path.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(source_code)
        print(f"类{class_name}代码已保存到: {file_path}")
        
        # 构造需要写入 __init__.py 的导入语句
        import_line = f"from .{class_name.lower()} import {class_name}\n"
        # 如果希望把state最终写为一个node（目录下只有一个类）
        if 'nodes' in str(folder_path):
            # 同时保存state_template到yaml
            yaml_path = folder_path / 'state_template.yaml'
            # 确保当前目录是 Python 包，创建并写入 __init__.py
            init_file = folder_path / '__init__.py'
            if not init_file.exists():
                init_file.write_text(import_line, encoding='utf-8')
            else:
                # 文件已存在，检查是否需要更新
                existing = init_file.read_text(encoding='utf-8')
                if import_line.strip() not in existing:
                    init_file.write_text(import_line, encoding='utf-8')
        # 如果希望把state最终写为一个包含多个states的包
        else:
            yaml_path = folder_path / f'{class_name.lower()}_state_template.yaml'
            # 确保当前目录是 Python 包，追加导入到 __init__.py
            init_file = folder_path / '__init__.py'
            if not init_file.exists():
                # 新建文件，直接写入导入语句
                init_file.write_text(import_line, encoding='utf-8')
            else:
                # 文件已存在，追加导入（避免重复）
                existing = init_file.read_text(encoding='utf-8')
                if import_line.strip() not in existing:
                    with open(init_file, 'a', encoding='utf-8') as f:
                        f.write(import_line)
        # 保存 YAML 模板
        state_class._template.save_to_yaml(yaml_path)
        
        
