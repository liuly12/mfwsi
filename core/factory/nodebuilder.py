# node_name/
#├── state_class.py            # 生成的State/ContainerState类（继承自ContainerState）
#├── iomanager_template.yaml    # I/O配置
#├── state_template.yaml        # （可选）State的原始配置
#├── requirements.txt         # 依赖声明
#├── README.md               # 使用说明
#└── tests/                  # 测试文件
#    └── test_node.py
import sys
import importlib.util
from pathlib import Path
from typing import Dict, Type, List
from core.iomanager import IOManager
from core.templates import IOTemplate
from core.arc import Arc
from datetime import datetime, timedelta

class NodeBuilder:
    """从文件夹构建可导入的节点类"""

    @classmethod
    def build_class_from_folder(cls, folder_path: str) -> Type:
        """
        从文件夹构建节点类
        
        Args:
            folder_path: 包含以下文件的文件夹路径：
                - state_class.py: 包含State类定义
                - iomanager_template.yaml: I/O管理器配置
                - (可选) state_template.yaml: State原始配置
        
        Returns:
            一个可导入的节点类（如WaterTankNode）
        """
        folder = Path(folder_path)
        
        # 1. 加载State类
        state_class = cls._load_state_class(folder / f"{folder.name}.py") # 文件夹名作为state.py的名称
        #!!! 或者可选state_template.yaml?
        
        # 2. 加载IOManager配置
        io_template = cls._load_io_template(folder / "iomanager_template.yaml")
        
        # 3. 动态生成节点类
        node_class = cls._generate_node_class(
            state_class=state_class,
            io_template=io_template
        )
        
        return node_class
    
    @staticmethod
    def _load_state_class(state_file: Path) -> Type:
        if not state_file.exists():
            raise FileNotFoundError(f"State类文件不存在: {state_file}")
    
        # 用文件路径生成唯一的模块名，避免冲突
        module_name = f"dynamic_state_{state_file.stem}"
    
        # 如果已加载过，先清除缓存（方便开发时热更新）
        if module_name in sys.modules:
            del sys.modules[module_name]
    
        spec = importlib.util.spec_from_file_location(module_name, state_file)
        state_module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = state_module  # 关键：手动注册到 sys.modules
        spec.loader.exec_module(state_module)
    
        # 收集模块中唯一的自定义类
        classes = [
            attr for attr_name, attr in vars(state_module).items()
            if isinstance(attr, type) and attr.__module__ == module_name
        ]
    
        if len(classes) == 0:
            raise ValueError(f"在 {state_file} 中未找到任何自定义类")
        if len(classes) > 1:
            raise ValueError(
                f"在 {state_file} 中找到了多个自定义类: {[c.__name__ for c in classes]}，"
                f"预期只有一个类"
            )
    
        return classes[0]
    
    @staticmethod
    def _load_io_template(io_template_file: Path) -> Dict:
        """加载IOManager配置"""
        if not io_template_file.exists():
            raise FileNotFoundError(f"IOManager配置文件不存在: {io_template_file}")
        
        io_template = IOTemplate()
        io_template.load_from_yaml(io_template_file)
        return io_template
    
    @classmethod
    def _generate_node_class(cls, state_class: Type, io_template: 'IOTemplate') -> Type:
        """动态生成节点类"""
        
        class GeneratedNode:
            """动态生成的节点类"""
            
            def __init__(self, init_config = {'node_init_config': {}, 'state_init_config': {}, 'save_config':{}}):
                """
                初始化节点
                
                Args:
                    init_config: 直接传入的初始化配置字典
                    = {node_init_config: {**kwargs}, state_init_config: {**kwargs}, save_config:{}}
                """
                # 1. 加载初始化配置
                node_init_config, state_init_config, save_config = init_config.values()
                
                # 2. 创建State实例（应用初始化配置）
                self.state = state_class(**state_init_config)

                # 3. 创建IOManager实例
                self.iomanager = IOManager(state=self.state, io_template=io_template)
                
                # 4. 初始化其他属性
                self.name = self.state._name
                self._type = state_class.__name__

                self.x, self.y = node_init_config.get('x'), node_init_config.get('y') 
                
                self._save_config = {}
                self._results = {}
                self._add_save_config(save_config)
                
            def run_one_timestep(self):
                """运行一个时间步长"""               
                # 发送请求并获取输入
                self.iomanager.dispatch_requests(request_type = 'input_enquire')

                # 更新IO inputs待运行
                self.iomanager.update_state_from_IO(bc_attr_type = 'inputs')

                # 运行State行为（传递时间步长）
                self.state.run_behaviours()

                # 更新IO outputs待发送
                self.iomanager.update_IO_from_state(bc_attr_type = 'outputs')

                # 发送输出
                self.iomanager.dispatch_requests(request_type = 'output_order')

                # 更新state的边界属性（包括触发residue handler）
                self.iomanager.update_state_from_IO(bc_attr_type = 'outputs')

                # 保存结果
                self.save_results()

                # 更新时间 - 在各自state里
                self.state.t += timedelta(seconds = self.state.delta_t)
                
                # # 如果self.name == 'river', 打印self.iomanager，如果里面的value有volume属性，打印
                # if 'river' in self.name:
                #     print('更新后时间：{self.state.t}')
                #     for attr, records in self.iomanager.input_records.items():
                #         for key, value in records.items():
                #             if isinstance(value, dict):
                #                 for k, v in value.items():
                #                     if hasattr(v, 'volume'):
                #                         print(f"  [{self.name}] {attr}[{key}][{k}].volume = {v.volume}")
                #             elif hasattr(value, 'volume'):
                #                 print(f"  [{self.name}] {attr}[{key}].volume = {value.volume}")
                
                # 重置self.iomanager输入输出记录
                self.iomanager.IO_reset()
                
                # # 如果self.name == 'river', 打印self.iomanager，如果里面的value有volume属性，打印
                # if 'river' in self.name:
                #     for attr, records in self.iomanager.input_records.items():
                #         for key, value in records.items():
                #             if isinstance(value, dict):
                #                 for k, v in value.items():
                #                     if hasattr(v, 'volume'):
                #                         print(f"  [{self.name}] AFTER RESET {attr}[{key}][{k}].volume = {v.volume}")
                #             elif hasattr(value, 'volume'):
                #                 print(f"  [{self.name}] AFTER RESET {attr}[{key}].volume = {value.volume}")
            
            # ------------------------------ 信息传递
            def add_arcs(self, arcs: List[Arc]):
                """添加arcs"""
                for arc in arcs:
                    # 检查这个arc的方向
                    from_node_type, from_node_name = arc.from_node._type, arc.from_node.name
                    to_node_type, to_node_name = arc.to_node._type, arc.to_node.name
                    
                    if self._type == from_node_type and self.name == from_node_name:
                        arc_type = 'sending'
                    elif self._type == to_node_type and self.name == to_node_name:
                        arc_type = 'receiving'
                    
                    # 查询self._connected_arcs里有没有相同的名字，有则警告会被替换
                    if arc.name in self.iomanager.connected_arcs[arc_type]:
                        print(f"警告: {arc_type} Arc {arc.name}于{self.name}里已经存在，将被替换")
                    self.iomanager.connected_arcs[arc_type][arc.name] = arc
            
            def remove_arcs(self, arc_type: str, arc_names: List[str]):
                """移除arcs"""
                for arc_name in arc_names:
                    # 查询self._connected_arcs里有没有arc名字，有则移除，没有则返回消息说没有这个arc
                    if arc_name in self._connected_arcs[arc_type]:
                        del self._connected_arcs[arc_type][arc_name]
                    else:
                        print(f"警告：{arc_type} Arc {arc_name}移除失败，不在{self.name}存在")
            
            @staticmethod
            def to_datetime(time_val):
                """统一转换为datetime对象"""
                if isinstance(time_val, datetime):
                    return time_val
                elif isinstance(time_val, str):
                    # 尝试常见日期时间格式
                    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", 
                                "%Y-%m-%d", "%Y/%m/%d"):
                        try:
                            return datetime.strptime(time_val, fmt)
                        except ValueError:
                            continue
                    raise ValueError(f"无法识别的字符串时间格式: {time_val}")
                elif isinstance(time_val, (int, float)):
                    # 时间戳转换
                    return datetime.fromtimestamp(time_val)
                else:
                    raise TypeError(f"无法识别的时间格式类型: {type(time_val)}")
            
            def save_results(self):
                """根据self._save_config里面设置的需要保存的变量和保存时间步长数的间隔保存"""
                for attr_path, save_setting in self._save_config.items():
                    save_start_time, save_end_time, save_n_t = save_setting
                    save_start_time = self.to_datetime(save_start_time)
                    save_end_time = self.to_datetime(save_end_time)
                    
                    # 判断现在的时间是否在save_start_time, save_end_time之间
                    if save_start_time <= self.state.t <= save_end_time:
                        # 计算当前时间与保存开始时间的差值
                        time_diff = (self.state.t - save_start_time).total_seconds() # 转换为秒
                    
                        # 检查差值是否能整除delta_t与save_n_t的乘积
                        if abs(time_diff % (self.state.delta_t * save_n_t)) < 1e-9:
                            value = None
                            error_msgs = []
                            
                            # 尝试1: 从 state 获取
                            try:
                                value = eval(f"self.state.{attr_path}")
                            except Exception as e:
                                error_msgs.append(f"self.state.{attr_path}: {type(e).__name__}: {e}")
                            
                            # 尝试2: 如果 state 中没有，尝试全局获取
                            if value is None:
                                try:
                                    value = eval(f"{attr_path}")
                                    # 验证获取的值不是字符串本身
                                    if isinstance(value, str) and value == attr_path.strip():
                                        raise ValueError(f"eval 返回了字符串本身，'{attr_path}' 未定义为变量")
                                except Exception as e:
                                    error_msgs.append(f"全局 '{attr_path}': {type(e).__name__}: {e}")
                            
                            # 如果都失败了，抛出详细错误
                            if value is None and error_msgs:
                                raise RuntimeError(
                                    f"【结果保存失败】'{attr_path}' 获取失败:\n" + 
                                    "\n".join(f"  {msg}" for msg in error_msgs)
                                )
                            
                            # 保存结果
                            if value is not None:
                                self._results[attr_path][self.state.t] = value
        
            def _add_save_config(self, save_config: Dict[str, tuple]):
                """添加保存配置"""
                for expr, save_setting in save_config.items():
                    self._save_config[expr] = save_setting
                    self._results[expr] = {}

            def get_results(self) -> Dict:
                """获取保存的结果"""
                return self._results.copy()
        
        # 设置类名
        GeneratedNode.__name__ = f"{state_class.__name__.replace('State', 'Node')}"
        GeneratedNode.__qualname__ = GeneratedNode.__name__
        
        return GeneratedNode
