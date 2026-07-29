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
## pyswmm node 
# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def transform_rainfall(attr_records, auxiliary_attrs):
    # 暴雨设计分布
    hours = np.arange(24)
    coeffs = np.exp(-0.5 * ((hours - 4) / 4.0) ** 2)
    # 归一化：总和 = 24，保证日总量守恒
    coeffs = coeffs / coeffs.sum()
    hour = auxiliary_attrs['t'].hour
    coeff = coeffs[hour+2] * 10#coeffs[hour]
    
    rainfall = {}
    gage_ids = auxiliary_attrs['_valid_gage_ids']
    for gage_id in gage_ids:
        rainfall[gage_id] = list(attr_records.values())[-1]['rainfall'] * coeff # [mm/day -> mm/h]
    return rainfall
request_template = RequestTemplate(
                request_name = 'enquire_rainfall',
                request_type = 'input_enquire',
                self_attr = 'rainfall',
                to_node_type = 'DataStorage',
                to_node_spec = ('rainfall',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = transform_rainfall, # records -> IO_attr
                auxiliary_attrs = ['_valid_gage_ids', 't'],
                dependencies = [('np', 'numpy')]
                )
requests.append(request_template)
requests.append(RequestTemplate(
                request_name = 'send_sewage_discharge',
                request_type = 'output_order',
                self_attr = 'total_outflow_volume',
                to_node_type = 'RoutingTank',
                to_node_spec = ('inflow', 'handle_pyswmm_total_outflow_volume'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))

iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/pyswmm_module/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/pyswmm_module/iomanager_template.yaml')
# build node
PySWMMNode = nodebuilder.build_class_from_folder('lib/nodes/pyswmm_module')
# RuralHydroNode = nodebuilder._generate_node_class(ruralhydro, iotemplate)
# state config
region = 'bishops_stortford'
from datetime import datetime
config = {
    'name': 'pyswmm_bishop',
    't': 0,
    'delta_t': 300,
    'inp_file_path': rf'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\{region}\model_1.inp',
    'routing_step': 5,
    '_sim_end_time': datetime(2000, 1, 3, 0, 59, 59),#datetime(2000, 1, 3, 23, 59, 59)
    'rainfall': {'1': 0.6355218161365372 / 2}
}
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'total_outflow_volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
pyswmm_bishop = PySWMMNode(init_config)

region = 'harlow'
config = {
    'name': 'pyswmm_harlow',
    't': 0,
    'delta_t': 300,
    'inp_file_path': rf'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\{region}\model_1.inp',
    'routing_step': 5,
    '_sim_end_time': datetime(2000, 1, 3, 0, 59, 59),#datetime(2000, 1, 3, 23, 59, 59)
    'rainfall': {'1': 0.6355218161365372 / 2}
}
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'total_outflow_volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
pyswmm_harlow = PySWMMNode(init_config)

# %%
## datastorage node 
# read input data
import pandas as pd
df = pd.read_csv('1822-land-inputs.csv.gz')
df.value = df.value * 1e3
df.time = pd.to_datetime(df.time)
rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
reference_et = df.groupby('variable').get_group('et0').set_index('time')['value']
reference_et *= 0.8
reference_et = reference_et.to_dict()

config = {'name': 'datastorage',
          't': 0,
          'delta_t' : 3600,
          'timeseries_data': {'rainfall': rainfall,
                              'reference_et': reference_et
                              },
          }
# iomanager
iotemplate = IOTemplate()
iotemplate.save_to_yaml('lib/nodes/datastorage/iomanager_template.yaml')
# build node
DataStorageNode = nodebuilder.build_class_from_folder('lib/nodes/datastorage')
# DataStorageNode = nodebuilder._generate_node_class(DataStorage, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{}}
datastorage = DataStorageNode(init_config)

## river node
# iomanager
iotemplate = IOTemplate()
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
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')]
                                    )

handlers.append(handler_template)
def handle_pyswmm_total_outflow(input_attr, request, auxiliary_attrs):
    input_attr.volume += request.info / constants.M3_TO_L# [m3] 不考虑capacity
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_pyswmm_total_outflow_volume',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'PySWMM_Module',
                                    accepted_info_type = 'float',
                                    handler = handle_pyswmm_total_outflow,
                                    auxiliary_attrs = [],
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/routingtank/iomanager_template.yaml') #!!! 会直接覆盖掉？？？
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/routingtank')
# RiverNode = nodebuilder._generate_node_class(RoutingTank, iotemplate)
config = {'name': 'river1',
          't': 0,
          'delta_t' : 3600,
          }
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river1 = RiverNode(init_config)

config = {'name': 'river2',
          't': 0,
          'delta_t' : 3600,
          }
init_config = {'node_init_config': {'x': 2, 'y': 2}, 
               'state_init_config': config,
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1)}}
river2 = RiverNode(init_config)
# %%
####################################
# Arc
####################################
from core.arc import Arc
arc0 = Arc(from_node = pyswmm_bishop, to_node = datastorage)
arc1 = Arc(from_node = pyswmm_bishop, to_node = river1)
arc2 = Arc(from_node = pyswmm_harlow, to_node = datastorage)
arc3 = Arc(from_node = pyswmm_harlow, to_node = river2)
arc4 = Arc(from_node = river1, to_node = river2)
# %%
####################################### model
from core.model import Model

# model = Model()
# model.add_nodes([#datastorage, 
#                  pyswmm_bishop, river1, 
#                  # pyswmm_harlow, river2
#                  ])
# model.add_arcs([#arc0, 
#                 arc1, 
#                 # arc2, arc3, arc4
#                 ])

# model.connect_nodes_arcs()

# # model.set_running_time_range('2000-01-03 00:00:00', '2000-01-04 00:00:00')
# model.set_running_time_range('2000-01-03 00:00:00', '2000-01-03 01:00:00')
# # model.set_nodes_running_order(['datastorage'] + ['pyswmm_bishop', 'river1', 'pyswmm_harlow', 'river2'] * 288, draw_gantt_chart=False)
# model.set_nodes_running_order(['pyswmm_bishop'] * 12 + ['river1'], draw_gantt_chart=False)

# model.run()


model = Model()
model.add_nodes([#datastorage, 
                 pyswmm_bishop, river1, 
                 pyswmm_harlow, river2
                 ])
model.add_arcs([#arc0, 
                arc1, 
                # arc2, 
                arc3, 
                # arc4
                ])

model.connect_nodes_arcs()

# model.set_running_time_range('2000-01-03 00:00:00', '2000-01-04 00:00:00')
model.set_running_time_range('2000-01-03 00:00:00', '2000-01-03 01:00:00')
# model.set_nodes_running_order(['datastorage'] + ['pyswmm_bishop', 'river1', 'pyswmm_harlow', 'river2'] * 288, draw_gantt_chart=False)
# model.set_nodes_running_order(['pyswmm_bishop'] * 12 + ['river1'], draw_gantt_chart=False)
# model.set_nodes_running_order(['pyswmm_harlow'] * 12 + ['river2'], draw_gantt_chart=False)
# model.set_nodes_running_order(['pyswmm_bishop', 'pyswmm_harlow'] * 12 + ['river1', 'river2'], draw_gantt_chart=False)
model.set_nodes_running_order(['pyswmm_harlow', 'pyswmm_bishop'] * 12 + ['river1', 'river2'], draw_gantt_chart=False)

if __name__ == '__main__':
    import multiprocessing
    multiprocessing.freeze_support()
    model.run()

# %%
# visualise
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 1)
# 读取结果
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')

# result = results.groupby('node').get_group('river1')['value']
# result.plot(ax = ax, c = 'r')

result = results.groupby('node').get_group('pyswmm_bishop')['value'] / 86400
result.plot(ax = ax, c = 'pink')
result = results.groupby('node').get_group('pyswmm_harlow')['value'] / 86400
result.plot(ax = ax, c = 'pink')

from pyswmm import Output, NodeSeries

def load_outfall_total_flow(out_path, outfall_ids):
    """从 .out 文件读取所有出水口的总流量 (L/s)"""
    with Output(out_path) as out:
        times = out.times
        
        nodes = NodeSeries(out)
        
        total_flows = []
        for nid in out.nodes:
            if nid in outfall_ids:
                flow_values = list(nodes[nid].total_inflow.values())
                if not total_flows:
                    total_flows = flow_values
                else:
                    total_flows = [a + b for a, b in zip(total_flows, flow_values)]
        
        return times, total_flows


# 使用
out_path = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\bishops_stortford\results\20260726_153531\model_1_patched.out'

# 需要传入 outfall_ids
outfall_ids = pyswmm_bishop.state._outfall_ids  # 从 pyswmm_bishop._outfall_ids 获取

times, flows = load_outfall_total_flow(out_path, outfall_ids)

# 计算体积：流量(L/s) × 步长(s) / 1000 = m³
delta_t = 300
volumes_from_out = [f * delta_t / 1000.0 for f in flows]

# 对比
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')
recorded = results.groupby('node').get_group('pyswmm_bishop')['value']

fig, ax = plt.subplots(1, 1)
ax.plot(times, volumes_from_out, 'b-', label='from .out file')
ax.plot(recorded.index, recorded.values, 'r--', label='recorded')
ax.legend()
plt.show()










# from pyswmm import Output, NodeSeries, LinkSeries, SubcatchSeries
# import numpy as np

# def load_results_from_out(out_path):
#     with Output(out_path) as out:
#         times = out.times
#         sim_start = times[0] - (times[1] - times[0])
#         time_stamps = [(t - sim_start).total_seconds() / 3600.0 for t in times]

#         nodes = NodeSeries(out)
#         node_depth_log = {}
#         node_flood_log = {}
#         for nid in out.nodes:
#             node_depth_log[nid] = list(nodes[nid].invert_depth.values())
#             node_flood_log[nid] = list(nodes[nid].flooding_losses.values())

#         links = LinkSeries(out)
#         link_flow_log = {}
#         for lid in out.links:
#             link_flow_log[lid] = list(links[lid].flow_rate.values())

#         subs = SubcatchSeries(out)
#         sc_runoff_log = {}
#         for sid in out.subcatchments:
#             sc_runoff_log[sid] = list(subs[sid].runoff_rate.values())

#     return time_stamps, node_depth_log, node_flood_log, link_flow_log, sc_runoff_log

# # ===== 独立运行 =====
# out1 = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\bishops_stortford\results\standalone2hrs\model_1_patched.out'
# t1, depth1, flood1, flow1, runoff1 = load_results_from_out(out1)

# # ===== 交替运行 =====
# out2 = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\bishops_stortford\results\20260720_084655\model_1_patched.out'
# # out2 = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\harlow\results\20260719_154734\model_1_patched.out'
# t2, depth2, flood2, flow2, runoff2 = load_results_from_out(out2)

# # ===== 对比 =====
# import pandas as pd
# import numpy as np

# print(f"独立运行时间点数量: {len(t1)}")
# print(f"交替运行时间点数量: {len(t2)}")

# # 逐时间点对比
# print("\n===== 时间点对比 =====")
# for i, (a, b) in enumerate(zip(t1, t2)):
#     match = "✅" if a == b else "❌"
#     print(f"  {i:3d}: {a} vs {b} {match}")

# # 逐个管道逐时间点对比流量
# print("\n===== 管道流量逐点对比 =====")
# for lid in flow1:
#     if lid not in flow2:
#         print(f"  管道 {lid}: 交替运行中缺失 ❌")
#         continue
    
#     arr1 = np.array(flow1[lid])
#     arr2 = np.array(flow2[lid])
    
#     if len(arr1) != len(arr2):
#         print(f"  管道 {lid}: 长度不一致 ({len(arr1)} vs {len(arr2)}) ❌")
#         continue
    
#     max_diff = 0.0
#     max_diff_idx = 0
#     all_match = True
#     for i, (v1, v2) in enumerate(zip(arr1, arr2)):
#         diff = abs(v1 - v2)
#         if diff > max_diff:
#             max_diff = diff
#             max_diff_idx = i
#         if diff > 1e-9:
#             all_match = False
#             if i < 5:  # 只打印前5个差异
#                 print(f"  管道 {lid}, 时间点 {i}: {v1:.6f} vs {v2:.6f}, 差异={diff:.6e}")
    
#     if not all_match:
#         print(f"  管道 {lid}: 最大差异={max_diff:.6e} @ 时间点 {max_diff_idx} ❌")

# # %%
# import matplotlib.pyplot as plt
# from pyswmm import Output, NodeSeries
# import numpy as np

# # ===== harlow =====
# harlow_out = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\harlow\results\20260719_154734\model_1_patched.out'

# with Output(harlow_out) as out:
#     times = out.times
#     sim_start = times[0] - (times[1] - times[0])
#     t_h = [(t - sim_start).total_seconds() / 3600.0 for t in times]
    
#     nodes = NodeSeries(out)
#     outfall_flows_h = {}
#     for nid in out.nodes:
#         try:
#             flow = list(nodes[nid].total_inflow.values())
#             if max(flow) > 0.01:
#                 outfall_flows_h[nid] = flow
#         except:
#             pass
    
#     print(f"harlow: {len(outfall_flows_h)} 个有流量的节点, {len(t_h)} 个时间点")

# # ===== bishop =====
# bishop_out = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\harlow\results\standalone2hrs\model_1_patched.out'

# try:
#     with Output(bishop_out) as out:
#         times_b = out.times
#         sim_start_b = times_b[0] - (times_b[1] - times_b[0])
#         t_b = [(t - sim_start_b).total_seconds() / 3600.0 for t in times_b]
#         nodes_b = NodeSeries(out)
#         outfall_flows_b = {}
#         for nid in out.nodes:
#             try:
#                 flow = list(nodes_b[nid].total_inflow.values())
#                 if max(flow) > 0.01:
#                     outfall_flows_b[nid] = flow
#             except:
#                 pass
#         print(f"bishop: {len(outfall_flows_b)} 个有流量的节点, {len(t_b)} 个时间点")
# except:
#     outfall_flows_b = {}
#     t_b = []
#     print("bishop out 文件无法打开")

# # ===== 画图 =====
# fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8))

# for nid, flow in outfall_flows_h.items():
#     ax1.plot(t_h, flow, linewidth=0.5, alpha=0.7)
# ax1.set_title(f'Harlow - {len(outfall_flows_h)} outfalls')
# ax1.set_ylabel('Flow')
# ax1.grid(True, alpha=0.3)

# if outfall_flows_b:
#     for nid, flow in outfall_flows_b.items():
#         ax2.plot(t_b, flow, linewidth=0.5, alpha=0.7)
#     ax2.set_title(f'Bishop - {len(outfall_flows_b)} outfalls')
#     ax2.set_xlabel('Time (h)')
#     ax2.set_ylabel('Flow')
#     ax2.grid(True, alpha=0.3)
# else:
#     ax2.text(0.5, 0.5, 'bishop out 文件无法打开', ha='center', va='center', transform=ax2.transAxes)

# plt.tight_layout()
# plt.show()
# # %%
# import numpy as np
# from pyswmm import Output, NodeSeries, LinkSeries

# def load_all_results(out_path, label):
#     with Output(out_path) as out:
#         times = out.times
#         sim_start = times[0] - (times[1] - times[0])
#         t = [(x - sim_start).total_seconds() / 3600.0 for x in times]
        
#         nodes = NodeSeries(out)
#         links = LinkSeries(out)
        
#         # 收集所有节点流量和管道流量
#         node_data = {}
#         for nid in out.nodes:
#             try:
#                 node_data[nid] = list(nodes[nid].total_inflow.values())
#             except:
#                 pass
        
#         link_data = {}
#         for lid in out.links:
#             try:
#                 link_data[lid] = list(links[lid].flow_rate.values())
#             except:
#                 pass
        
#         print(f"\n{label}: {len(t)} 时间点, {len(node_data)} 节点, {len(link_data)} 管道")
#         print(f"  时间范围: {t[0]:.3f}h - {t[-1]:.3f}h")
        
#     return t, node_data, link_data

# # A: harlow 分批运行
# # harlow_batch = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\bishops_stortford\results\standalone2hrs\model_1_patched.out'
# harlow_batch = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\harlow\results\20260720_084542\model_1_patched.out'
# # B: harlow 独立运行
# # harlow_standalone = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\bishops_stortford\results\20260720_084655\model_1_patched.out'
# harlow_standalone = r'D:\Huawei\Independent\WatSysInt\5.0\upperlea\highfidelity_pyswmm\harlow\results\standalone2hrs\model_1_patched.out'

# tA, nA, lA = load_all_results(harlow_batch, "harlow 分批")
# tB, nB, lB = load_all_results(harlow_standalone, "harlow 独立")

# # ===== 对比 A vs B (harlow 分批 vs harlow 独立) =====
# print("\n===== harlow 分批 vs harlow 独立 =====")
# # 对比时间点
# if tA == tB:
#     print("时间点完全一致 ✅")
# else:
#     print(f"时间点不一致: {len(tA)} vs {len(tB)} ❌")

# # 对比管道流量
# common_links = set(lA.keys()) & set(lB.keys())
# diff_links = []
# for lid in common_links:
#     diff = np.max(np.abs(np.array(lA[lid]) - np.array(lB[lid])))
#     if diff > 1e-6:
#         diff_links.append((lid, diff))

# if diff_links:
#     print(f"管道流量有差异: {len(diff_links)} 条")
#     for lid, diff in diff_links[:5]:
#         print(f"  {lid}: max diff = {diff:.6f}")
# else:
#     print(f"所有 {len(common_links)} 条管道流量完全一致 ✅")

# # 分段对比：0-1h vs 1-2h
# mid = len(tA) // 2
# print(f"\n第一批 (0-1h): 时间点 0-{mid-1}")
# print(f"第二批 (1-2h): 时间点 {mid}-{len(tA)-1}")

# # 对比第二批的流量
# diff_2nd_half = []
# for lid in common_links:
#     a = np.array(lA[lid][mid:])
#     b = np.array(lB[lid][mid:])
#     diff = np.max(np.abs(a - b))
#     if diff > 1e-6:
#         diff_2nd_half.append((lid, diff))

# if diff_2nd_half:
#     print(f"第二批管道流量有差异: {len(diff_2nd_half)} 条")
# else:
#     print(f"第二批所有管道流量完全一致 ✅")