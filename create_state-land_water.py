# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 10:32:49 2026

@author: leyan
"""

# %%
from core.templates import StateTemplate
from core.factory import StateBuilder
################################
# 例1.1 soil
################################
# Soil 类
statetemplate = StateTemplate(class_name='SoilWater', base_class='ContainerState')

statetemplate.add_attr(attr_name = 'storage', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '土壤水')
statetemplate.add_attr(attr_name = 'actual_infiltration', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际入渗')

statetemplate.add_attr(attr_name = 'attempted_infiltration', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '降雨入流')
statetemplate.add_attr(attr_name = 'potential_et', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '参考蒸发')
# statetemplate.add_attr(attr_name = 'temperature', attr_type = 'inputs', attr_value = 20, attr_unit = 'oC', attr_doc = '土壤温度')

statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
statetemplate.add_attr(attr_name = 'surface_runoff', attr_type = 'outputs', attr_value ={'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地表产流')
statetemplate.add_attr(attr_name = 'subsurface_runoff', attr_type = 'outputs', attr_value ={'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '壤中产流')
statetemplate.add_attr(attr_name = 'percolation', attr_type = 'outputs', attr_value ={'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '地下产流')

statetemplate.add_attr(attr_name = 'depth', attr_type = 'parameters', attr_value = 1, attr_unit = 'm', attr_doc = '根系长度')
statetemplate.add_attr(attr_name = 'area', attr_type = 'parameters', attr_value = 10, attr_unit = 'm2', attr_doc = '面积')
statetemplate.add_attr(attr_name = 'total_porosity', attr_type = 'parameters', attr_value = 0.45, attr_unit = '0-1', attr_doc = '总孔隙率，后续会自动转换为m3')
statetemplate.add_attr(attr_name = 'field_capacity', attr_type = 'parameters', attr_value = 0.3, attr_unit = '0-1', attr_doc = '田间持水能力，后续会自动转换为m3')
statetemplate.add_attr(attr_name = 'wilting_point', attr_type = 'parameters', attr_value = 0.15, attr_unit = '0-1', attr_doc = '凋萎系数，后续会自动转换为m3')
statetemplate.add_attr(attr_name = 'infiltration_capacity', attr_type = 'parameters', attr_value = 40, attr_unit = 'mm', attr_doc = '入渗能力，后续会自动转换为m3s')
statetemplate.add_attr(attr_name = 'surface_runoff_coefficient', attr_type = 'parameters', attr_value = 0.25, attr_unit = '0-1', attr_doc = '地表产流系数 = surface / effective_precipitation')
statetemplate.add_attr(attr_name = 'percolation_coefficient', attr_type = 'parameters', attr_value = 0.1, attr_unit = '0-1', attr_doc = '地下产流系数 = percolation / (subsurface + percolation)')
statetemplate.add_attr(attr_name = 'water_quality_indicators_info', attr_type = 'parameters', attr_value = {}, attr_unit = '-', attr_doc = '水质综合信息')

def validate_waterparcel(self):
    """重新初始化所有waterparcel里面的waterqualityindicators""" #!!! 仍然不是很优雅，感觉需要重新设计
    if not self.water_quality_indicators_info:
        return

    reference_keys = None
    reference_info = None
    for attr in self._defined_states:
        state_attr = getattr(self, attr)
        if isinstance(state_attr, WaterParcel):
            # 1. 合并全局配置与局部覆盖
            initial_cfg = self._initial_config.get(attr, {})
            merged_info = utilities.recursive_override_config(
                self.water_quality_indicators_info,
                initial_cfg.get('water_quality_indicators_info', {})
            )
            state_attr.water_quality_indicators_info = merged_info
            state_attr._initialise_water_quality_indicators()
            # 2. 检查所有 WaterParcel 的指标名称集合是否一致
            current_keys = set(merged_info.keys())
            if reference_keys is None:
                reference_keys = current_keys
                reference_info = merged_info
            elif reference_keys != current_keys:
                raise ValueError(
                    f"WaterParcel 属性 '{attr}' 的水质指标集合 {current_keys} "
                    f"与预期 {reference_keys} 不一致，请检查配置。"
                )
    # 3. 所有 WaterParcel 指标种类一致，把统一后的配置回写到 self，方便外部读取
    if reference_info is not None:
        self.water_quality_indicators_info = reference_info
    
    # 更新水质过程运行顺序
    self._behaviour_running_order.append('state:storage')

def transform_into_volume(self):
    """无量纲/mm参数转换为体积m3"""
    soil_volume = self.depth * self.area
    self.total_porosity *= soil_volume
    self.field_capacity *= soil_volume
    self.wilting_point *= soil_volume
    
    self.infiltration_capacity *= constants.MM_TO_M * self.area

def water_balance(self):
    """水量平衡"""
    # 计算入渗量
    infiltration_capacity = min(self.infiltration_capacity, self.total_porosity - self.storage.volume) # [m3] 动态更新入渗能力
    self.actual_infiltration = self.attempted_infiltration.copy() # [WaterParcel] 默认均可入渗
    direct_surface_runoff = self.storage.generate_blank_waterparcel() # 空[WaterParcel] # 需要设计一个空的
    if self.attempted_infiltration.volume > infiltration_capacity:
        direct_surface_runoff = self.actual_infiltration.remove_proportion(self.attempted_infiltration.volume - infiltration_capacity)
    
    # 计算潜在土壤含水量
    potential_storage = self.storage.copy()
    potential_storage.mix(self.actual_infiltration)
    potential_storage.remove(self.potential_et)
    
    # 分类讨论[计算变量均为WaterParcel]
    if potential_storage.volume > self.field_capacity: # [m3]
        self.actual_et = self.potential_et
        effective_precipitation = potential_storage.remove_proportion(potential_storage.volume - self.field_capacity)
        self.storage = potential_storage
    else:
        effective_precipitation = self.storage.generate_blank_waterparcel() # 空[WaterParcel]
        if potential_storage.volume < self.wilting_point: # [m3]
            self.actual_et = self.potential_et.copy()
            self.actual_et.remove_proportion(self.wilting_point - potential_storage.volume) # 移除凋萎系数下不能被蒸发的部分
            self.storage.mix(self.actual_infiltration)
            self.storage.remove(self.actual_et)
        else:
            self.actual_et = self.potential_et
            self.storage = potential_storage
    
    # 分配有效降水至径流产流[计算变量均为WaterParcel]
    self.surface_runoff = effective_precipitation.remove_proportion(effective_precipitation.volume * self.surface_runoff_coefficient)
    self.surface_runoff.mix(direct_surface_runoff) # 超渗产流 + 蓄满产流
    self.percolation = effective_precipitation.remove_proportion(effective_precipitation.volume * self.percolation_coefficient)
    self.subsurface_runoff = effective_precipitation

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_waterparcel, transform_into_volume])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [water_balance])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
SoilWater = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(SoilWater)
# %%
################################
# 例1.2 Routing tank
################################
statetemplate = StateTemplate(class_name='RoutingTank', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'storage', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '存储')
statetemplate.add_attr(attr_name = 'inflow', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际入流')
statetemplate.add_attr(attr_name = 'outflow', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际出流')
statetemplate.add_attr(attr_name = 'residence_time', attr_type = 'parameters', attr_value = 1, attr_unit = 'day', attr_doc = '滞留时间')
statetemplate.add_attr(attr_name = 'capacity', attr_type = 'parameters', attr_value = 1e9, attr_unit = 'm3', attr_doc = '容积')
statetemplate.add_attr(attr_name = 'water_quality_indicators_info', attr_type = 'parameters', attr_value = {}, attr_unit = '-', attr_doc = '水质综合信息')

def mass_balance(self):
    """
    水箱质量平衡计算
    完整处理水量、质量、浓度的同步更新，确保物质守恒
    """
    self.storage.mix(self.inflow)
    
    outflow_volume = self.storage.volume / self.residence_time
    self.outflow = self.storage.remove_proportion(outflow_volume)

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_waterparcel]) # 在上面soilwater定义了，不优雅
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [mass_balance])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
RoutingTank = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(RoutingTank)
# %%
################################
# 例1.1 pervious land
################################
statetemplate = StateTemplate(class_name='PerviousLand', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'soil_water', attr_type = 'states', attr_value = {'_class': 'SoilWater', 'init_config': {}, 
                                                                                     "acquire_keys": {('PerviousLand', 'attempted_infiltration'): 'attempted_infiltration', 
                                                                                                      ('PerviousLand', 'reference_et'): 'potential_et'}}, attr_unit = '-', attr_doc = '土壤水')
statetemplate.add_attr(attr_name = 'surface_runoff_routing_tank', attr_type = 'states', attr_value = {'_class': 'RoutingTank', 'init_config': {'residence_time': 2},
                                                                                                      "acquire_keys": {('soil_water', 'surface_runoff'): 'inflow'}}, attr_unit = '-', attr_doc = '地表径流汇流')
statetemplate.add_attr(attr_name = 'subsurface_runoff_routing_tank', attr_type = 'states', attr_value = {'_class': 'RoutingTank', 'init_config': {'residence_time': 10},
                                                                                                         "acquire_keys": {('soil_water', 'subsurface_runoff'): 'inflow'}}, attr_unit = '-', attr_doc = '壤中径流汇流')
statetemplate.add_attr(attr_name = 'percolation_routing_tank', attr_type = 'states', attr_value = {'_class': 'RoutingTank', 'init_config': {'residence_time': 25},
                                                                                                   "acquire_keys": {('soil_water', 'percolation'): 'inflow'}}, attr_unit = '-', attr_doc = '垂向地下补给汇流')
statetemplate.add_attr(attr_name = 'attempted_infiltration', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '计划入渗')

statetemplate.add_attr(attr_name = 'rainfall', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '降雨')
statetemplate.add_attr(attr_name = 'reference_et', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '参考蒸发')
statetemplate.add_attr(attr_name = 'temperature', attr_type = 'inputs', attr_value = 20, attr_unit = 'oC', attr_doc = '土壤温度')

statetemplate.add_attr(attr_name = 'irrigation', attr_type = 'inputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '灌溉入流')
# statetemplate.add_attr(attr_name = 'irrigation_demand', attr_type = 'outputs', attr_value = 0, attr_unit = 'm3', attr_doc = '灌溉入流')

statetemplate.add_attr(attr_name = 'actual_et', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '实际蒸发')
statetemplate.add_attr(attr_name = 'surface_runoff', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '有效降水转化')
statetemplate.add_attr(attr_name = 'subsurface_runoff', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '直接地表径流')
statetemplate.add_attr(attr_name = 'percolation', attr_type = 'outputs', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '直接地表径流')

def validate_settings(self):
    """"""
    # 检查设置
    
    
    self._register_acquire_keys(state_name = 'PerviousLand', acquire_keys = {('surface_runoff_routing_tank', 'outflow'): 'surface_runoff',
                                                                             ('subsurface_runoff_routing_tank', 'outflow'): 'subsurface_runoff',
                                                                             ('percolation_routing_tank', 'outflow'): 'percolation',                
                                                                             })

    self._behaviour_running_order = ['calculate_attempted_infiltration', 
                                     'state:soil_water', 
                                     'state:surface_runoff_routing_tank', 
                                     'state:subsurface_runoff_routing_tank', 
                                     'state:percolation_routing_tank',
                                     'update_outputs' # 不运行behaviours不更新，感觉逻辑有点问题，需要重新设计
                                     ]

def calculate_attempted_infiltration(self):
    """计算计划入渗"""
    # [WaterParcel]
    self.attempted_infiltration = self.rainfall.copy()
    self.attempted_infiltration.mix(self.irrigation)

def update_outputs(self):
    """水文全过程"""
    pass

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_settings])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [calculate_attempted_infiltration, update_outputs])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
statetemplate.dep_manager.register('SoilWater', 'lib.nodes.soilwater', 'SoilWater')
statetemplate.dep_manager.register('RoutingTank', 'lib.nodes.routingtank', 'RoutingTank')
PerviousLand = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(PerviousLand)
# %%
################################
# 例1.3 河道马斯京根演算模块
################################
statetemplate = StateTemplate(class_name='RiverMuskingum', base_class='ContainerState')

# ========== 水流状态 ==========
statetemplate.add_attr('storage', 'states',
    {'_class': 'WaterParcel', 'init_config': {}}, '-', '河段蓄水量')
# ========== 水流输入 ==========
statetemplate.add_attr('inflow', 'inputs',
    {'_class': 'WaterParcel', 'init_config': {}}, '-', '上游入流')

# ========== 河道几何参数 ==========
statetemplate.add_attr('length', 'parameters', 1000.0, 'm', '河段长度')
statetemplate.add_attr('bottom_width', 'parameters', 5.0, 'm', '河底宽度')
statetemplate.add_attr('side_slope', 'parameters', 1.0, '-', '边坡系数（水平/垂直，0为矩形）')
statetemplate.add_attr('channel_depth', 'parameters', 3.0, 'm', '河道深度（用于限制水深）') # 暂时未被启用，可以后续用来计算漫滩流量
statetemplate.add_attr('mannning_n', 'parameters', 0.03, '-', '曼宁糙率系数')
statetemplate.add_attr('slope', 'parameters', 0.001, '-', '河底比降')
# ========== 河道状态参数 ==========
statetemplate.add_attr('depth', 'parameters', 0, 'm', '深度')
statetemplate.add_attr('top_width', 'parameters', 0, 'm', '河顶宽度')
statetemplate.add_attr('area', 'parameters', 0, '-', '断面面积')
statetemplate.add_attr('wetted_perimeter', 'parameters', 0, 'm', '湿周长度')
statetemplate.add_attr('hydraulic_radius', 'parameters', 0, '-', '水力半径')
statetemplate.add_attr('channel_velocity', 'parameters', 0.0, 'm/s', '河道断面平均流速')
# ========== 马斯京根参数 ==========
statetemplate.add_attr('K', 'parameters', None, 's', '蓄水常数（None时由曼宁公式自动估算）')
statetemplate.add_attr('x', 'parameters', 0.2, '-', '流量比重因子（0~0.5）')
statetemplate.add_attr('prev_inflow_vol', 'parameters', 0.0, 'm³', '上一时段入流体积')
statetemplate.add_attr('prev_outflow_vol', 'parameters', 0.0, 'm³', '上一时段出流体积')
# ========== 损失参数 ==========
statetemplate.add_attr('bed_conductivity', 'parameters', 0.0, 'm/s', '河床水力传导度（0表示无渗漏）')
statetemplate.add_attr('pet', 'inputs', 0.0, 'm/s', '潜在蒸散发速率（由外部气象模块提供）')

# ========== 水流输出 ==========
statetemplate.add_attr('outflow', 'outputs',
    {'_class': 'WaterParcel', 'init_config': {}}, '-', '下游出流')
statetemplate.add_attr('evap_loss', 'outputs', {'_class': 'WaterParcel', 'init_config': {}}, '-', '本时段蒸发损失')
statetemplate.add_attr('seepage_loss', 'outputs', {'_class': 'WaterParcel', 'init_config': {}}, '-', '本时段渗漏损失')


# ==================== 辅助函数 ====================

def _calc_geometry(self):
    """
    根据当前蓄水量计算河道水力要素（梯形断面）。
    返回: (depth, area, top_width, wetted_perimeter, hydraulic_radius)
    """
    volume = self.storage.volume
    b = self.bottom_width
    z = self.side_slope
    L = self.length

    if volume <= 0:
        return 0.0, 0.0, b, b, 0.0

    if z == 0:
        # 矩形断面：V = b * y * L  =>  y = V / (b * L)
        depth = volume / (b * L)
        area = b * depth
        top_width = b
        wetted_perimeter = b + 2 * depth
    else:
        # 梯形断面：V = (b + z*y) * y * L
        # 解二次方程：z*L*y² + b*L*y - V = 0
        a_coef = z * L
        b_coef = b * L
        c_coef = -volume
        discriminant = b_coef**2 - 4 * a_coef * c_coef
        depth = (-b_coef + discriminant**0.5) / (2 * a_coef)
        area = (b + z * depth) * depth
        top_width = b + 2 * z * depth
        wetted_perimeter = b + 2 * depth * (1 + z**2)**0.5

    hydraulic_radius = area / wetted_perimeter if wetted_perimeter > 0 else 0.0
    
    self.depth = depth
    self.area = area
    self.top_width = top_width
    self.wetted_perimeter = wetted_perimeter
    self.hydraulic_radius = hydraulic_radius

def _estimate_K(self):
    """
    使用曼宁公式估算蓄水常数 K（洪水波传播时间）。
    K = L / V，其中 V 由曼宁公式计算。
    """
    self._calc_geometry()
    if self.hydraulic_radius <= 0:
        self.K = self.delta_t  # 无水时返回步长作为兜底
    else:
        velocity = (1 / self.mannning_n) * (self.hydraulic_radius ** (2/3)) * (self.slope ** 0.5)
        if velocity <= 0:
            self.K = self.delta_t
        else:
            self.K = self.length / velocity

def _muskingum_coefficients(self, K, x, dt):
    """
    计算马斯京根系数 C0, C1, C2。
    确保 C0 + C1 + C2 = 1。
    """
    denominator = K - K * x + 0.5 * dt
    C0 = (-K * x + 0.5 * dt) / denominator
    C1 = (K * x + 0.5 * dt) / denominator
    C2 = (K - K * x - 0.5 * dt) / denominator
    return C0, C1, C2

# ==================== 核心行为 ====================

def validate_waterparcel(self):
    """校验 storage/inflow/outflow 的水质指标一致性"""
    if not (self.storage.water_quality_indicators_info ==
            self.inflow.water_quality_indicators_info ==
            self.outflow.water_quality_indicators_info):
        raise ValueError("storage/inflow/outflow 的 water_quality_indicators_info 设置不一致，请检查 config")

def river_muskingum_routing(self):
    """
    基于马斯京根法的河道洪水演算，包含蒸发和渗漏损失，严格保证质量守恒。
    """
    # ---- 1. 混合入流 ----
    self.storage.mix(self.inflow)

    # ---- 2. 物质衰减/反应 ----
    self.storage.run_behaviours()

    # ---- 3. 计算河道蒸发损失 ----
    self._calc_geometry()
    surface_area = self.top_width * self.length
    evap_volume = self.pet * surface_area * self.delta_t
    evap_volume = min(evap_volume, self.storage.volume * 0.5)  # 限制蒸发不超过蓄水的一半
    
    self.evap_loss = self.storage.copy()
    self.evap_loss.empty() # 空[WaterParcel]
    if evap_volume > 0:
        self.evap_loss.volume = evap_volume
    self.storage.remove(self.evap_loss)  # 蒸发只带走纯水

    # ---- 4. 计算河道渗漏损失 ----
    self.seepage_loss = self.storage.copy()
    self.seepage_loss.empty() # 空[WaterParcel]
    if self.bed_conductivity > 0:
        self._calc_geometry()
        bed_area = self.wetted_perimeter * self.length
        seepage_volume = self.bed_conductivity * bed_area * self.delta_t # 需要增加对于gw head的判断
        seepage_volume = min(seepage_volume, self.storage.volume * 0.5) # 限制渗水不超过蓄水的一半
        if seepage_volume > 0:
            self.seepage_loss = self.storage.remove_proportion(seepage_volume)

    # ---- 5. 确定马斯京根参数 ----
    self._estimate_K()
    x_val = max(0.0, min(0.5, self.x))  # 钳制在 [0, 0.5]

    # ---- 6. 子时段演算（保证数值稳定） ----
    if self.K <= 0 or self.K < self.delta_t * 0.1:
        # K 太小，退化为简单出流（全部蓄水作为出流）
        outflow_volume = self.storage.volume
        self.outflow = self.storage.remove_proportion(outflow_volume)
        self.prev_inflow_vol = self.inflow.volume
        self.prev_outflow_vol = outflow_volume
    else:
        # 计算子时段数
        n_sub = max(1, int(self.delta_t / self.K) + 1)
        sub_dt = self.delta_t / n_sub
        sub_inflow_vol = self.inflow.volume / n_sub

        C0, C1, C2 = self._muskingum_coefficients(self.K, x_val, sub_dt)

        I1 = self.prev_inflow_vol
        Q1 = self.prev_outflow_vol
        total_outflow = 0.0

        for _ in range(n_sub):
            I2 = sub_inflow_vol
            Q2 = C0 * I2 + C1 * I1 + C2 * Q1
            Q2 = max(0.0, Q2)
            total_outflow += Q2
            I1 = I2
            Q1 = Q2

        # 限制出流不超过当前蓄水量
        total_outflow = min(total_outflow, self.storage.volume)

        # ---- 7. 从 storage 中移除出流 ----
        self.outflow = self.storage.remove_proportion(total_outflow)

        # ---- 8. 更新马斯京根状态变量 ----
        self.prev_inflow_vol = self.inflow.volume
        self.prev_outflow_vol = total_outflow

    # ---- 9. 更新诊断输出 ----
    self._calc_geometry()
    if self.depth > 0 and self.K is not None and self.K > 0:
        self.channel_velocity = self.length / self.K if isinstance(self.K, (int, float)) else 0.0
    else:
        self.channel_velocity = 0.0

# ==================== 注册行为与依赖 ====================

statetemplate.add_behaviours('initialise_behaviours', [validate_waterparcel])
statetemplate.add_behaviours('run_behaviours', [river_muskingum_routing])
statetemplate.add_behaviours('auxiliary_behaviours', [_calc_geometry, _estimate_K, _muskingum_coefficients])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
# 生成类
RiverMuskingum = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(RiverMuskingum)
# %%
################################
# 例1.4 Data
################################
# Data 类
statetemplate = StateTemplate(class_name='DataStorage', base_class='State')
statetemplate.add_attr(attr_name = 'timeseries_data', attr_type = 'parameters', attr_value = {}, attr_unit = '-', attr_doc = '时变数据')
statetemplate.add_attr(attr_name = 'constant_data', attr_type = 'parameters', attr_value = {}, attr_unit = '-', attr_doc = '不变数据')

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
    
def update_data(self):
    """
    根据时间步长更新state属性的数据，对与constant data不更新
    """
    for timeseries_data_name, timeseries_data_values in self.timeseries_data.items():
        if self.t in timeseries_data_values:
            setattr(self, timeseries_data_name, timeseries_data_values.get(self.t))
        else:
            raise KeyError(f'数据{timeseries_data_name}不包含时间{self.t}的数值，请检查并重新载入数据')

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [initialise_data_attrs, transform_fmt])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [update_data])
statetemplate.add_behaviours(behaviour_type = 'auxiliary_behaviours', behaviours = [to_datetime])
statetemplate.dep_manager.register('datetime', 'datetime', 'datetime')
DataStorage = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(DataStorage)
from lib.nodes.datastorage import DataStorage
config = {'name': 'datastorage',
          't': 0,
          'delta_t' : 1,
          'timeseries_data': {'temperature': {'2024-05-20 00:00:00': 20, 
                                              '2024-05-20 00:00:01': 21,
                                              '2024-05-20 00:00:02': 22,
                                              '2024-05-20 00:00:03': 23, 
                                              '2024-05-20 00:00:04': 24,
                                              '2024-05-20 00:00:05': 25,
                                              }},
          'constant_data': {'latitude': 51,
                            }
          }
datastorage = DataStorage(**config)
# 测试update_data
datastorage.t = datastorage.to_datetime(['2024-05-20 00:00:04'])[0]
datastorage.update_data()
print(datastorage.temperature, datastorage.latitude)
print(datastorage._attr_types)