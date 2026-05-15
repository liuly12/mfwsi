import core.utilities as utilities
import core.constants as constants
from core.state import State as State
import torch as torch
import os as os

class ResidualLSTM(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        # 合并父类属性与新配置属性
        self._attr_types["states"].extend([attr for attr in ['lstm', 'fc1', 'fc2', 'relu', 'drop', 'buffer', 'simulated_vars', 'observed_vars', 'auxiliary_vars', 'corrected_vars', 'input_dim', 'output_dim', 'optimizer', 'criterion', 'is_trained'] if attr not in self._attr_types["states"]])
        self._attr_types["parameters"].extend([attr for attr in ['var_config', 'seq_length', 'hidden_size', 'num_layers', 'dropout', 'learning_rate', 'model_file', 'device'] if attr not in self._attr_types["parameters"]])
        # NEW STATES ATTRIBUTES
        self.lstm = kwargs.get("lstm", None)  # - - nn.LSTM 实例
        self.fc1 = kwargs.get("fc1", None)  # - - nn.Linear 实例
        self.fc2 = kwargs.get("fc2", None)  # - - nn.Linear 实例
        self.relu = kwargs.get("relu", None)  # - - nn.ReLU 实例
        self.drop = kwargs.get("drop", None)  # - - nn.Dropout 实例
        self.buffer = kwargs.get("buffer", [])  # - - 滑动窗口缓冲区
        self.simulated_vars = kwargs.get("simulated_vars", [])  # - - 模拟变量名列表
        self.observed_vars = kwargs.get("observed_vars", [])  # - - 观测变量名列表
        self.auxiliary_vars = kwargs.get("auxiliary_vars", [])  # - - 辅助变量名列表
        self.corrected_vars = kwargs.get("corrected_vars", [])  # - - 校正输出变量名列表
        self.input_dim = kwargs.get("input_dim", 0)  # - - LSTM输入维度
        self.output_dim = kwargs.get("output_dim", 0)  # - - LSTM输出维度
        self.optimizer = kwargs.get("optimizer", None)  # - - 优化器实例
        self.criterion = kwargs.get("criterion", None)  # - - 损失函数
        self.is_trained = kwargs.get("is_trained", False)  # - - 是否已完成训练

        # NEW PARAMETERS ATTRIBUTES
        self.var_config = kwargs.get("var_config", {})  # - - 变量配置字典。格式: {"var_name": {"type": "simulated|observed|auxiliary", "default": 0.0}}
        self.seq_length = kwargs.get("seq_length", 24)  # - - 回溯窗口长度
        self.hidden_size = kwargs.get("hidden_size", 64)  # - - LSTM隐藏层维度
        self.num_layers = kwargs.get("num_layers", 2)  # - - LSTM层数
        self.dropout = kwargs.get("dropout", 0.2)  # - - Dropout比率
        self.learning_rate = kwargs.get("learning_rate", 0.001)  # - - 训练学习率
        self.model_file = kwargs.get("model_file", 'corrector_pure.pt')  # - - 权重保存路径
        self.device = kwargs.get("device", 'cpu')  # - - 计算设备

        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['initialize'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['step'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['forward_pass', 'save', '_make_input_tensor', '_build_current_features', '_push_buffer', '_parse_var_config'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # 执行初始化行为
        self.initialize()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def initialize(self):
        """初始化：创建 nn.Module 实例，直接赋给 self 属性"""
    
        self._parse_var_config()
    
        # 直接创建 nn.Module 实例，不定义任何新类
        self.lstm = torch.nn.LSTM(
            input_size=self.input_dim,
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            batch_first=True,
            dropout=self.dropout if self.num_layers > 1 else 0.0
        ).to(self.device)
    
        self.fc1 = torch.nn.Linear(self.hidden_size, self.hidden_size // 2).to(self.device)
        self.fc2 = torch.nn.Linear(self.hidden_size // 2, self.output_dim).to(self.device)
        self.relu = torch.nn.ReLU()
        self.drop = torch.nn.Dropout(self.dropout)
    
        # 如果需要对 nn.Module 实例做额外修改，就在这里做
        # 比如给 fc1 的权重做特殊初始化：
        # nn.init.xavier_uniform_(self.fc1.weight)
    
        # 加载已有权重
        if os.path.exists(self.model_file):
            state_dict = torch.load(self.model_file, map_location=self.device)
            self.lstm.load_state_dict(state_dict['lstm'])
            self.fc1.load_state_dict(state_dict['fc1'])
            self.fc2.load_state_dict(state_dict['fc2'])
            self.is_trained = True
    
        # 优化器
        all_params = (list(self.lstm.parameters()) +
                      list(self.fc1.parameters()) +
                      list(self.fc2.parameters()))
        self.optimizer = torch.optim.Adam(all_params, lr=self.learning_rate)
        self.criterion = torch.nn.MSELoss()
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def step(self):
        """每个时间步：训练或推理"""
    
        self._push_buffer()
        x = self._make_input_tensor()
    
        if x is None:
            for i, sim_var in enumerate(self.simulated_vars):
                setattr(self, self.corrected_vars[i], getattr(self, sim_var, 0.0))
            return
    
        has_all_obs = all(getattr(self, v, None) is not None for v in self.observed_vars)
    
        if has_all_obs:
            # 训练模式
            self.lstm.train()
            self.fc1.train()
            self.fc2.train()
    
            true_residuals = []
            for i, sim_var in enumerate(self.simulated_vars):
                obs_val = getattr(self, self.observed_vars[i], 0.0)
                sim_val = getattr(self, sim_var, 0.0)
                true_residuals.append(obs_val - sim_val)
    
            target = torch.tensor([true_residuals], dtype=torch.float32, device=self.device)
            predicted = self.forward_pass(x)
            loss = self.criterion(predicted, target)
    
            self.optimizer.zero_grad()
            loss.backward()
            self.optimizer.step()
    
            residuals = predicted.detach().cpu().numpy().flatten()
            self.is_trained = True
    
        else:
            # 推理模式
            self.lstm.eval()
            self.fc1.eval()
            self.fc2.eval()
    
            with torch.no_grad():
                predicted = self.forward_pass(x)
            residuals = predicted.cpu().numpy().flatten()
    
        for i, sim_var in enumerate(self.simulated_vars):
            corrected_val = getattr(self, sim_var, 0.0) + residuals[i]
            setattr(self, self.corrected_vars[i], max(0.0, corrected_val))
    
        # print(self.flow_sim, self.flow_obs, self.rainfall, self.flow_corrected)
        print(f"sim={getattr(self, sim_var)}, residual={residuals[i]}, corrected={corrected_val}")
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def forward_pass(self, x):
        """
        直接操作 self.lstm、self.fc1、self.fc2 等 nn.Module 实例。
        没有 ResidualLSTM 类，没有 LSTMBlock 类，什么都没有。
        """
        lstm_out, _ = self.lstm(x)
        last_step = lstm_out[:, -1, :]
        out = self.fc1(last_step)
        out = self.relu(out)
        out = self.drop(out)
        out = self.fc2(out)
        return out
    
    def save(self):
        """保存权重"""
        torch.save({
            'lstm': self.lstm.state_dict(),
            'fc1': self.fc1.state_dict(),
            'fc2': self.fc2.state_dict(),
        }, self.model_file)
    
    def _make_input_tensor(self):
        """从缓冲区构建LSTM输入张量"""
        if len(self.buffer) < self.seq_length:
            return None
        window = self.buffer[-self.seq_length:]
        return torch.tensor([window], dtype=torch.float32, device=self.device)
    
    def _build_current_features(self):
        """从当前变量值构建特征向量"""
        features = []
        for var in self.simulated_vars:
            features.append(float(getattr(self, var, 0.0)))
    
        has_all_obs = all(getattr(self, v, None) is not None for v in self.observed_vars)
        if has_all_obs:
            for var in self.observed_vars:
                features.append(float(getattr(self, var, 0.0)))
        else:
            for var in self.corrected_vars:
                features.append(float(getattr(self, var, 0.0)))
    
        for var in self.auxiliary_vars:
            features.append(float(getattr(self, var, 0.0)))
    
        return features
    
    def _push_buffer(self):
        """将当前特征推入缓冲区"""
        features = self._build_current_features()
        self.buffer.append(features)
        if len(self.buffer) > self.seq_length * 3:
            self.buffer = self.buffer[-self.seq_length * 3:]
    
    def _parse_var_config(self):
        """解析 var_config，分类变量并动态创建属性"""
        self.simulated_vars.clear()
        self.observed_vars.clear()
        self.auxiliary_vars.clear()
        self.corrected_vars.clear()
    
        for var_name, cfg in self.var_config.items():
            var_type = cfg.get('type', 'auxiliary')
            default = cfg.get('default', 0.0)
    
            if var_type == 'simulated':
                self.simulated_vars.append(var_name)
                corrected_name = var_name.replace('_sim', '_corrected')
                if corrected_name == var_name:
                    corrected_name = var_name + '_corrected'
                self.corrected_vars.append(corrected_name)
                setattr(self, var_name, default)
                self._attr_types['inputs'].append(var_name) # 补充属性类型
                setattr(self, corrected_name, default)
                self._attr_types['outputs'].append(corrected_name)
    
            elif var_type == 'observed':
                self.observed_vars.append(var_name)
                setattr(self, var_name, default)
                self._attr_types['inputs'].append(var_name)
    
            elif var_type == 'auxiliary':
                self.auxiliary_vars.append(var_name)
                setattr(self, var_name, default)
                self._attr_types['inputs'].append(var_name)
    
        self.input_dim = len(self.simulated_vars) + len(self.observed_vars) + len(self.auxiliary_vars)
        self.output_dim = len(self.simulated_vars)
    