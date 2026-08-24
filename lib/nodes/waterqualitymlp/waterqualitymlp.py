import core.utilities as utilities
import core.constants as constants
from core.state import State as State
import torch as torch
import os as os
import numpy as np
import pandas as pd

class WaterQualityMLP(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("states", []).extend([attr for attr in ['fc1', 'fc2', 'fc3', 'relu', 'drop', 'input_vars', 'output_vars', 'input_dim', 'output_dim', 'is_trained', 'training_stats', 'feature_mean', 'feature_std', 'target_mean', 'target_std'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['var_config', 'wfdid', 'hidden_size', 'dropout', 'learning_rate', 'num_epochs', 'force_retrain', 'device', 'model_dir', 'model_file', 'training_data_path', 'training_target_vars'] if attr not in self._attr_types["parameters"]])

        # NEW STATES ATTRIBUTES
        self.fc1 = kwargs.get("fc1")

        # - - nn.Linear
        self.fc2 = kwargs.get("fc2")

        # - - nn.Linear
        self.fc3 = kwargs.get("fc3")

        # - - nn.Linear
        self.relu = kwargs.get("relu")

        # - - nn.ReLU
        self.drop = kwargs.get("drop")

        # - - nn.Dropout
        self.input_vars = kwargs.get("input_vars", [])

        # - - 输入变量名列表
        self.output_vars = kwargs.get("output_vars", [])

        # - - 输出变量名列表
        self.input_dim = kwargs.get("input_dim", 0)

        # - - 输入维度
        self.output_dim = kwargs.get("output_dim", 0)

        # - - 输出维度
        self.is_trained = kwargs.get("is_trained", False)

        # - - 是否已训练
        self.training_stats = kwargs.get("training_stats", {})

        # - - 训练统计
        self.feature_mean = kwargs.get("feature_mean")

        # - - 特征均值
        self.feature_std = kwargs.get("feature_std")

        # - - 特征标准差
        self.target_mean = kwargs.get("target_mean")

        # - - 目标均值
        self.target_std = kwargs.get("target_std")

        # - - 目标标准差
        # NEW PARAMETERS ATTRIBUTES
        self.var_config = kwargs.get("var_config", {})

        # - - 变量配置字典
        self.wfdid = kwargs.get("wfdid", '')

        # - - 流域ID
        self.hidden_size = kwargs.get("hidden_size", 12)

        # - - 隐藏层维度
        self.dropout = kwargs.get("dropout", 0.0)

        # - - Dropout比率
        self.learning_rate = kwargs.get("learning_rate", 0.001)

        # - - 学习率
        self.num_epochs = kwargs.get("num_epochs", 200)

        # - - 训练轮数
        self.force_retrain = kwargs.get("force_retrain", False)

        # - - 是否强制重新训练
        self.device = kwargs.get("device", 'cpu')

        # - - 计算设备
        self.model_dir = kwargs.get("model_dir", './models')

        # - - 模型保存目录
        self.model_file = kwargs.get("model_file", '')

        # - - 模型文件路径（可自动生成）
        self.training_data_path = kwargs.get("training_data_path")

        # - - 训练数据路径
        self.training_target_vars = kwargs.get("training_target_vars", [])

        # - - 训练目标变量
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['initialize'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['step'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['_parse_var_config', '_load_training_data', '_train_model', '_save_model', '_load_pretrained_model', '_auto_generate_model_path', '_build_model_structure', '_plot_training_curves', '_print_training_summary'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # 执行初始化行为
        self.initialize()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def initialize(self):
        """初始化：自动判断训练或加载"""
        
        self._parse_var_config()
        self._auto_generate_model_path()
        self._build_model_structure()
        
        if os.path.exists(self.model_file) and not self.force_retrain:
            print(f"流域 {self.wfdid}: 发现预训练模型，直接加载")
            self._load_pretrained_model()
            self._print_training_summary()
            
        elif self.training_data_path is not None:
            print(f"流域 {self.wfdid}: 未找到模型，开始训练MLP...")
            features, targets = self._load_training_data()
            if features is not None and targets is not None:
                self._train_model(features, targets)
                self._save_model()
                self._print_training_summary()
                self._plot_training_curves()
            else:
                print(f"流域 {self.wfdid}: 训练数据不足，使用随机初始化")
                
        else:
            print(f"流域 {self.wfdid}: 无模型且无训练数据，使用随机初始化（仅用于调试）")
        
        if self.is_trained:
            self.fc1.eval()
            self.fc2.eval()
            self.fc3.eval()
            print(f"流域 {self.wfdid}: MLP模型已准备好进行预测")
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
    def step(self):
        """推理步骤：直接用当前输入预测"""
        features = np.array([float(getattr(self, var, 0.0)) for var in self.input_vars], dtype=np.float32)    
        features_norm = (features - self.feature_mean) / self.feature_std
        x = torch.tensor(features_norm, dtype=torch.float32, device=self.device).unsqueeze(0)
        
        with torch.no_grad():
            pred_norm = self.fc3(self.drop(self.relu(self.fc2(self.relu(self.fc1(x))))))
            pred_raw = pred_norm.cpu().numpy().flatten() * self.target_std + self.target_mean
        
        for i, var in enumerate(self.output_vars):
            setattr(self, var, max(0.0, pred_raw[i]))
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def _parse_var_config(self):
        """解析变量配置"""
        self.input_vars.clear()
        self.output_vars.clear()
    
        for var_name, cfg in self.var_config.items():
            var_type = cfg.get('type', 'input')
            default = cfg.get('default', 0.0)
    
            if var_type == 'input':
                self.input_vars.append(var_name)
                setattr(self, var_name, default)
                self._attr_types['inputs'].append(var_name)
    
            elif var_type == 'output':
                self.output_vars.append(var_name)
                setattr(self, var_name, default)
                self._attr_types['outputs'].append(var_name)
    
        self.input_dim = len(self.input_vars)
        self.output_dim = len(self.output_vars)
        
        print(f"流域 {self.wfdid}: 输入变量={self.input_vars}, 输出变量={self.output_vars}")
    
    def _load_training_data(self):
        """加载训练数据（不需要滑动窗口）"""
        if self.training_data_path is None:
            return None, None
        
        data = pd.read_csv(self.training_data_path)
    
        if len(data) == 0:
            print(f"流域 {self.wfdid}: 无训练数据")
            return None, None
        
        target_vars = self.training_target_vars if self.training_target_vars else self.output_vars
        data = data.fillna(0)
        
        # 直接取每行的特征和目标
        features = data[self.input_vars].values.astype(np.float32)
        targets = data[target_vars].values.astype(np.float32)
        
        # 数据标准化
        self.feature_mean = features.mean(axis=0)
        self.feature_std = features.std(axis=0) + 1e-8
        self.target_mean = targets.mean(axis=0)
        self.target_std = targets.std(axis=0) + 1e-8
        
        features_norm = (features - self.feature_mean) / self.feature_std
        targets_norm = (targets - self.target_mean) / self.target_std
        
        print(f"流域 {self.wfdid}: {len(features)} 个训练样本")
        return (torch.tensor(features_norm, dtype=torch.float32),
                torch.tensor(targets_norm, dtype=torch.float32))
    
    def _train_model(self, features, targets):
        """训练MLP模型"""
        print(f"流域 {self.wfdid} ({self.output_vars[0]}): 开始训练MLP...")
        
        n_samples = len(features)
        n_train = int(n_samples * 0.8)
        
        if n_train < 1 or (n_samples - n_train) < 1:
            print(f"流域 {self.wfdid}: 样本数不足")
            n_train = n_samples
        
        # 按时间顺序划分，不随机
        train_f, train_t = features[:n_train], targets[:n_train]
        val_f, val_t = features[n_train:], targets[n_train:]
        
        train_loader = torch.utils.data.DataLoader(
            torch.utils.data.TensorDataset(train_f, train_t), 
            batch_size=min(16, n_train), shuffle=True)
        val_loader = torch.utils.data.DataLoader(
            torch.utils.data.TensorDataset(val_f, val_t), 
            batch_size=min(16, n_samples - n_train), shuffle=False)
        
        all_params = list(self.fc1.parameters()) + list(self.fc2.parameters()) + list(self.fc3.parameters())
        optimizer = torch.optim.Adam(all_params, lr=self.learning_rate, weight_decay=1e-5)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=40, factor=0.5)
        criterion = torch.nn.MSELoss()
        
        train_losses, val_losses = [], []
        best_val_loss = float('inf')
        best_state = None
        best_epoch = 0
        
        print(f"训练样本: {n_train}, 验证样本: {n_samples - n_train}")
        
        for epoch in range(self.num_epochs):
            self.fc1.train(); self.fc2.train(); self.fc3.train()
            train_loss = 0.0
            for bf, bt in train_loader:
                bf, bt = bf.to(self.device), bt.to(self.device)
                pred = self.fc3(self.drop(self.relu(self.fc2(self.relu(self.fc1(bf))))))
                loss = criterion(pred, bt)
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                train_loss += loss.item()
            
            avg_train_loss = train_loss / len(train_loader)
            train_losses.append(avg_train_loss)
            
            self.fc1.eval(); self.fc2.eval(); self.fc3.eval()
            val_loss = 0.0
            all_val_preds, all_val_targs = [], []
            with torch.no_grad():
                for bf, bt in val_loader:
                    bf, bt = bf.to(self.device), bt.to(self.device)
                    pred = self.fc3(self.drop(self.relu(self.fc2(self.relu(self.fc1(bf))))))
                    loss = criterion(pred, bt)
                    val_loss += loss.item()
                    all_val_preds.append(pred.cpu())
                    all_val_targs.append(bt.cpu())
            
            avg_val_loss = val_loss / len(val_loader)
            val_losses.append(avg_val_loss)
            scheduler.step(avg_val_loss)
            
            if avg_val_loss < best_val_loss:
                best_val_loss = avg_val_loss
                best_epoch = epoch + 1
                best_state = {
                    'fc1': {k: v.clone() for k, v in self.fc1.state_dict().items()},
                    'fc2': {k: v.clone() for k, v in self.fc2.state_dict().items()},
                    'fc3': {k: v.clone() for k, v in self.fc3.state_dict().items()},
                }
            
            if (epoch + 1) % 20 == 0:
                print(f"Epoch [{epoch+1}/{self.num_epochs}] - Train: {avg_train_loss:.6f}, Val: {avg_val_loss:.6f}")
        
        # 恢复最佳模型
        self.fc1.load_state_dict(best_state['fc1'])
        self.fc2.load_state_dict(best_state['fc2'])
        self.fc3.load_state_dict(best_state['fc3'])
        
        # 用最佳模型预测全部数据（用于绘图）
        self.fc1.eval(); self.fc2.eval(); self.fc3.eval()
        all_preds_norm, all_targs_norm = [], []
        with torch.no_grad():
            for i in range(0, n_samples, 16):
                bf = features[i:i+16].to(self.device)
                bt = targets[i:i+16].to(self.device)
                pred = self.fc3(self.drop(self.relu(self.fc2(self.relu(self.fc1(bf))))))
                all_preds_norm.append(pred.cpu())
                all_targs_norm.append(bt.cpu())
        
        all_preds_norm = torch.cat(all_preds_norm, dim=0)
        all_targs_norm = torch.cat(all_targs_norm, dim=0)
        
        # 反标准化
        t_mean = torch.tensor(self.target_mean, dtype=torch.float32)
        t_std = torch.tensor(self.target_std, dtype=torch.float32)
        all_preds_raw = all_preds_norm * t_std + t_mean
        all_targs_raw = all_targs_norm * t_std + t_mean
        
        # 验证集指标
        val_preds = all_preds_raw[n_train:]
        val_targs = all_targs_raw[n_train:]
        
        rmse = torch.sqrt(torch.mean((val_preds - val_targs) ** 2)).item()
        mae = torch.mean(torch.abs(val_preds - val_targs)).item()
        num = torch.sum((val_targs - val_preds) ** 2)
        den = torch.sum((val_targs - torch.mean(val_targs)) ** 2)
        nse = (1 - num / den).item() if den > 0 else float('-inf')
        
        per_var_metrics = {}
        for i, var_name in enumerate(self.output_vars):
            p = val_preds[:, i]; t = val_targs[:, i]
            r = torch.sqrt(torch.mean((p - t) ** 2)).item()
            m = torch.mean(torch.abs(p - t)).item()
            num_i = torch.sum((t - p) ** 2)
            den_i = torch.sum((t - torch.mean(t)) ** 2)
            n = (1 - num_i / den_i).item() if den_i > 0 else float('-inf')
            per_var_metrics[var_name] = {
                'rmse': r, 'mae': m, 'nse': n,
                'obs_mean': torch.mean(t).item(), 'obs_std': torch.std(t).item(),
                'pred_mean': torch.mean(p).item(), 'pred_std': torch.std(p).item(),
            }
        
        self.is_trained = True
        self.training_stats = {
            'final_train_loss': avg_train_loss,
            'best_val_loss': best_val_loss,
            'best_epoch': best_epoch,
            'per_var_metrics': per_var_metrics,
            'train_losses': train_losses,
            'val_losses': val_losses,
            'num_train': n_train,
            'num_val': n_samples - n_train,
            'all_predictions': all_preds_raw.numpy(),
            'all_targets': all_targs_raw.numpy(),
        }
        
        print(f"\n{'='*60}")
        print(f"流域 {self.wfdid} ({self.output_vars[0]}) MLP训练完成!")
        print(f"{'='*60}")
        for var_name, m in per_var_metrics.items():
            print(f"  {var_name}: NSE={m['nse']:.4f}, RMSE={m['rmse']:.4f}, MAE={m['mae']:.4f}")
            print(f"    观测均值: {m['obs_mean']:.4f}, 预测均值: {m['pred_mean']:.4f}")
        print(f"{'='*60}\n")
        
        return self.training_stats
    
    def _save_model(self):
        """保存模型"""
        torch.save({
            'fc1': self.fc1.state_dict(),
            'fc2': self.fc2.state_dict(),
            'fc3': self.fc3.state_dict(),
            'feature_mean': self.feature_mean,
            'feature_std': self.feature_std,
            'target_mean': self.target_mean,
            'target_std': self.target_std,
            'input_vars': self.input_vars,
            'output_vars': self.output_vars,
            'wfdid': self.wfdid,
            'training_stats': self.training_stats,
        }, self.model_file)
        print(f"流域 {self.wfdid}: 模型已保存到 {self.model_file}")
    
    def _load_pretrained_model(self):
        """加载预训练模型"""
        checkpoint = torch.load(self.model_file, map_location=self.device, weights_only=False)
        self.fc1.load_state_dict(checkpoint['fc1'])
        self.fc2.load_state_dict(checkpoint['fc2'])
        self.fc3.load_state_dict(checkpoint['fc3'])
        self.feature_mean = checkpoint['feature_mean']
        self.feature_std = checkpoint['feature_std']
        self.target_mean = checkpoint['target_mean']
        self.target_std = checkpoint['target_std']
        self.training_stats = checkpoint.get('training_stats', {})
        self.is_trained = True
        print(f"流域 {self.wfdid}: 已加载预训练MLP模型")
    
    def _auto_generate_model_path(self):
        """自动生成模型路径"""
        if self.model_file:
            return
        
        os.makedirs(self.model_dir, exist_ok=True)
        output_str = '_'.join(self.output_vars)
        model_name = f"wq_mlp_{self.wfdid}_{output_str}_h{self.hidden_size}.pt"
        self.model_file = os.path.join(self.model_dir, model_name)
    
    def _build_model_structure(self):
        """创建MLP模型：3层全连接"""
        self.fc1 = torch.nn.Linear(self.input_dim, self.hidden_size).to(self.device)
        self.fc2 = torch.nn.Linear(self.hidden_size, self.hidden_size // 2).to(self.device)
        self.fc3 = torch.nn.Linear(self.hidden_size // 2, self.output_dim).to(self.device)
        self.relu = torch.nn.ReLU()
        self.drop = torch.nn.Dropout(self.dropout)
    
    def _plot_training_curves(self):
        """绘制训练曲线 + 时间序列对比图"""
        import matplotlib.pyplot as plt
        
        stats = self.training_stats
        output_str = '_'.join(self.output_vars)
        n_train = stats['num_train']
        
        fig, axes = plt.subplots(1, 2, figsize=(16, 5))
        
        # ====== 1. 损失曲线 ======
        ax = axes[0]
        ax.plot(stats['train_losses'], label='Train Loss', linewidth=1.5)
        ax.plot(stats['val_losses'], label='Validation Loss', linewidth=1.5)
        best_epoch = stats.get('best_epoch', 0)
        if best_epoch > 0:
            ax.axvline(x=best_epoch - 1, color='r', linestyle='--', alpha=0.5,
                       label=f'Best (Epoch {best_epoch})')
        ax.set_xlabel('Epoch')
        ax.set_ylabel('MSE Loss (standardized)')
        ax.set_title(f'Training Curves - {self._name}')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # ====== 2. 时间序列：观测值（散点）+ 预测值（线） ======
        ax = axes[1]
        preds = stats['all_predictions'].flatten()
        targs = stats['all_targets'].flatten()
        x = range(len(preds))
        
        ax.scatter(x, targs, c='black', s=12, marker='o', alpha=0.8, label='Observed')
        ax.plot(x[:n_train], preds[:n_train], c='blue', linewidth=1.5, alpha=0.7, label='Predicted (Train)')
        ax.plot(x[n_train:], preds[n_train:], c='green', linewidth=1.5, alpha=0.9, label='Predicted (Val)')
        ax.axvline(x=n_train, color='red', linestyle='--', alpha=0.5, label='Train/Val Split')
        
        ax.set_xlabel('Sample Index')
        ax.set_ylabel(output_str)
        ax.set_title(f'Time Series Fit - {self._name}')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        os.makedirs(self.model_dir, exist_ok=True)
        plot_path = os.path.join(self.model_dir, f"training_curves_{self.wfdid}_{output_str}.png")
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        print(f"训练曲线已保存: {plot_path}")
        plt.close()
        
        # 把用于绘图的数据保存下来以便未来查看和复原这些图片，包括观测值/预测值/损失曲线的数据
        # ==================== 保存绘图数据 ====================
        plot_data = {
            'sample_index': list(range(len(preds))),
            'observed': targs.tolist(),
            'predicted': preds.tolist(),
            'is_train': [1 if i < n_train else 0 for i in range(len(preds))],
        }
        plot_df = pd.DataFrame(plot_data)
        csv_path = os.path.join(self.model_dir, f"train_data_{self.wfdid}_{output_str}.csv")
        plot_df.to_csv(csv_path, index=False)
        
        # 保存损失曲线数据
        loss_data = {
            'epoch': list(range(1, len(stats['train_losses']) + 1)),
            'train_loss': stats['train_losses'],
            'val_loss': stats['val_losses'],
            'best_epoch': [best_epoch] * len(stats['train_losses']),
        }
        loss_df = pd.DataFrame(loss_data)
        loss_csv_path = os.path.join(self.model_dir, f"loss_data_{self.wfdid}_{output_str}.csv")
        loss_df.to_csv(loss_csv_path, index=False)
        
        print(f"绘图数据已保存: {csv_path}")
        print(f"损失数据已保存: {loss_csv_path}")
    
    def _print_training_summary(self):
        """打印并保存训练摘要"""
        stats = self.training_stats
        if not stats:
            return
        
        output_str = '_'.join(self.output_vars)
        
        # 控制台打印
        print(f"\n{'='*60}")
        print(f"流域 {self.wfdid} ({output_str}) 训练摘要")
        print(f"{'='*60}")
        print(f"训练样本: {stats.get('num_train', 'N/A')}, 验证样本: {stats.get('num_val', 'N/A')}")
        print(f"最佳验证损失: {stats.get('best_val_loss', 0):.6f} (Epoch {stats.get('best_epoch', 'N/A')})")
        
        per_var = stats.get('per_var_metrics', {})
        for var_name, metrics in per_var.items():
            print(f"\n  {var_name}:")
            print(f"    NSE: {metrics['nse']:.4f}")
            print(f"    RMSE: {metrics['rmse']:.4f}, MAE: {metrics['mae']:.4f}")
            print(f"    观测均值: {metrics['obs_mean']:.4f}, 预测均值: {metrics['pred_mean']:.4f}")
        print(f"{'='*60}\n")
        
        # 保存TXT
        os.makedirs(self.model_dir, exist_ok=True)
        txt_path = os.path.join(self.model_dir, f"training_summary_{self.wfdid}_{output_str}.txt")
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(f"流域 {self.wfdid} ({output_str}) MLP训练摘要\n")
            f.write(f"{'='*60}\n")
            f.write(f"训练样本: {stats.get('num_train', 'N/A')}, 验证样本: {stats.get('num_val', 'N/A')}\n")
            f.write(f"最佳验证损失: {stats.get('best_val_loss', 0):.6f} (Epoch {stats.get('best_epoch', 'N/A')})\n")
            for var_name, metrics in per_var.items():
                f.write(f"\n  {var_name}:\n")
                f.write(f"    NSE: {metrics['nse']:.4f}\n")
                f.write(f"    RMSE: {metrics['rmse']:.4f}, MAE: {metrics['mae']:.4f}\n")
                f.write(f"    观测均值: {metrics['obs_mean']:.4f}, 预测均值: {metrics['pred_mean']:.4f}\n")
        print(f"训练摘要已保存: {txt_path}")
        
        # 保存CSV
        csv_path = os.path.join(self.model_dir, f"training_summary_{self.wfdid}_{output_str}.csv")
        rows = []
        for var_name, metrics in per_var.items():
            rows.append({
                'wfdid': self.wfdid, 'variable': var_name,
                'rmse': metrics['rmse'], 'mae': metrics['mae'], 'nse': metrics['nse'],
                'obs_mean': metrics['obs_mean'], 'pred_mean': metrics['pred_mean'],
                'train_samples': stats.get('num_train', 0), 'val_samples': stats.get('num_val', 0),
                'best_epoch': stats.get('best_epoch', 0), 'best_val_loss': stats.get('best_val_loss', 0),
            })
        pd.DataFrame(rows).to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f"训练摘要已保存: {csv_path}")
    