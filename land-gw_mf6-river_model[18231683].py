# -*- coding: utf-8 -*-
"""
Created on Mon Jun 15 15:56:15 2026

@author: leyan
"""
from core.templates import IOTemplate, RequestTemplate, HandlerTemplate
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
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'send_subsurface_runoffs',
                request_type = 'output_order',
                self_attr = 'subsurface_runoff',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
def assign_percolation_with_name(attr_record_value, auxiliary_attrs, arc_ratio = None):
    return {auxiliary_attrs['_name']: attr_record_value}
requests.append(RequestTemplate(
                request_name = 'send_percolation',
                request_type = 'output_order',
                self_attr = 'percolation',
                to_node_type = 'GW_MF6',
                to_node_spec = ('rch_data', 'handle_ruralhydro_percolation'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = assign_percolation_with_name, # IO_attr -> records
                collector = None, # records -> IO_attr
                auxiliary_attrs = ['_name']
                ))
iotemplate.add_request_templates(requests)
iotemplate.save_to_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/ruralhydro/iomanager_template.yaml')
# build node
RuralHydroNode = nodebuilder.build_class_from_folder('lib/nodes/ruralhydro')
# RuralHydroNode = nodebuilder._generate_node_class(ruralhydro, iotemplate)
# config['states']['1823-ruralhydro']['percolation_routing_tank'] = {'residence_time': 0}
init_config = {'node_init_config': {'x': 1, 'y': 2}, 
               'state_init_config': config['states']['1823-ruralhydro'],
               'save_config':{'surface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'subsurface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'percolation.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
ruralhydro1 = RuralHydroNode(init_config)
init_config = {'node_init_config': {'x': 1, 'y': 3}, 
               'state_init_config': config['states']['1683-ruralhydro'],
               'save_config':{'surface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'subsurface_runoff.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'percolation.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
ruralhydro2 = RuralHydroNode(init_config)

## river node
# iomanager
iotemplate = IOTemplate()
requests = []
requests.append(RequestTemplate(
                request_name = 'send_outflow',
                request_type = 'output_order',
                self_attr = 'outflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', '*'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)
handlers = []
def general_handler(input_attr, request, auxiliary_attrs):
    input_attr.mix(request.info) # 暂无capacity设置因为后续可以计算漫滩流量，现在还未启用
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'general_handler',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = '*',
                                    accepted_info_type = 'WaterParcel',
                                    handler = general_handler,
                                    dependencies = [('WaterParcel', 'lib.nodes.waterparcel.waterparcel', 'WaterParcel')]
                                    )

handlers.append(handler_template)
def handle_mf6_baseflow(input_attr, request, auxiliary_attrs):
    baseflow = input_attr.generate_blank_waterparcel()
    baseflow_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if baseflow_volume:
        baseflow.volume = baseflow_volume
    input_attr.mix(baseflow)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_mf6_baseflow',
                                    handler_type = 'input_reception',
                                    self_attr = 'inflow',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_mf6_baseflow,
                                    auxiliary_attrs = ['_name'],
                                    )
handlers.append(handler_template)
def handle_mf6_leakage(input_attr, request, auxiliary_attrs):
    leakage = input_attr.generate_blank_waterparcel()
    leakage_volume = request.info.get(auxiliary_attrs['_name']) # 如果没有对应名称则为None
    if leakage_volume:
        leakage.volume = leakage_volume
    input_attr.mix(leakage)
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_mf6_leakage',
                                    handler_type = 'input_reception',
                                    self_attr = 'attempted_seepage',
                                    from_node_type = 'GW_MF6',
                                    accepted_info_type = 'dict',
                                    handler = handle_mf6_leakage,
                                    auxiliary_attrs = ['_name'],
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/rivermuskingum/iomanager_template.yaml') #!!! 会直接覆盖掉？？？
# build node
RiverNode = nodebuilder.build_class_from_folder('lib/nodes/rivermuskingum')
# RiverNode = nodebuilder._generate_node_class(RoutingTank, iotemplate)
init_config = {'node_init_config': {'x': 2, 'y': 0}, 
               'state_init_config': config['states']['1823-river'],
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'inflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'seepage_loss.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'storage.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
river1 = RiverNode(init_config)
init_config = {'node_init_config': {'x': 2, 'y': 1}, 
               'state_init_config': config['states']['1683-river'],
               'save_config':{'outflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'inflow.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'seepage_loss.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'storage.volume': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
river2 = RiverNode(init_config)

## datastorage node 
# read input data
import pandas as pd
df = pd.read_csv('1822-land-inputs.csv.gz')
df.value = df.value * 1e3
df.time = pd.to_datetime(df.time)
rainfall = df.groupby('variable').get_group('precipitation').set_index('time')['value'].to_dict()
reference_et = df.groupby('variable').get_group('et0').set_index('time')['value']
reference_et = reference_et.to_dict()

config = {'name': 'datastorage',
          't': 0,
          'delta_t' : 86400,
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
init_config = {'node_init_config': {'x': 2, 'y': 3}, 
               'state_init_config': config,
               'save_config':{}}
datastorage = DataStorageNode(init_config)
# %% gw_mf6 flopy 文件准备
import numpy as np
from pathlib import Path
import flopy
from datetime import datetime
# %%

####################################
# Node
####################################
## gw_mf6 node 
# state config
WORKSPACE = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\1823-1683-gw'
config = {'name': 'gw_mf6',
          't': 0,
          'delta_t' : 86400,
          'end_time' : datetime(2020, 12, 31),
          'workspace' : WORKSPACE,
          '_mf6_lib_path' : r"D:\Huawei\Independent\WatSysInt\5.0\lib\nodes\gw_mf6\win64\libmf6.dll",
          }

# iomanager
iotemplate = IOTemplate()
# input requests
requests = []
def update_river_stage(attr_records, auxiliary_attrs):
    depth = list(attr_records.values())[-1]['depth']
    riv_data = auxiliary_attrs['riv_data']  # [(cellid, stage, cond, rbot), ...]

    new_riv_data = []
    for record in riv_data:
        # tuple → list → 修改 → 转回 tuple
        record_list = list(record)
        record_list[1] = record_list[3] + depth   # stage = rbot + depth
        new_riv_data.append(tuple(record_list))

    return new_riv_data
requests.append(RequestTemplate(
                request_name = 'enquire_river_depth',
                request_type = 'input_enquire',
                self_attr = 'riv_data',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('depth',), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = update_river_stage, # records -> IO_attr
                auxiliary_attrs = ['riv_data']
                ))

requests.append(RequestTemplate(
                request_name = 'send_baseflow',
                request_type = 'output_order',
                self_attr = 'baseflow',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('inflow', 'handle_mf6_baseflow'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
requests.append(RequestTemplate(
                request_name = 'acquire_leakage',
                request_type = 'output_order',
                self_attr = 'leakage',
                to_node_type = 'RiverMuskingum',
                to_node_spec = ('attempted_seepage', 'handle_mf6_leakage'), # to_node_attr_name(s)/(to_node_attr_name, handler_name)
                distribute_mode = 'sequential',
                allocator = None, # IO_attr -> records
                collector = None, # records -> IO_attr
                ))
iotemplate.add_request_templates(requests)

handlers = []
def handle_ruralhydro_percolation(input_attr, request, auxiliary_attrs):
    cell_area = auxiliary_attrs['cell_area']
    
    # 创建 land_name -> index 的映射
    land_index = {}
    for i, record in enumerate(input_attr):
        # record[0] = cellid, record[1] = recharge, record[2] = boundname (即 land_name)
        land_name = record[2]
        if land_name not in land_index:
            land_index[land_name] = []
        land_index[land_name].append(i)
    
    # 处理每个土地的产流
    for land_name, percolation in request.info.items():
        volume_m3_d = percolation.volume
        
        if land_name in land_index:
            indices = land_index[land_name]
            n_cells = len(indices)
            
            if n_cells == 0:
                continue
            
            # ✅ 每个网格分配均等的补给率
            recharge_per_cell = volume_m3_d / n_cells
            
            for idx in indices:
                cellid = input_attr[idx][0]
                row, col = cellid[1], cellid[2]
                
                # 体积流量 → 补给率 (m/d)
                recharge_rate = recharge_per_cell / cell_area[row, col]
                
                # 更新 recharge 值
                record = list(input_attr[idx])
                record[1] = recharge_rate
                input_attr[idx] = tuple(record)
    
    return input_attr, request
handler_template = HandlerTemplate(
                                    handler_name = 'handle_ruralhydro_percolation',
                                    handler_type = 'input_reception',
                                    self_attr = 'rch_data',
                                    from_node_type = 'RuralHydro',
                                    accepted_info_type = 'dict',
                                    handler = handle_ruralhydro_percolation,
                                    auxiliary_attrs = ['cell_area']
                                    )
handlers.append(handler_template)
iotemplate.add_handler_templates(handlers)
iotemplate.save_to_yaml('lib/nodes/gw_mf6/iomanager_template.yaml')
# iotemplate1 = IOTemplate()
# iotemplate1.load_from_yaml('lib/nodes/gw_mf6/iomanager_template.yaml')
# build node
GW_MF6Node = nodebuilder.build_class_from_folder('lib/nodes/GW_MF6')
init_config = {'node_init_config': {'x': 1, 'y': 1}, 
               'state_init_config': config,
               'save_config':{'baseflow': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              'leakage': ('2000-01-01 00:00:00', '2020-12-31 00:00:00', 1),
                              }}
gw_mf6 = GW_MF6Node(init_config)

# %%
####################################
# Arc
####################################
from core.arc import Arc
arc0 = Arc(from_node = ruralhydro1, to_node = river1)
arc1 = Arc(from_node = ruralhydro1, to_node = gw_mf6)
arc2 = Arc(from_node = gw_mf6, to_node = river1)
arc3 = Arc(from_node = gw_mf6, to_node = river2)
arc4 = Arc(from_node = river1, to_node = river2)
arc5 = Arc(from_node = ruralhydro1, to_node = datastorage)
arc6 = Arc(from_node = ruralhydro2, to_node = datastorage)
arc7 = Arc(from_node = ruralhydro2, to_node = gw_mf6)
arc8 = Arc(from_node = ruralhydro2, to_node = river2)

# %%
####################################### model
from core.model import Model

model = Model()
model.add_nodes([datastorage, ruralhydro1, ruralhydro2, gw_mf6, river1, river2])
model.add_arcs([arc0, arc1, arc2, arc3, arc4, arc5, arc6, arc7, arc8])

model.connect_nodes_arcs()

model.set_running_time_range('2000-01-01 00:00:00', '2020-12-31 00:00:00')
model.set_nodes_running_order(['datastorage', '1823-ruralhydro', '1683-ruralhydro', 'gw_mf6', '1823-river', '1683-river'])

model.run()

# %%
# visualise
import matplotlib.pyplot as plt
import json
# 绘制gw_mf6情况
fig, ax = plt.subplots(1, 1)

with open(f'simulation_results_{model.name}.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

gw_mf6_leakage = pd.DataFrame(results['gw_mf6']['leakage']).T
gw_mf6_leakage.index = pd.to_datetime(gw_mf6_leakage.index)
gw_mf6_leakage.plot(ax=ax, c='r', label='Leakage')          # ← 加 label

gw_mf6_baseflow = pd.DataFrame(results['gw_mf6']['baseflow']).T
gw_mf6_baseflow.index = pd.to_datetime(gw_mf6_baseflow.index)
gw_mf6_baseflow.plot(ax=ax, c='b', label='Baseflow')          # ← 加 label

ax.legend()                                          # ← 显示图例

# 绘制river情况
results = pd.read_parquet(f"simulation_results_{model.name}.parquet").set_index('time')
river_results = {'1823-river' : {}, '1683-river' : {}}
for river_name in ['1823-river', '1683-river']:
    fig, ax = plt.subplots(1, 1)
    for var in ['inflow.volume', 'seepage_loss.volume', 'outflow.volume']:
        river_results[river_name][var] = results.groupby('node').get_group(river_name).groupby('variable').get_group(var)['value']
        river_results[river_name][var].plot(ax=ax, label=var)
    ax.legend()
    ax.set_title(river_name)

# 检查mass_balance
# for river_name in ['river1', 'river2']:
#     (gw_mf6_baseflow[river_name] - river_results[river_name]['inflow.volume']).plot()
#     (gw_mf6_leakage[river_name] - river_results[river_name]['seepage_loss.volume']).plot()

# %% GW_MF6 结果绘制
import matplotlib.pyplot as plt
import flopy.utils.binaryfile as bf
import numpy as np
import pandas as pd

# ═══ 数据读取 ═══
# 从 gwf 获取网格参数
nrow = gw_mf6.state._flopy_gwf.modelgrid.nrow
ncol = gw_mf6.state._flopy_gwf.modelgrid.ncol
delr_val = float(gw_mf6.state._flopy_gwf.modelgrid.delr[0])
delc_val = float(gw_mf6.state._flopy_gwf.modelgrid.delc[0])

# 读取输出
headobj = bf.HeadFile(WORKSPACE + "\\head.hds")
times = headobj.get_times()
cbb = bf.CellBudgetFile(WORKSPACE + "\\budget.cbc")

# 河流
riv_data = gw_mf6.state.riv_data
riv_rows = [r[0][1] for r in riv_data]
riv_cols = [r[0][2] for r in riv_data]

# ═══ active 边界 ═══
idomain = gw_mf6.state._flopy_gwf.dis.idomain.array[0]
active_edges = []
for r in range(idomain.shape[0]):
    for c in range(idomain.shape[1]):
        if idomain[r, c] == 1:
            neighbors = [(r-1,c), (r+1,c), (r,c-1), (r,c+1)]
            for nr, nc in neighbors:
                if nr < 0 or nr >= idomain.shape[0] or nc < 0 or nc >= idomain.shape[1]:
                    active_edges.append((c, r))
                    break
                if idomain[nr, nc] == 0:
                    active_edges.append((c, r))
                    break
edge_cols, edge_rows = zip(*active_edges) if active_edges else ([], [])

# ═══ 前五抽水井 ═══
head_last = headobj.get_data(totim=times[-1])
head_last_2d = head_last[0] if head_last.ndim == 3 else head_last
head_last_2d[head_last_2d > 1e10] = np.nan

wel_budget = cbb.get_data(text='WEL')
wel_flux_by_cell = {}
for t_step in wel_budget:
    for i in range(len(t_step['node'])):
        node_id = t_step['node'][i]
        key = np.unravel_index(node_id - 1, (nrow, ncol))
        wel_flux_by_cell[key] = wel_flux_by_cell.get(key, 0) + t_step['q'][i]

wel_data_all = gw_mf6.state.wel_data
wel_fluxes = []
for w in wel_data_all:
    wr, wc = w[0][1], w[0][2]
    q = wel_flux_by_cell.get((wr, wc), 0)
    wel_fluxes.append((w, q))
wel_fluxes.sort(key=lambda x: abs(x[1]), reverse=True)
top5_wells = wel_fluxes[:5]
top5_rows = [w[0][1] for w, _ in top5_wells]
top5_cols = [w[0][2] for w, _ in top5_wells]

# ═══ 时间序列平面图 ═══
mytimes = [times[0], times[len(times)//2], times[-1]]
labels = ["Start", "Middle", "End"]

# 用有效值确定 levels
valid_heads = head_last_2d[(head_last_2d < 1e10) & (head_last_2d > -1e10) & (~np.isnan(head_last_2d))]
hmin = np.floor(np.nanmin(valid_heads) / 10) * 10
hmax = np.ceil(np.nanmax(valid_heads) / 10) * 10
levels = np.arange(hmin, hmax + 10, 10)

fig, axes = plt.subplots(1, 3, figsize=(18, 6))

for iplot, (totim, ax) in enumerate(zip(mytimes, axes)):
    head = headobj.get_data(totim=totim)
    head_2d = head[0] if head.ndim == 3 else head
    head_2d[(head_2d > 1e10) | (head_2d < -1e10)] = np.nan
    
    ax.scatter(edge_cols, edge_rows, s=0.5, c='grey', alpha=0.5, marker='s')
    cs = ax.contour(head_2d, levels=levels, colors='black', linewidths=0.8, origin='lower')
    ax.clabel(cs, inline=1, fontsize=7, fmt='%.0f')
    ax.scatter(riv_cols, riv_rows, s=2, c='deepskyblue', alpha=0.6, label='River')
    
    ax.scatter(top5_cols, top5_rows, s=30, c='red', marker='o', zorder=10,
               edgecolors='black', linewidth=0.5, label='Top 5 Wells')
    for wr, wc, q in zip(top5_rows, top5_cols, [wq[1] for wq in top5_wells]):
        ax.annotate(f'{q:.0f}', (wc, wr), xytext=(5, 5), textcoords='offset points',
                    fontsize=6, color='darkred')
    
    ax.set_xlabel('Column')
    ax.set_ylabel('Row')
    ax.set_title(labels[iplot], fontweight='bold')
    ax.set_aspect('equal')
    if iplot == 0:
        ax.legend(fontsize=7, loc='upper right')

plt.tight_layout()
plt.show()

# ── 所有河流剖面拼成一张图（含地下水水头）──
river_profile = [408, 409, 410, 411, 412, 395, 396, 397, 398, 399, 413, 414, 415, 416, 417, 418, 401, 402, 403, 404, 405, 420, 421,
                 422, 406, 407, 391, 392, 393, 394, 387, 388, 389, 386, 384, 385, 383, 382, 381, 379, 376, 374, 373, 372, 370, 371,
                 368, 369, 366, 362, 363, 364, 365, 360, 361, 359, 358, 355, 356, 357, 353, 354, 352, 349, 350, 351, 347, 346, 344,
                 345, 342, 343, 340, 341, 338, 339, 336, 337, 335, 333, 334, 331, 332, 329, 330, 327, 328, 325, 326, 322, 323, 321,
                 318, 319, 317, 315, 316, 313, 314, 311, 312, 310, 308, 309, 306, 307, 304, 305, 301, 302, 303, 296, 297, 298, 299,
                 291, 292, 293, 294, 295, 280, 281, 282, 283, 284, 268, 269, 270, 285, 286, 287, 271, 272, 273, 274, 275, 276, 277,
                 278, 265, 266, 267, 261, 262, 259, 260, 257, 258, 255, 256, 253, 254, 251, 252, 247, 242, 243, 244, 245, 246, 239,
                 236, 231, 232, 227, 228, 221, 213, 206, 207, 197, 188, 177, 178, 156, 131, 115, 103, 104, 105, 116, 117, 118, 119,
                 120, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 126, 127, 128,
                 152, 169, 182, 193, 210, 209, 215, 216, 217, 223, 229, 234, 237, 241]
# ── 河流剖面：按 river_profile 顺序连接 ──
ordered_rows = [riv_data[i][0][1] for i in river_profile]
ordered_cols = [riv_data[i][0][2] for i in river_profile]
ordered_stages = [riv_data[i][1] for i in river_profile]
ordered_bots = [riv_data[i][3] for i in river_profile]
ordered_gw = [head_last_2d[r, c] for (r, c) in zip(ordered_rows, ordered_cols)]

# 沿河累积距离
dists = []
cum_dist = 0
for i in range(len(ordered_rows)):
    if i == 0:
        dists.append(0)
    else:
        dr = ordered_rows[i] - ordered_rows[i-1]
        dc = ordered_cols[i] - ordered_cols[i-1]
        cum_dist += np.sqrt((dr * delc_val)**2 + (dc * delr_val)**2)
        dists.append(cum_dist)

fig, ax = plt.subplots(1, 1, figsize=(18, 6))

# 河床填充
ax.fill_between(dists, ordered_bots, ordered_stages, alpha=0.2, color='cyan')

# 河底（虚线）
ax.plot(dists, ordered_bots, 'k--', linewidth=1.5, label='River Bottom')

# 河水位（实线）
ax.plot(dists, ordered_stages, 'b-', linewidth=1.5, label='River Stage')

# 地下水头（area fill 到图底部）
ax.fill_between(dists, 0, ordered_gw, alpha=0.3, color='green', label='GW Head')
ax.plot(dists, ordered_gw, 'g-', linewidth=1.5)

# 标注主要河流段（根据 col 变化）
prev_col = ordered_cols[0]
for i in range(1, len(ordered_cols)):
    if ordered_cols[i] != prev_col:
        ax.axvline(x=dists[i], color='grey', linestyle=':', alpha=0.5)
        prev_col = ordered_cols[i]

ax.set_xlabel('Distance along river (m)')
ax.set_ylabel('Elevation (m)')
ax.set_title('River Profile with Groundwater Head')
ax.legend(loc='upper right', fontsize=10)
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# ── 前五抽水井横剖面（含平面图标注剖面线）──
fig, axes = plt.subplots(2, 5, figsize=(20, 8))

for i, (w, q) in enumerate(top5_wells):
    wr, wc = w[0][1], w[0][2]
    
    ax_plan = axes[0, i]
    head_2d_plot = head_last_2d.copy()
    head_2d_plot[np.isnan(head_2d_plot)] = 0
    ax_plan.contour(head_2d_plot, levels=levels, colors='black', linewidths=0.5, origin='lower')
    ax_plan.scatter(edge_cols, edge_rows, s=0.3, c='grey', alpha=0.3, marker='s')
    ax_plan.scatter(riv_cols, riv_rows, s=1, c='deepskyblue', alpha=0.4)
    ax_plan.axhline(y=wr, color='red', linestyle='--', linewidth=1)
    ax_plan.plot(wc, wr, 'o', color='red', markersize=6, zorder=10)
    ax_plan.set_title(f'Well ({wr},{wc})', fontsize=9)
    ax_plan.set_aspect('equal')
    ax_plan.set_xticks([])
    ax_plan.set_yticks([])
    
    ax_xs = axes[1, i]
    pxs = flopy.plot.PlotCrossSection(model=gw_mf6.state._flopy_gwf, line={"row": wr}, ax=ax_xs)
    pxs.plot_array(head_last_2d)
    ax_xs.axvline(x=(wc+0.5)*delr_val, color='red', linestyle=':', linewidth=1.5)
    ax_xs.set_title(f'Q={q/len(wel_budget):.0f} m³', fontsize=9)

plt.tight_layout()
plt.show()
# 检查mass balance
# 读取所有时间步的 RCH 流量
rch_ts = []
for totim in times:
    rch = cbb.get_data(text="RCH", totim=totim)[0]
    total_rch = rch['q'].sum()
    rch_ts.append(total_rch)
rch_ts = pd.Series(rch_ts, index=gw_mf6_leakage.index)
ruralhydro1_result = results.groupby('node').get_group('1823-ruralhydro').groupby('variable').get_group('percolation.volume')['value']
ruralhydro2_result = results.groupby('node').get_group('1683-ruralhydro').groupby('variable').get_group('percolation.volume')['value']

(ruralhydro1_result + ruralhydro2_result - rch_ts).plot()

########################
# 与观测水头时间序列对比
import os
obs_dir = r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\GW level'

inside_map = {
    '31ee2d1f-df9f-461c-bb77-2aca294250fe-gw-dipped-i-mAOD-qualified': (103, 30),
    '5f1ad9ed-45ff-42fc-b97d-aaff93de1ef0-gw-dipped-i-mAOD-qualified': (100, 25),
    '6aead97c-0040-4e31-889d-01f628faf990-gw-dipped-i-mAOD-qualified': (82, 1),
    '7fab534d-fd57-4432-8676-aab4e8c066d2-gw-dipped-i-mAOD-qualified': (60, 93),
    'e4b324b5-60f9-48c2-9d64-d89d22a5305e-gw-dipped-i-mAOD-qualified': (76, 60),
}

# 读取所有时间步水头
head_all = headobj.get_alldata()
head_all = head_all[:, 0, :, :]

# 最后一步水头用于背景
head_last_2d = head_all[-1].copy()
head_last_2d[head_last_2d > 1e10] = np.nan

fig, ax = plt.subplots(figsize=(10, 8))
im = ax.imshow(head_last_2d, cmap='Blues', origin='lower', alpha=0.6)
plt.colorbar(im, ax=ax, label='Head (m)', shrink=0.7)

for bid, (r, c) in inside_map.items():
    ax.scatter(c, r, s=100, c='red', marker='o', edgecolors='black', linewidth=1, zorder=5)
    ax.annotate(bid[:5], (c, r), xytext=(8, 8), textcoords='offset points', 
                fontsize=8, color='red', fontweight='bold')

ax.set_xlabel('Column')
ax.set_ylabel('Row')
ax.set_title('Observation Wells (inside boreholes)')
plt.tight_layout()
plt.show()

# 生成时间轴
sim_dates = pd.date_range('2000-01-01', periods=head_all.shape[0], freq='D')

n_boreholes = len(inside_map)
fig, axes = plt.subplots(n_boreholes, 1, figsize=(14, 3*n_boreholes))
if n_boreholes == 1:
    axes = [axes]

for i, (bid, (r, c)) in enumerate(inside_map.items()):
    sim_head = head_all[:, r, c]
    
    obs_file = None
    for f in os.listdir(obs_dir):
        if bid[:20] in f and f.endswith('.csv'):
            obs_file = os.path.join(obs_dir, f)
            break
    
    if obs_file is None:
        print(f"  [WARN] {bid[:20]}... 无观测文件")
        axes[i].text(0.5, 0.5, f'{bid[:30]}...\n无观测数据', ha='center', va='center', transform=axes[i].transAxes)
        continue
    
    obs = pd.read_csv(obs_file)
    obs['date'] = pd.to_datetime(obs['date'])
    obs = obs[obs['date'] >= '2000-01-01']
    
    if len(obs) == 0:
        axes[i].text(0.5, 0.5, f'{bid[:30]}...\n2000年后无数据', ha='center', va='center', transform=axes[i].transAxes)
        continue
    
    axes[i].scatter(obs['date'], obs['value'], s=10, c='blue', alpha=0.6, label='Observed')
    axes[i].plot(sim_dates, sim_head, 'r-', linewidth=1, label='Simulated')
    
    axes[i].set_ylabel('Head (m)')
    axes[i].set_title(f'{bid[:50]}... (row={r}, col={c})')
    axes[i].legend(fontsize=8, loc='upper right')
    axes[i].grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# %%
# 计算 gw-gw 交换量
from flopy.utils import CellBudgetFile
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# 读取边界分类
boundary_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\boundary_classification.csv')

# 读取 budget
ghb_bud = cbb.get_data(text='GHB')

# 获取 nrow/ncol
grid_df = pd.read_csv(r'D:\Huawei\Independent\WatSysInt\5.0\1823-1683-gw\raw_data\grid_cells.csv')
nrow = grid_df['row'].max() + 1
ncol = grid_df['col'].max() + 1

# 提取每个边界网格的 GHB 流量
flux_records = []
for t_idx, t_step in enumerate(ghb_bud):
    for i in range(len(t_step['node'])):
        node_id = t_step['node'][i]
        r, c = np.unravel_index(node_id - 1, (nrow, ncol))
        q = t_step['q'][i]
        flux_records.append({'t': t_idx, 'row': r, 'col': c, 'q': q})

flux_df = pd.DataFrame(flux_records)

# 合并边界类型
flux_df = flux_df.merge(boundary_df, on=['row', 'col'], how='inner')

# 按边界类型汇总
summary = flux_df.groupby('type').agg(
    mean_flux=('q', 'mean'),
    total_flux=('q', 'sum'),
    std_flux=('q', 'std'),
    n_timesteps=('t', 'nunique')
).reset_index()

# 正确网格数
n_cells_by_type = flux_df.groupby('type')[['row', 'col']].apply(
    lambda g: g.drop_duplicates().shape[0], include_groups=False
)
summary['n_cells'] = summary['type'].map(n_cells_by_type)

# 整个边界的日均总通量
summary['total_flux_per_day'] = summary['total_flux'] / summary['n_timesteps']

print("GHB 边界交换通量汇总 (m³/d):")
print("="*100)
print(f"{'边界类型':<18s} {'单元均值':>10s} {'边界日均':>12s} {'总通量':>12s} {'网格数':>6s}")
print("-"*100)
for _, row in summary.iterrows():
    if row['type'] != '1683-1823':
        print(f"{row['type']:<18s} {row['mean_flux']:>10.2f} {row['total_flux_per_day']:>12.2f} "
              f"{row['total_flux']:>12.2f} {row['n_cells']:>6d}")

print(f"\n各 type 网格数之和: {summary['n_cells'].sum()}")

# 按流域对画时间序列
fig, ax = plt.subplots(figsize=(14, 6))
for btype in sorted(summary['type'].unique()):
    if 'external' not in btype:
        subset = flux_df[flux_df['type'] == btype]
        ts = subset.groupby('t')['q'].sum()
        ax.plot(ts.index, ts.values, label=btype, alpha=0.7, linewidth=1)

ax.set_xlabel('Time step')
ax.set_ylabel('Total flux (m³/d)')
ax.set_title('GHB Exchange Flux between Subcatchments')
ax.legend(fontsize=7, loc='upper right')
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()
# %%
# ============================================================
# 1. 读取数据
# ============================================================
data_dir = r'D:\Huawei\PhD\Year4\GW-WSIMOD\River Lee_Wangdong1\v0'

# 观测流量
val_flows = pd.read_parquet(os.path.join(data_dir, "validation_flows.gzip"))

# 模拟结果
sim_results_dir = r'D:\Huawei\Independent\WatSysInt\5.0'
df_parquet = pd.read_parquet(os.path.join(sim_results_dir, 'simulation_results_Model.parquet'))
df_sim = df_parquet[df_parquet['variable'] == 'outflow.volume'].copy()
df_sim['time'] = pd.to_datetime(df_sim['time'])

# wfdid → nrfa_id 映射
wfdid_to_nrfa = {
    '1823': '38033', '1683': '38018',
}

# ============================================================
# 2. 筛选时间范围
# ============================================================
t_start = pd.to_datetime('2000-01-01')
t_end = pd.to_datetime('2020-12-31')

# ============================================================
# 3. 逐个站点绘图 + 计算指标
# ============================================================
metric_df = pd.DataFrame(index=wfdid_to_nrfa.values(), 
                          columns=['nse', 'rmse', 'r', 'ksg', 'mape', 'pbias'])

figs_dir = os.path.join('plots')

for wfdid, nrfa_id in wfdid_to_nrfa.items():
    sim_node = f'{wfdid}-river'
    
    # 检查模拟数据
    if sim_node not in df_sim['node'].unique():
        print(f"  [WARN] {sim_node} 不在模拟结果中，跳过 {nrfa_id}")
        continue
    
    # 获取观测数据
    obs_data = val_flows[val_flows['nrfa-id'] == nrfa_id]
    if len(obs_data) == 0:
        print(f"  [WARN] {nrfa_id} 不在观测数据中，跳过")
        continue
    
    obs_flow = obs_data.set_index('time')['obs_flow']  # m³/s
    
    # 获取模拟流量 (m³/d → m³/s)
    sim_flow = df_sim[df_sim['node'] == sim_node].set_index('time').loc[t_start:t_end]
    sim_flow = sim_flow['value'] / 86400
    
    # 对齐时间
    common_idx = obs_flow.index.intersection(sim_flow.index)
    obs = obs_flow.loc[common_idx]
    sim = sim_flow.loc[common_idx]
    
    if len(common_idx) < 10:
        print(f"  [WARN] {nrfa_id} ({wfdid}) 公共时间点不足 ({len(common_idx)})，跳过")
        continue
    
    obs_vals = obs.values.ravel()
    sim_vals = sim.values.ravel()
    
    # 计算指标
    nse = 1 - np.sum((obs_vals - sim_vals)**2) / np.sum((obs_vals - obs_vals.mean())**2)
    rmse = np.sqrt(np.mean((obs_vals - sim_vals)**2))
    r = np.corrcoef(obs_vals, sim_vals)[0, 1]
    std_ratio = sim_vals.std() / obs_vals.std() if obs_vals.std() > 0 else 0
    mean_ratio = sim_vals.mean() / obs_vals.mean() if obs_vals.mean() != 0 else 0
    kge = 1 - np.sqrt((r - 1)**2 + (std_ratio - 1)**2 + (mean_ratio - 1)**2)
    mape = np.mean(np.abs((sim_vals - obs_vals) / np.maximum(obs_vals, 1e-6))) * 100
    pbias = np.sum(sim_vals - obs_vals) / np.sum(obs_vals) * 100 if np.sum(obs_vals) != 0 else np.nan
    
    metric_df.loc[nrfa_id] = [nse, rmse, r, kge, mape, pbias]
    
    # 绘图
    fig, ax = plt.subplots(1, 1, figsize=(18, 5))
    ax.scatter(obs.index, obs, s=3, c='blue', label='Observed', zorder=2)    # ← 点
    ax.plot(sim.index, sim, 'r-', label='Simulated', linewidth=1.5, alpha=0.8)
    ax.set_xlim([t_start, t_end])
    ymax = max(obs.max(), sim.max()) * 1.3
    ax.set_ylim([0, ymax])
    ax.set_title(f'{nrfa_id} ({wfdid}-river)  NSE={nse:.3f}  KGE={kge:.3f}  PBIAS={pbias:.1f}%', fontsize=14)
    ax.set_ylabel('Flow (m³/s)', fontsize=12)
    ax.legend(fontsize=12)
    ax.tick_params(labelsize=10)
    ax.grid(True, alpha=0.3)
    ax.set_frame_on(False)
    plt.tight_layout()
    
    print(f"  {nrfa_id} ({wfdid}): NSE={nse:.3f}, KGE={kge:.3f}, PBIAS={pbias:.1f}%")
