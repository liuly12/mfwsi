# -*- coding: utf-8 -*-
"""
Created on Mon Feb  2 19:08:47 2026

@author: leyan
"""

# %%
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate
# %%
####################################
# Node
####################################
from core.factory import NodeBuilder
nodebuilder = NodeBuilder()
## ruralhydro node 
# state config
import yaml
with open(r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\middlefidelity\upper_lea_config.yaml', 'r', encoding='utf-8') as f:
    config = yaml.full_load(f)
# from lib.nodes.ruralhydro.ruralhydro import RuralHydro
# ruralhydro = RuralHydro(**config)
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
requests.append(RequestTemplate(
                request_name = 'enquire_rainfall',
                request_type = 'input_enquire',
                self_attr = 'rainfall',
                to_node_type = 'DataStorage',
                to_node_spec = ('rainfall',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = []
                ))
requests.append(RequestTemplate(
                request_name = 'enquire_reference_et',
                request_type = 'input_enquire',
                self_attr = 'reference_et',
                to_node_type = 'DataStorage',
                to_node_spec = ('reference_et',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = []
                ))
requests.append(RequestTemplate(
                request_name = 'send_surface_runoffs',
                request_type = 'output_order',
                self_attr = 'surface_runoff',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_subsurface_runoffs',
                request_type = 'output_order',
                self_attr = 'subsurface_runoff',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# build node
RuralHydroNode = nodebuilder.build_class_from_folder('lib/nodes/ruralhydro')
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config['states']['1818-ruralhydro'],
               'save_config':{'surface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'subsurface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'percolation.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
ruralhydro = RuralHydroNode(init_config)

## datastorage node 
# read input data
import pandas as pd
df = pd.read_csv('1822-land-inputs.csv.gz')
df.value = df.value * 1e3
df.time = pd.to_datetime(df.time)
rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
temperature = df.groupby('variable').get_group('temperature').set_index('time')['value'] / 1e3
temperature = temperature.to_dict()
reference_et = df.groupby('variable').get_group('et0').set_index('time')['value']
reference_et *= 0.8
reference_et = reference_et.to_dict()

config = {'name': 'datastorage',
          't': 0,
          'delta_t' : 86400,
          'timeseries_data': {'rainfall': rainfall,
                              'reference_et': reference_et,
                              'temperature': temperature
                              },
          }
# iomanager
iotemplate = IOTemplate()
iotemplate.save_to_yaml('lib/nodes/datastorage/iomanager_template.yaml')
# build node
DataStorageNode = nodebuilder.build_class_from_folder('lib/nodes/datastorage')
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{}}
datastorage = DataStorageNode(init_config)

## river node
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'send_flow_to_lstm',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'WaterQualityLSTM',
                to_node_spec = ('flow', 'handle_waterparcel'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_flow_to_river',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def general_handler(input_attr, request, auxiliary_attrs):
    receive_volume_capacity = max(0, auxiliary_attrs['capacity'] - auxiliary_attrs['storage'].volume - input_attr.volume)
    to_be_received = min(request.info.volume, receive_volume_capacity)
    to_be_received = request.info.remove_proportion(to_be_received)
    input_attr.mix(to_be_received)
    request.feedback = request.info
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'general_handler',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = general_handler,
                                    auxiliary_attrs = ['storage', 'capacity'],
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/routingtank/iomanager_template.yaml')
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/routingtank')
config = {'name': 'river1',
          't': 0,
          'delta_t' : 86400,
          }
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config,
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river1 = RiverNode(init_config)
config = {'name': 'river2',
          't': 0,
          'delta_t' : 86400,
          }
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river2 = RiverNode(init_config)

## lstm node
# ========== 统一配置（推荐） ==========
config = {
    'name': 'wq_lstm_1818',
    't': 0,
    'delta_t': 86400,
    'wfdid': '1818',
    'device': 'cpu',
    
    # 训练数据路径（第一次设为文件路径，后续可保留或设为None）
    'training_data_path': 'upperlea/lowfidelity_lstm/training_data/watershed_1818_train.csv',
    'training_target_vars': ['po4'],
    'force_retrain': False,  # False=模型存在就加载，True=强制重新训练
    
    # 模型结构参数
    'seq_length': 36,
    'hidden_size': 64,
    'num_layers': 2,
    'dropout': 0.,
    'learning_rate': 0.001,
    'num_epochs': 100,
    
    # 模型保存路径
    'model_dir': 'upperlea/lowfidelity_lstm/models',
    'model_file': '',  # 留空自动生成
    
    # 变量配置
    'var_config': {
        'rainfall': {'type': 'input', 'default': 0.0},
        'temperature': {'type': 'input', 'default': 0.0},
        'flow': {'type': 'input', 'default': 0.0},
        'po4': {'type': 'output', 'default': 0.0},
    }
}
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
requests.append(RequestTemplate(
                request_name = 'enquire_rainfall',
                request_type = 'input_enquire',
                self_attr = 'rainfall',
                to_node_type = 'DataStorage',
                to_node_spec = ('rainfall',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'enquire_temperature',
                request_type = 'input_enquire',
                self_attr = 'temperature',
                to_node_type = 'DataStorage',
                to_node_spec = ('temperature',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def handle_waterparcel(input_attr, request, auxiliary_attrs):
    input_attr = request.info.volume / constants.DAY_TO_SECOND
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_waterparcel',
                                    handler_type = 'input_reception',
                                    self_attr = 'flow',
                                    from_node_type = 'RoutingTank',
                                    accepted_info_type = 'WaterParcel',
                                    handler = handle_waterparcel,
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/waterqualitylstm/iomanager_template.yaml')
# build node
LSTMNode = nodebuilder.build_class_from_folder('lib/nodes/waterqualitylstm')
init_config = {'node_init_config': {'x': 3, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'po4': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),}}
lstm = LSTMNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc = Arc(from_node = ruralhydro, to_node = datastorage)
arc1 = Arc(from_node = ruralhydro, to_node = river1)
arc2 = Arc(from_node = river1, to_node = lstm)
arc3 = Arc(from_node = lstm, to_node = datastorage)
arc4 = Arc(from_node = river1, to_node = river2)
# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([ruralhydro, datastorage, river1, lstm, river2])
model.add_arcs([arc, arc1, arc2, arc3, arc4])

model.connect_nodes_arcs()

model.set_running_time_range('2016-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['datastorage', '1818-ruralhydro', 'river1', 'wq_lstm_1818', 'river2'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
fig, ax = plt.subplots()
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

# result = results.groupby('node').get_group('river2')['value'] / 86400
# result.plot(ax = ax, c = 'r')
# result = results.groupby('node').get_group('wq_lstm_1818')['value']
# result.plot(ax = ax, c = 'green')

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

# ==================== 读取模拟结果 ====================
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

lstm_results = results.groupby('node').get_group('wq_lstm_1818')
lstm_pivot = lstm_results.pivot_table(
    index=lstm_results.index, 
    columns='variable', 
    values='value'
)

# ==================== 读取观测数据 ====================
TRAIN_END_DATE = pd.Timestamp('2017-12-31')

wq_data = pd.read_parquet(r"D:\Huawei\Independent\WatSysInt\5.0\upperlea\lowfidelity_lstm\validation_wq_upper_lea.parquet")
wq_data['sample.sampleDateTime'] = pd.to_datetime(wq_data['sample.sampleDateTime'])

wq_1818 = wq_data[(wq_data['wfdid'] == '1818') & 
                   (wq_data['sample.sampleDateTime'] > TRAIN_END_DATE)].copy()
wq_1818['date'] = pd.to_datetime(wq_1818['sample.sampleDateTime'].dt.date)

wq_daily = wq_1818.groupby(['date', 'determinand.definition'])['result'].mean().reset_index()
wq_daily['date'] = pd.to_datetime(wq_daily['date'])

wq_obs = wq_daily.pivot_table(
    index='date', 
    columns='determinand.definition', 
    values='result'
).reset_index()

# 去掉多级列名
wq_obs.columns.name = None

wq_obs.rename(columns={
    'Nitrogen, Total Oxidised as N': 'no3_obs',
    'Orthophosphate, reactive as P': 'po4_obs',
}, inplace=True)

# ==================== 绘图 ====================
fig, axes = plt.subplots(2, 1, figsize=(15, 10), sharex=True)

for i, var in enumerate(['po4', 'no3', ]):
    ax = axes[i]
    
    # 模拟值
    lstm_predict = lstm_pivot[lstm_pivot.index > TRAIN_END_DATE]
    lstm_predict[var].plot(ax=ax, c='blue', linewidth=1, label=f'LSTM Predicted {var.upper()}')
    
    # 观测值
    obs_col = f'{var}_obs'
    if obs_col in wq_obs.columns:
        valid = wq_obs[['date', obs_col]].dropna()
        ax.scatter(valid['date'].values, valid[obs_col].values, 
                   c='red', s=25, marker='o', alpha=0.7, label=f'Observed {var.upper()}')
    
    ax.set_ylabel(f'{var.upper()} (mg/L)')
    ax.set_title(f'LSTM Prediction vs Observation - {var.upper()} (Watershed 1818)')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)

ax.set_xlabel('Date')
plt.tight_layout()
plt.show()

# ==================== 统计指标 ====================
print("\n" + "="*60)
print("模型性能评估（预测期）")
print("="*60)

for var in ['po4', 'no3', ]:
    obs_col = f'{var}_obs'
    if obs_col not in wq_obs.columns:
        continue
    
    obs_indexed = wq_obs.set_index('date')[obs_col].dropna()
    sim_predict = lstm_pivot[lstm_pivot.index > TRAIN_END_DATE][var]
    
    common = sim_predict.index.intersection(obs_indexed.index)
    sim_valid = sim_predict.loc[common]
    obs_valid = obs_indexed.loc[common]
    
    mask = ~(sim_valid.isna() | obs_valid.isna())
    sim_valid, obs_valid = sim_valid[mask], obs_valid[mask]
    
    if len(sim_valid) > 0:
        rmse = np.sqrt(((sim_valid - obs_valid) ** 2).mean())
        mae = np.abs(sim_valid - obs_valid).mean()
        nse = 1 - ((obs_valid - sim_valid) ** 2).sum() / ((obs_valid - obs_valid.mean()) ** 2).sum()
        
        print(f"\n{var.upper()}:")
        print(f"  数据点数: {len(sim_valid)}")
        print(f"  RMSE: {rmse:.4f}")
        print(f"  MAE: {mae:.4f}")
        print(f"  NSE: {nse:.4f}")