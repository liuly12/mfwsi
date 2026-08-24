import core.utilities as utilities
import core.constants as constants
from core.state import State as State
from datetime import datetime as datetime

class DataStorage(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['timeseries_data', 'constant_data'] if attr not in self._attr_types["parameters"]])

        # NEW PARAMETERS ATTRIBUTES
        self.timeseries_data = kwargs.get("timeseries_data", {})

        # - - 时变数据
        self.constant_data = kwargs.get("constant_data", {})

        # - - 不变数据
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['initialise_data_attrs', 'transform_fmt'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['update_data'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['to_datetime'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # 执行初始化行为
        self.initialise_data_attrs()
        self.transform_fmt()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def initialise_data_attrs(self):
        """将data的名称创立属性，以便其他node查询"""
        for data_type in ['timeseries_data', 'constant_data']:
            data_storage = getattr(self, data_type)
            for data_name, data in data_storage.items():
                if data_type == 'timeseries_data':
                    # 对于timeseries data初始化None，后续会更新
                    setattr(self, data_name, None)
                else:
                    # 对于constant data初始化数值
                    setattr(self, data_name, data)
                self._attr_types['states'].append(data_name)
    
    def transform_fmt(self):
        """将timeseries_data里的data format转换为datetime格式，便于update_data更新"""
        # 检查时间格式，如果是str/timstamp转换为datetime，如果是其他形式报错为unrecognised format
        for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
            time_trans = self.to_datetime(timeseries_data_values.keys())
            self.timeseries_data[timeseries_data_name] = dict(zip(time_trans, timeseries_data_values.values()))
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def update_data(self):
        """
        根据时间步长更新state属性的数据，对与constant data不更新
        """
        for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
            if self.t in timeseries_data_values:
                setattr(self, timeseries_data_name, timeseries_data_values.get(self.t))
                if hasattr(self, 'rainfall') and '5min' in self._name:
                    print('[DATASTORAGE!!!!!]', self._name, self.t, self.rainfall)
            else:
                raise KeyError(f'数据{timeseries_data_name}不包含时间{self.t}的数值，请检查并重新载入数据')
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def to_datetime(self, time_vals: 'List'):
        """统一转换为datetime对象"""
        time_trans = []
        for time_val in time_vals:
            if isinstance(time_val, datetime):
                time_trans.append(time_val)
            elif isinstance(time_val, str):
                # 尝试常见日期时间格式
                SUCCEEDED_TRANS = False
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", 
                            "%Y-%m-%d", "%Y/%m/%d"):
                    try:
                        time_trans.append(datetime.strptime(time_val, fmt))
                        SUCCEEDED_TRANS = True
                        break
                    except ValueError:
                        continue
                if not SUCCEEDED_TRANS:
                    raise ValueError(f"无法识别的字符串时间格式: {time_val}")
            elif isinstance(time_val, (int, float)):
                # 时间戳转换
                time_trans.append(datetime.fromtimestamp(time_val))
            else:
                raise TypeError(f"无法识别的时间格式类型: {type(time_val)}")
        return time_trans
    