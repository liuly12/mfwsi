# -*- coding: utf-8 -*-
"""
Created on Sun May 10 15:55:51 2026

@author: leyan
"""
from core.templates import StateTemplate
from core.factory import StateBuilder
import torch
import os
import numpy as np

statetemplate = StateTemplate(class_name='WaterQualityLSTM', base_class='State')

# ========== 用户变量配置 ==========
statetemplate.add_attr('var_config', 'parameters', {}, '-', '变量配置字典')

# ========== 模型结构参数 ==========
statetemplate.add_attr('wfdid', 'parameters', '', '-', '流域ID，用于区分不同流域的模型')
statetemplate.add_attr('seq_length', 'parameters', 24, '-', '回溯窗口长度')
statetemplate.add_attr('hidden_size', 'parameters', 64, '-', 'LSTM隐藏层维度')
statetemplate.add_attr('num_layers', 'parameters', 2, '-', 'LSTM层数')
statetemplate.add_attr('dropout', 'parameters', 0.2, '-', 'Dropout比率')
statetemplate.add_attr('learning_rate', 'parameters', 0.001, '-', '训练学习率')
statetemplate.add_attr('num_epochs', 'parameters', 100, '-', '训练轮数')
statetemplate.add_attr('force_retrain', 'parameters', False, '-', '是否强制重新训练')
statetemplate.add_attr('device', 'parameters', 'cpu', '-', '计算设备')  # ← 添加这一行

# ========== 模型路径（支持自动生成） ==========
statetemplate.add_attr('model_dir', 'parameters', './models', '-', '模型保存目录')
statetemplate.add_attr('model_file', 'parameters', '', '-', '模型文件路径（可自动生成）')

# ========== 训练数据路径 ==========
statetemplate.add_attr('training_data_path', 'parameters', None, '-', '训练数据路径')
statetemplate.add_attr('training_target_vars', 'parameters', [], '-', '训练目标变量')

# ========== 神经网络组件 ==========
statetemplate.add_attr('lstm', 'states', None, '-', 'nn.LSTM 实例')
statetemplate.add_attr('fc1', 'states', None, '-', 'nn.Linear 实例')
statetemplate.add_attr('fc2', 'states', None, '-', 'nn.Linear 实例')
statetemplate.add_attr('relu', 'states', None, '-', 'nn.ReLU 实例')
statetemplate.add_attr('drop', 'states', None, '-', 'nn.Dropout 实例')

# ========== 内部状态 ==========
statetemplate.add_attr('buffer', 'states', [], '-', '滑动窗口缓冲区')
statetemplate.add_attr('input_vars', 'states', [], '-', '输入变量名列表')
statetemplate.add_attr('output_vars', 'states', [], '-', '输出变量名列表')
statetemplate.add_attr('input_dim', 'states', 0, '-', 'LSTM输入维度')
statetemplate.add_attr('output_dim', 'states', 0, '-', 'LSTM输出维度')
statetemplate.add_attr('is_trained', 'states', False, '-', '是否已完成训练')
statetemplate.add_attr('training_stats', 'states', {}, '-', '训练统计信息')


# ==================== 辅助函数 ====================

def _build_model_structure(self):
    """创建模型结构"""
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
    """加载训练数据"""
    if self.training_data_path is None:
        return None, None
    
    import pandas as pd
    data = pd.read_csv(self.training_data_path)

    if len(data) == 0:
        print(f"流域 {self.wfdid}: 无训练数据")
        return None, None
    
    target_vars = self.training_target_vars if self.training_target_vars else self.output_vars
    
    # 填充缺失值
    data = data.fillna(0)
    
    features, targets = [], []
    for i in range(len(data) - self.seq_length):
        seq_features = []
        for j in range(self.seq_length):
            step_features = [data.iloc[i+j][var] for var in self.input_vars]
            seq_features.append(step_features)
        features.append(seq_features)
        
        step_targets = [data.iloc[i+self.seq_length][var] for var in target_vars]
        targets.append(step_targets)
    
    print(f"流域 {self.wfdid}: 生成 {len(features)} 个训练样本")
    return (torch.tensor(features, dtype=torch.float32), 
            torch.tensor(targets, dtype=torch.float32))

def _train_model(self, features, targets):
    """训练模型"""
    print(f"流域 {self.wfdid}: 开始训练...")
    
    # 按时间顺序划分训练集和验证集 (80/20)
    n_samples = len(features)
    n_train = int(n_samples * 0.8)
    
    if n_train < 1 or (n_samples - n_train) < 1:
        print(f"流域 {self.wfdid}: 样本数不足，无法划分训练/验证集")
        n_train = n_samples
    
    # 按时间顺序划分，不随机
    train_features, train_targets = features[:n_train], targets[:n_train]
    val_features, val_targets = features[n_train:], targets[n_train:]
    
    train_dataset = torch.utils.data.TensorDataset(train_features, train_targets)
    val_dataset = torch.utils.data.TensorDataset(val_features, val_targets)
    
    train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=min(32, n_train), shuffle=True)
    val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=min(32, n_samples - n_train), shuffle=False)
    
    all_params = (list(self.lstm.parameters()) +
                  list(self.fc1.parameters()) +
                  list(self.fc2.parameters()))
    optimizer = torch.optim.Adam(all_params, lr=self.learning_rate)
    criterion = torch.nn.MSELoss()
    
    train_losses = []
    val_losses = []
    best_val_loss = float('inf')
    best_epoch = 0
    best_state = None
    
    print(f"训练样本: {n_train}, 验证样本: {n_samples - n_train}")
    
    for epoch in range(self.num_epochs):
        self.lstm.train()
        self.fc1.train()
        self.fc2.train()
        
        train_loss = 0.0
        for batch_features, batch_targets in train_loader:
            batch_features, batch_targets = batch_features.to(self.device), batch_targets.to(self.device)
            
            lstm_out, _ = self.lstm(batch_features)
            predictions = self.fc2(self.drop(self.relu(self.fc1(lstm_out[:, -1, :]))))
            loss = criterion(predictions, batch_targets)
            
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            train_loss += loss.item()
        
        avg_train_loss = train_loss / len(train_loader)
        train_losses.append(avg_train_loss)
        
        self.lstm.eval()
        self.fc1.eval()
        self.fc2.eval()
        
        val_loss = 0.0
        all_val_predictions = []
        all_val_targets = []
        
        with torch.no_grad():
            for batch_features, batch_targets in val_loader:
                batch_features, batch_targets = batch_features.to(self.device), batch_targets.to(self.device)
                
                lstm_out, _ = self.lstm(batch_features)
                predictions = self.fc2(self.drop(self.relu(self.fc1(lstm_out[:, -1, :]))))
                loss = criterion(predictions, batch_targets)
                val_loss += loss.item()
                
                all_val_predictions.append(predictions.cpu())
                all_val_targets.append(batch_targets.cpu())
        
        avg_val_loss = val_loss / len(val_loader) if len(val_loader) > 0 else float('inf')
        val_losses.append(avg_val_loss)
        
        if avg_val_loss < best_val_loss:
            best_val_loss = avg_val_loss
            best_epoch = epoch + 1
            best_state = {
                'lstm': {k: v.clone() for k, v in self.lstm.state_dict().items()},
                'fc1': {k: v.clone() for k, v in self.fc1.state_dict().items()},
                'fc2': {k: v.clone() for k, v in self.fc2.state_dict().items()},
            }
        
        if (epoch + 1) % 10 == 0:
            print(f"Epoch [{epoch+1}/{self.num_epochs}] - Train Loss: {avg_train_loss:.6f}, Val Loss: {avg_val_loss:.6f}")
    
    # 恢复最佳模型
    self.lstm.load_state_dict(best_state['lstm'])
    self.fc1.load_state_dict(best_state['fc1'])
    self.fc2.load_state_dict(best_state['fc2'])
    
    # 用最佳模型对整个数据集做预测
    self.lstm.eval()
    self.fc1.eval()
    self.fc2.eval()
    
    all_predictions = []
    all_targets = []
    with torch.no_grad():
        for i in range(0, n_samples, 32):
            batch_f = features[i:i+32].to(self.device)
            batch_t = targets[i:i+32].to(self.device)
            lstm_out, _ = self.lstm(batch_f)
            pred = self.fc2(self.drop(self.relu(self.fc1(lstm_out[:, -1, :]))))
            all_predictions.append(pred.cpu())
            all_targets.append(batch_t.cpu())
    
    all_predictions = torch.cat(all_predictions, dim=0)
    all_targets = torch.cat(all_targets, dim=0)
    
    # 计算验证集指标（只用验证部分）
    val_predictions = all_predictions[n_train:]
    val_targets = all_targets[n_train:]
    
    val_rmse = torch.sqrt(torch.mean((val_predictions - val_targets) ** 2)).item()
    val_mae = torch.mean(torch.abs(val_predictions - val_targets)).item()
    numerator = torch.sum((val_targets - val_predictions) ** 2)
    denominator = torch.sum((val_targets - torch.mean(val_targets)) ** 2)
    val_nse = (1 - numerator / denominator).item() if denominator > 0 else float('-inf')
    
    per_var_metrics = {}
    for i, var_name in enumerate(self.output_vars):
        pred_i = val_predictions[:, i]
        target_i = val_targets[:, i]
        
        rmse_i = torch.sqrt(torch.mean((pred_i - target_i) ** 2)).item()
        mae_i = torch.mean(torch.abs(pred_i - target_i)).item()
        num_i = torch.sum((target_i - pred_i) ** 2)
        den_i = torch.sum((target_i - torch.mean(target_i)) ** 2)
        nse_i = (1 - num_i / den_i).item() if den_i > 0 else float('-inf')
        
        per_var_metrics[var_name] = {
            'rmse': rmse_i, 'mae': mae_i, 'nse': nse_i,
            'obs_mean': torch.mean(target_i).item(), 'obs_std': torch.std(target_i).item(),
            'pred_mean': torch.mean(pred_i).item(), 'pred_std': torch.std(pred_i).item(),
        }
    
    self.is_trained = True
    self.training_stats = {
        'final_train_loss': avg_train_loss,
        'final_val_loss': avg_val_loss,
        'best_val_loss': best_val_loss,
        'best_epoch': best_epoch,
        'val_rmse': val_rmse, 'val_mae': val_mae, 'val_nse': val_nse,
        'per_var_metrics': per_var_metrics,
        'train_losses': train_losses, 'val_losses': val_losses,
        'num_train': n_train, 'num_val': n_samples - n_train,
        'all_predictions': all_predictions.numpy(),
        'all_targets': all_targets.numpy(),
    }
    
    return self.training_stats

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
    ax.set_ylabel('MSE Loss')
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
    plot_path = os.path.join(self.model_dir, f"training_curves_{self._name}.png")
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    print(f"训练曲线已保存: {plot_path}")
    plt.close()
    
# def _train_model(self, features, targets):
#     """训练模型"""
#     print(f"流域 {self.wfdid}: 开始训练...")
    
#     # 划分训练集和验证集 (80/20)
#     n_samples = len(features)
#     n_train = int(n_samples * 0.8)
    
#     if n_train < 1 or (n_samples - n_train) < 1:
#         print(f"流域 {self.wfdid}: 样本数不足，无法划分训练/验证集")
#         n_train = n_samples
    
#     # 随机打乱
#     indices = torch.randperm(n_samples)
#     train_indices = indices[:n_train]
#     val_indices = indices[n_train:]
    
#     train_features, train_targets = features[train_indices], targets[train_indices]
#     val_features, val_targets = features[val_indices], targets[val_indices]
    
#     train_dataset = torch.utils.data.TensorDataset(train_features, train_targets)
#     val_dataset = torch.utils.data.TensorDataset(val_features, val_targets)
    
#     train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=min(32, n_train), shuffle=True)
#     val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=min(32, n_samples - n_train), shuffle=False)
    
#     all_params = (list(self.lstm.parameters()) +
#                   list(self.fc1.parameters()) +
#                   list(self.fc2.parameters()))
#     optimizer = torch.optim.Adam(all_params, lr=self.learning_rate)
#     criterion = torch.nn.MSELoss()
    
#     # 记录训练过程
#     train_losses = []
#     val_losses = []
#     best_val_loss = float('inf')
#     best_epoch = 0
    
#     print(f"训练样本: {n_train}, 验证样本: {n_samples - n_train}")
    
#     for epoch in range(self.num_epochs):
#         # 训练
#         self.lstm.train()
#         self.fc1.train()
#         self.fc2.train()
        
#         train_loss = 0.0
#         for batch_features, batch_targets in train_loader:
#             batch_features, batch_targets = batch_features.to(self.device), batch_targets.to(self.device)
            
#             lstm_out, _ = self.lstm(batch_features)
#             predictions = self.fc2(self.drop(self.relu(self.fc1(lstm_out[:, -1, :]))))
#             loss = criterion(predictions, batch_targets)
            
#             optimizer.zero_grad()
#             loss.backward()
#             optimizer.step()
#             train_loss += loss.item()
        
#         avg_train_loss = train_loss / len(train_loader)
#         train_losses.append(avg_train_loss)
        
#         # 验证
#         self.lstm.eval()
#         self.fc1.eval()
#         self.fc2.eval()
        
#         val_loss = 0.0
#         all_val_predictions = []
#         all_val_targets = []
        
#         with torch.no_grad():
#             for batch_features, batch_targets in val_loader:
#                 batch_features, batch_targets = batch_features.to(self.device), batch_targets.to(self.device)
                
#                 lstm_out, _ = self.lstm(batch_features)
#                 predictions = self.fc2(self.drop(self.relu(self.fc1(lstm_out[:, -1, :]))))
#                 loss = criterion(predictions, batch_targets)
#                 val_loss += loss.item()
                
#                 all_val_predictions.append(predictions.cpu())
#                 all_val_targets.append(batch_targets.cpu())
        
#         avg_val_loss = val_loss / len(val_loader) if len(val_loader) > 0 else float('inf')
#         val_losses.append(avg_val_loss)
        
#         # 保存最佳模型
#         if avg_val_loss < best_val_loss:
#             best_val_loss = avg_val_loss
#             best_epoch = epoch + 1
        
#         if (epoch + 1) % 10 == 0:
#             print(f"Epoch [{epoch+1}/{self.num_epochs}] - Train Loss: {avg_train_loss:.6f}, Val Loss: {avg_val_loss:.6f}")
    
#     # 计算验证集上的详细指标
#     all_val_predictions = torch.cat(all_val_predictions, dim=0)
#     all_val_targets = torch.cat(all_val_targets, dim=0)
    
#     # RMSE, MAE, NSE
#     val_rmse = torch.sqrt(torch.mean((all_val_predictions - all_val_targets) ** 2)).item()
#     val_mae = torch.mean(torch.abs(all_val_predictions - all_val_targets)).item()
    
#     # NSE (Nash-Sutcliffe Efficiency)
#     numerator = torch.sum((all_val_targets - all_val_predictions) ** 2)
#     denominator = torch.sum((all_val_targets - torch.mean(all_val_targets)) ** 2)
#     val_nse = (1 - numerator / denominator).item() if denominator > 0 else float('-inf')
    
#     # 每个输出变量的指标
#     per_var_metrics = {}
#     for i, var_name in enumerate(self.output_vars):
#         pred_i = all_val_predictions[:, i]
#         target_i = all_val_targets[:, i]
        
#         rmse_i = torch.sqrt(torch.mean((pred_i - target_i) ** 2)).item()
#         mae_i = torch.mean(torch.abs(pred_i - target_i)).item()
        
#         num_i = torch.sum((target_i - pred_i) ** 2)
#         den_i = torch.sum((target_i - torch.mean(target_i)) ** 2)
#         nse_i = (1 - num_i / den_i).item() if den_i > 0 else float('-inf')
        
#         per_var_metrics[var_name] = {
#             'rmse': rmse_i,
#             'mae': mae_i,
#             'nse': nse_i,
#             'obs_mean': torch.mean(target_i).item(),
#             'obs_std': torch.std(target_i).item(),
#             'pred_mean': torch.mean(pred_i).item(),
#             'pred_std': torch.std(pred_i).item(),
#         }
    
#     self.is_trained = True
#     self.training_stats = {
#         'final_train_loss': avg_train_loss,
#         'final_val_loss': avg_val_loss,
#         'best_val_loss': best_val_loss,
#         'best_epoch': best_epoch,
#         'val_rmse': val_rmse,
#         'val_mae': val_mae,
#         'val_nse': val_nse,
#         'per_var_metrics': per_var_metrics,
#         'train_losses': train_losses,
#         'val_losses': val_losses,
#         'num_train': n_train,
#         'num_val': n_samples - n_train,
#     }
    
#     return self.training_stats

# def _plot_training_curves(self):
#     """绘制训练曲线"""
#     import matplotlib.pyplot as plt
    
#     fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
#     # 损失曲线
#     ax = axes[0]
#     ax.plot(self.training_stats['train_losses'], label='Train Loss', linewidth=1.5)
#     ax.plot(self.training_stats['val_losses'], label='Validation Loss', linewidth=1.5)
#     best_epoch = self.training_stats.get('best_epoch', 0)
#     if best_epoch > 0:
#         ax.axvline(x=best_epoch - 1, color='r', linestyle='--', alpha=0.5, 
#                    label=f'Best (Epoch {best_epoch})')
#     ax.set_xlabel('Epoch')
#     ax.set_ylabel('MSE Loss')
#     ax.set_title(f'Training Curves - Watershed {self.wfdid}')
#     ax.legend()
#     ax.grid(True, alpha=0.3)
    
#     # 各变量NSE和RMSE
#     ax = axes[1]
#     per_var = self.training_stats.get('per_var_metrics', {})
#     var_names = list(per_var.keys())
    
#     if var_names:
#         nse_values = [per_var[v]['nse'] for v in var_names]
#         rmse_values = [per_var[v]['rmse'] for v in var_names]
        
#         x = range(len(var_names))
#         width = 0.35
        
#         bars1 = ax.bar([i - width/2 for i in x], nse_values, width, label='NSE', color='steelblue')
#         ax.set_ylabel('NSE', color='steelblue')
#         ax.set_ylim(min(0, min(nse_values) * 1.2), max(1, max(nse_values) * 1.2))
        
#         ax2 = ax.twinx()
#         bars2 = ax2.bar([i + width/2 for i in x], rmse_values, width, label='RMSE', color='coral')
#         ax2.set_ylabel('RMSE', color='coral')
        
#         ax.set_xticks(x)
#         ax.set_xticklabels(var_names)
#         ax.set_title(f'Per-Variable Performance - Watershed {self.wfdid}')
        
#         # 合并图例
#         lines1, labels1 = ax.get_legend_handles_labels()
#         lines2, labels2 = ax2.get_legend_handles_labels()
#         ax.legend(lines1 + lines2, labels1 + labels2, loc='upper right')
#         ax.grid(True, alpha=0.3, axis='y')
    
#     plt.tight_layout()
    
#     # 保存图片
#     os.makedirs(self.model_dir, exist_ok=True)
#     plot_path = os.path.join(self.model_dir, f"training_curves_{self._name}.png")
#     plt.savefig(plot_path, dpi=150, bbox_inches='tight')
#     print(f"训练曲线已保存: {plot_path}")
#     plt.close()

def _print_training_summary(self):
    """打印并保存训练结果摘要"""
    stats = self.training_stats
    if not stats:
        return
    
    # 生成输出变量字符串
    output_str = '_'.join(self.output_vars)  # ← 添加这一行
    
    # ==================== 控制台打印 ====================
    print(f"\n{'='*60}")
    print(f"流域 {self.wfdid} 训练摘要")
    print(f"{'='*60}")
    print(f"训练样本: {stats.get('num_train', 'N/A')}, 验证样本: {stats.get('num_val', 'N/A')}")
    print(f"最佳验证损失: {stats.get('best_val_loss', 0):.6f} (Epoch {stats.get('best_epoch', 'N/A')})")
    print(f"\n整体指标:")
    print(f"  RMSE: {stats.get('val_rmse', 0):.4f}")
    print(f"  MAE: {stats.get('val_mae', 0):.4f}")
    print(f"  NSE: {stats.get('val_nse', 0):.4f}")
    
    per_var = stats.get('per_var_metrics', {})
    if per_var:
        print(f"\n各变量指标:")
        for var_name, metrics in per_var.items():
            print(f"  {var_name}:")
            print(f"    RMSE: {metrics['rmse']:.4f}, MAE: {metrics['mae']:.4f}, NSE: {metrics['nse']:.4f}")
            print(f"    观测均值: {metrics['obs_mean']:.4f}, 预测均值: {metrics['pred_mean']:.4f}")
    print(f"{'='*60}\n")
    
    # ==================== 保存为TXT日志 ====================
    os.makedirs(self.model_dir, exist_ok=True)
    txt_path = os.path.join(self.model_dir, f"training_summary_{self.wfdid}_{output_str}.txt")
    
    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(f"流域 {self.wfdid} 训练摘要\n")
        f.write(f"{'='*60}\n")
        f.write(f"训练样本: {stats.get('num_train', 'N/A')}, 验证样本: {stats.get('num_val', 'N/A')}\n")
        f.write(f"最佳验证损失: {stats.get('best_val_loss', 0):.6f} (Epoch {stats.get('best_epoch', 'N/A')})\n")
        f.write(f"\n整体指标:\n")
        f.write(f"  RMSE: {stats.get('val_rmse', 0):.4f}\n")
        f.write(f"  MAE: {stats.get('val_mae', 0):.4f}\n")
        f.write(f"  NSE: {stats.get('val_nse', 0):.4f}\n")
        
        if per_var:
            f.write(f"\n各变量指标:\n")
            for var_name, metrics in per_var.items():
                f.write(f"  {var_name}:\n")
                f.write(f"    RMSE: {metrics['rmse']:.4f}, MAE: {metrics['mae']:.4f}, NSE: {metrics['nse']:.4f}\n")
                f.write(f"    观测均值: {metrics['obs_mean']:.4f}, 预测均值: {metrics['pred_mean']:.4f}\n")
    
    print(f"训练摘要已保存: {txt_path}")
    
    # ==================== 保存为CSV表格 ====================
    csv_path = os.path.join(self.model_dir, f"training_summary_{self.wfdid}_{output_str}.csv")
    
    rows = []
    # 整体指标
    rows.append({
        'variable': 'overall',
        'rmse': stats.get('val_rmse', 0),
        'mae': stats.get('val_mae', 0),
        'nse': stats.get('val_nse', 0),
        'obs_mean': '',
        'pred_mean': '',
        'train_samples': stats.get('num_train', 0),
        'val_samples': stats.get('num_val', 0),
        'best_epoch': stats.get('best_epoch', 0),
        'best_val_loss': stats.get('best_val_loss', 0),
    })
    
    # 各变量指标
    for var_name, metrics in per_var.items():
        rows.append({
            'variable': var_name,
            'rmse': metrics['rmse'],
            'mae': metrics['mae'],
            'nse': metrics['nse'],
            'obs_mean': metrics['obs_mean'],
            'pred_mean': metrics['pred_mean'],
            'train_samples': '',
            'val_samples': '',
            'best_epoch': '',
            'best_val_loss': '',
        })
    
    df = pd.DataFrame(rows)
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"训练摘要已保存: {csv_path}")

def _save_model(self):
    """保存模型"""
    torch.save({
        'lstm': self.lstm.state_dict(),
        'fc1': self.fc1.state_dict(),
        'fc2': self.fc2.state_dict(),
        'input_vars': self.input_vars,
        'output_vars': self.output_vars,
        'wfdid': self.wfdid,
        'training_stats': self.training_stats,
        'config': {
            'seq_length': self.seq_length,
            'hidden_size': self.hidden_size,
            'num_layers': self.num_layers,
            'dropout': self.dropout,
        }
    }, self.model_file)
    print(f"流域 {self.wfdid}: 模型已保存到 {self.model_file}")


def _load_pretrained_model(self):
    """加载预训练模型"""
    checkpoint = torch.load(self.model_file, map_location=self.device)
    
    saved_wfdid = checkpoint.get('wfdid', '')
    if saved_wfdid != self.wfdid:
        print(f"警告：模型训练的流域 ({saved_wfdid}) 与当前流域 ({self.wfdid}) 不匹配")
    
    self.lstm.load_state_dict(checkpoint['lstm'])
    self.fc1.load_state_dict(checkpoint['fc1'])
    self.fc2.load_state_dict(checkpoint['fc2'])
    self.training_stats = checkpoint.get('training_stats', {})
    self.is_trained = True
    
    print(f"流域 {self.wfdid}: 已加载预训练模型 (训练损失: {self.training_stats.get('best_loss', 'N/A')})")


def _build_current_features(self):
    """从当前变量值构建特征向量"""
    features = []
    for var in self.input_vars:
        features.append(float(getattr(self, var, 0.0)))
    return features


def _push_buffer(self):
    """将当前特征推入缓冲区"""
    features = self._build_current_features()
    self.buffer.append(features)
    if len(self.buffer) > self.seq_length * 3:
        self.buffer = self.buffer[-self.seq_length * 3:]


def _make_input_tensor(self):
    """从缓冲区构建LSTM输入张量"""
    if len(self.buffer) < self.seq_length:
        return None
    window = self.buffer[-self.seq_length:]
    return torch.tensor([window], dtype=torch.float32, device=self.device)

def _auto_generate_model_path(self):
    if self.model_file:
        return
    
    os.makedirs(self.model_dir, exist_ok=True)
    
    # 把输出变量名加入文件名
    output_str = '_'.join(self.output_vars)
    model_name = f"wq_lstm_{self.wfdid}_{output_str}_h{self.hidden_size}_l{self.num_layers}_s{self.seq_length}.pt"
    
    self.model_file = os.path.join(self.model_dir, model_name)

def forward_pass(self, x):
    """前向传播"""
    lstm_out, _ = self.lstm(x)
    last_step = lstm_out[:, -1, :]
    out = self.fc1(last_step)
    out = self.relu(out)
    out = self.drop(out)
    out = self.fc2(out)
    return out


# ==================== 主行为 ====================
def initialize(self):
    """初始化：自动判断训练或加载"""
    
    self._parse_var_config()          # 1. 先解析变量配置
    self._auto_generate_model_path()  # 2. 再生成模型路径（用到 output_vars）
    self._build_model_structure()     # 3. 构建模型
    
    if os.path.exists(self.model_file) and not self.force_retrain:
        print(f"流域 {self.wfdid}: 发现预训练模型，直接加载")
        self._load_pretrained_model()
        self._print_training_summary()
        
    elif self.training_data_path is not None:
        print(f"流域 {self.wfdid}: 未找到模型，开始训练...")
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
        self.lstm.eval()
        self.fc1.eval()
        self.fc2.eval()
        print(f"流域 {self.wfdid}: 模型已准备好进行预测")

def step(self):
    """推理步骤"""
    self._push_buffer()
    x = self._make_input_tensor()
    
    if x is None:
        for var in self.output_vars:
            setattr(self, var, 0.0)
        return
    
    with torch.no_grad():
        predictions = self.forward_pass(x).cpu().numpy().flatten()
    
    for i, var in enumerate(self.output_vars):
        setattr(self, var, max(0.0, predictions[i]))


# ==================== 注册行为 ====================
statetemplate.add_behaviours('initialise_behaviours', [initialize])
statetemplate.add_behaviours('run_behaviours', [step])
statetemplate.add_behaviours('auxiliary_behaviours', [
    _parse_var_config,
    _load_training_data,
    _train_model,
    _save_model,
    _load_pretrained_model,
    _auto_generate_model_path,
    _build_model_structure,
    _build_current_features,
    _push_buffer,
    _make_input_tensor,
    forward_pass,
    _plot_training_curves,
    _print_training_summary
])

statetemplate.dep_manager.register('torch', 'torch')
statetemplate.dep_manager.register('os', 'os')
statetemplate.dep_manager.register('np', 'numpy')
statetemplate.dep_manager.register('plt', 'matplotlib.pyplot')
statetemplate.dep_manager.register('pd', 'pandas')

WaterQualityLSTM = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(WaterQualityLSTM)