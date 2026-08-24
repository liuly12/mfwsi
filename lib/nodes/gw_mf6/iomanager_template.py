# Auto-generated behaviors file
# User-defined functions extracted from template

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

def add_self_name_in(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'lateralflow_in': attr_record_value
            }
    return info

def add_self_name_out(attr_record_value, auxiliary_attrs, arc_ratio = None):
    info = {'name': auxiliary_attrs['_name'],
            'lateralflow_out': attr_record_value
            }
    return info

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

def handle_urbanhydro_leakage(input_attr, request, auxiliary_attrs):
    cell_area = auxiliary_attrs['cell_area']
    
    # 创建 land_name -> index 的映射
    land_index = {}
    for i, record in enumerate(input_attr):
        # record[0] = cellid, record[1] = recharge, record[2] = boundname (即 land_name)
        land_name = record[2]
        if land_name not in land_index:
            land_index[land_name] = []
        land_index[land_name].append(i)
    
    # 处理每个城区的渗漏
    for land_name, leakage in request.info.items():
        volume_m3_d = leakage.volume
        
        if land_name in land_index:
            indices = land_index[land_name]
            n_cells = len(indices)
            
            if n_cells == 0:
                continue
            
            # 每个网格分配均等的渗漏量
            leakage_per_cell = volume_m3_d / n_cells
            
            for idx in indices:
                cellid = input_attr[idx][0]
                row, col = cellid[1], cellid[2]
                
                # 体积流量 → 补给率 (m/d)
                leakage_rate = leakage_per_cell / cell_area[row, col]
                
                # ✅ 关键区别：累加到现有的 recharge 值上
                record = list(input_attr[idx])
                record[1] += leakage_rate  # 使用 += 累加
                input_attr[idx] = tuple(record)
    
    return input_attr, request

