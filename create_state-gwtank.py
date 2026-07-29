# -*- coding: utf-8 -*-
"""
Created on Wed May 20 14:51:36 2026

@author: leyan
"""

# %%
from core.templates import StateTemplate
from core.factory import StateBuilder

################################
# 例1.1 GW Tank
################################
statetemplate = StateTemplate(class_name='GroundwaterTank', base_class='ContainerState')
statetemplate.add_attr(attr_name = 'storage', attr_type = 'states', attr_value = {'_class': 'WaterParcel', 'init_config': {}}, attr_unit = '-', attr_doc = '存储')
statetemplate.add_attr(attr_name = 'head', attr_type = 'states', attr_value = 0, attr_unit = 'm(above sea level)', attr_doc = '水头')

statetemplate.add_attr(attr_name = 'recharge', attr_type = 'inputs', attr_value = {}, attr_unit = '-', attr_doc = '地上入渗，按照所连接的land_name设置，list of WaterParcel')
statetemplate.add_attr(attr_name = 'well_fluxes', attr_type = 'inputs', attr_value = {}, attr_unit = '-', attr_doc = '井抽水/注入，按照所连接的well_name设置，list of volume')
statetemplate.add_attr(attr_name = 'external_heads', attr_type = 'inputs', attr_value = {'gw': {}, 'surface_wb': {}, 'pipe': {}}, attr_unit = '-', attr_doc = '与额外边界交互的水头，按照所连接的node_name设置，区分是river/pipe与gw等')
statetemplate.add_attr(attr_name = 'external_inflows', attr_type = 'inputs', attr_value = {}, attr_unit = '-', attr_doc = '与额外边界交互的入流通量,，按照所连接的node_name设置，+表示流出gw，-表示流入gw')

statetemplate.add_attr(attr_name = 'external_inflow_demands', attr_type = 'outputs', attr_value = {}, attr_unit = '-', attr_doc = '与额外边界交互的入流通量,，按照所连接的node_name设置，+表示流出gw，-表示流入gw')
statetemplate.add_attr(attr_name = 'external_outflows', attr_type = 'outputs', attr_value = {}, attr_unit = '-', attr_doc = '与额外边界交互的出流通量,，按照所连接的node_name设置，+表示流出gw，-表示流入gw')

statetemplate.add_attr(attr_name = 'capacity', attr_type = 'parameters', attr_value = 1e9, attr_unit = 'm3', attr_doc = '容积')
statetemplate.add_attr(attr_name = 'z_surface', attr_type = 'parameters', attr_value = 100, attr_unit = 'm(above sea level)', attr_doc = '地表平均高程')
statetemplate.add_attr(attr_name = 'z_bottom', attr_type = 'parameters', attr_value = 0, attr_unit = 'm(above sea level)', attr_doc = '含水层底部平均高程')
statetemplate.add_attr(attr_name = 'area', attr_type = 'parameters', attr_value = 100, attr_unit = 'm2', attr_doc = '面积')
statetemplate.add_attr(attr_name = 's', attr_type = 'parameters', attr_value = 1e-2, attr_unit = 'm3', attr_doc = '储水系数，对应于非承压层sy与承压层ss')
statetemplate.add_attr(attr_name = 'external_conductance', attr_type = 'parameters', attr_value = {}, attr_unit = 'm2/day', attr_doc = '与额外边界交互的导水率，按照所连接的node_name设置')

def initialise(self):
    """初始化尺寸参数"""
    self.storage.volume = (self.head - self.z_bottom) * self.area * self.s # [m3]
    self.capacity = (self.z_surface - self.z_bottom) * self.area * self.s # [m3] #暂未启用
    
    # 初始化external_inflows
    self.external_inflows = {external_name: self.storage.generate_blank_waterparcel() for external_name in self.external_conductance.keys()}

def mass_balance(self):
    """计算质量守恒""" #在 delta_t 不太大的情况下，显式 Euler 的误差通常可接受，因为水头变化不会在一瞬间完成
    
    self.update_head() # 由于storage变动更新水头
    
    # external_fluxes
    # 计算与gw的交互
    for gw_name, gw_head in self.external_heads['gw'].items():
        delta_h = gw_head - self.head # [m]
        if delta_h < 0:
            external_flux = self.external_conductance[gw_name] * delta_h # [m3]
            self.external_outflows[gw_name] = self.storage.remove_proportion(abs(external_flux)) # [- -> +][WaterParcel] 注入对方
            self.external_inflow_demands[gw_name] = 0
        else: # 等待对方注入
            self.external_outflows[gw_name] = self.storage.generate_blank_waterparcel() # [- -> +][WaterParcel] 注入对方
            self.external_inflow_demands[gw_name] = 0
    # 计算下一步长的inflow_demand与outflows
    # river/lake/wetland = surface_water_bodies
    for external_name, (external_head, external_datum) in self.external_heads['surface_wb'].items():
        if external_head > self.head: # 渗漏
            delta_h = external_head - external_datum # [m]
            external_flux = self.external_conductance[external_name] * delta_h # [m3]
            self.external_inflow_demands[external_name] = external_flux # [m3] 只是一个需求，需要等待对方注入
            self.external_outflows[external_name] = self.storage.generate_blank_waterparcel()
        else: # 基流
            delta_h = self.head - external_head # [m]
            external_flux = self.external_conductance[external_name] * delta_h # [m3]
            self.external_inflow_demands[external_name] = 0
            self.external_outflows[external_name] = self.storage.remove_proportion(external_flux) # [- -> +][WaterParcel] 注入对方
    # pipe
    for external_name, external_head in self.external_heads['pipe'].items():
        delta_h = external_head - self.head # [m]
        external_flux = self.external_conductance[external_name] * delta_h # [m3]
        if delta_h > 0:
            self.external_inflow_demands[external_name] = external_flux # [m3] 只是一个需求，需要等待对方注入
            self.external_outflows[external_name] = self.storage.generate_blank_waterparcel()
        else:
            self.external_inflow_demands[external_name] = 0
            self.external_outflows[external_name] = self.storage.remove_proportion(abs(external_flux)) # [- -> +][WaterParcel] 注入对方

    # external_fluxes
    # 更新上一步长的influxes
    for external_name, external_inflow in self.external_inflows.items():
        self.storage.mix(external_inflow)
    
    # recharge
    for land_name, land_recharge in self.recharge.items():
        self.storage.mix(land_recharge) # [WaterParcel]可以直接mix
    # well
    for well_name, well_flux in self.well_fluxes.items():
        if well_flux > 0: # 注水
            well_flux_wp = self.storage.generate_blank_waterparcel()
            well_flux_wp.volume = well_flux
            self.storage.mix(well_flux_wp)
        else: # 抽水
            well_flux_up = self.storage.remove_proportion(abs(well_flux)) #!!! 暂未考虑抽干情况
    
def update_head(self):
    """更新head"""
    self.head = self.storage.volume / self.area / self.s + self.z_bottom # [m]

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [initialise])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [mass_balance])
statetemplate.add_behaviours(behaviour_type = 'auxiliary_behaviours', behaviours = [update_head])
statetemplate.set_behaviour_running_order(['mass_balance', 'state:storage'])
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')
GroundwaterTank = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(GroundwaterTank)
StateBuilder.clean_dynamic_module('GroundwaterTank')

################################
# 例1.2 GW_exhead
################################
statetemplate = StateTemplate(class_name='GroundwaterTank_ExHead', base_class='GroundwaterTank')
def update_head(self):
    """更新head"""
    self.storage.volume = (self.head - self.z_bottom) * self.s * self.area # [m3] head 保持不变

statetemplate.add_behaviours(behaviour_type = 'auxiliary_behaviours', behaviours = [update_head])
statetemplate.dep_manager.register('GroundwaterTank', 'lib.nodes.groundwatertank.groundwatertank', 'GroundwaterTank')
statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
GroundwaterTank_ExHead = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(GroundwaterTank_ExHead)
StateBuilder.clean_dynamic_module('GroundwaterTank_ExHead')
