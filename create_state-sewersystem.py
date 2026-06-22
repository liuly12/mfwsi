# -*- coding: utf-8 -*-
"""
Created on Tue May 19 16:04:15 2026

@author: leyan
"""

# %%
################################
# 例1.4 Data
################################
from core.templates import StateTemplate
from core.factory import StateBuilder
################################
# 例1.X SewerSystem（概念性排水系统）
################################
statetemplate = StateTemplate(class_name='SewerSystem', base_class='ContainerState')

# ===== 状态 =====
statetemplate.add_attr(attr_name='storage', attr_type='states',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='管网系统当前蓄水量（管段+检查井调蓄总和）')

# ===== 输入 =====
statetemplate.add_attr(attr_name='stormwater_inflow', attr_type='inputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='接收的地表径流（来自 ImperviousLand/PerviousLand）')
statetemplate.add_attr(attr_name='sanitary_inflow', attr_type='inputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='生活污水基流输入（合流制时使用，分流制时为0）')

# ===== 参数 =====
statetemplate.add_attr(attr_name='total_storage_capacity', attr_type='parameters',
                       attr_value=1000.0, attr_unit='m³',
                       attr_doc='管网系统总调蓄容积（管段容积+检查井容积+调节池）')
statetemplate.add_attr(attr_name='max_outflow_rate', attr_type='parameters',
                       attr_value=43200, attr_unit='m³/day',
                       attr_doc='下游最大排放/处理能力（污水处理厂处理上限 或 排河口过流能力）')
statetemplate.add_attr(attr_name='leakage_fraction', attr_type='parameters',
                       attr_value=0.0, attr_unit='(0~1)',
                       attr_doc='管网渗漏占当前蓄水量的比例（0=完全密封，0.05~0.15=老旧管网）')

# ===== 输出 =====
statetemplate.add_attr(attr_name='outflow', attr_type='outputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='排向污水处理厂/下游河道的水量')
statetemplate.add_attr(attr_name='cso_overflow', attr_type='outputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='合流制溢流/雨水溢流（超载时直接排河）')
statetemplate.add_attr(attr_name='leakage_to_groundwater', attr_type='outputs',
                       attr_value={'_class': 'WaterParcel', 'init_config': {}},
                       attr_unit='m³', attr_doc='管网渗漏损失（可汇入地下水模块）')

def sewer_water_balance(self):
    """
    概念性排水系统水量平衡
    逻辑：接收入流 → 管网蒸发 → 蓄满/出流/溢流 → 管网渗漏

    物理过程链：
    1. 汇入 → 地表径流和污水混合进入管网
    2. 蒸发 → 明渠/检查井暴露水面的少量蒸发
    3. 出流 → 受下游处理/排放能力限制的有序排出
    4. 溢流 → 超出总调蓄容积的水溢流至河道
    5. 渗漏 → 管壁破损导致的水量损失到地下水
    """
    # ===== 1. 总入流 = 地表径流 + 生活污水 =====
    self.storage.mix(self.stormwater_inflow)
    self.storage.mix(self.sanitary_inflow)

    # ===== 2. 受控出流（受下游处理能力限制） =====
    potential_outflow = min(
        self.max_outflow_rate,   # 下游处理能力上限
        self.storage.volume                  # 实际可出流的水量
    )
    self.outflow = self.storage.remove_proportion(potential_outflow)

    # ===== 3. 溢流判断（蒸发和出流后仍超出调蓄容积） =====
    self.cso_overflow.empty()
    if self.storage.volume > self.total_storage_capacity:
        excess = self.storage.volume - self.total_storage_capacity
        self.cso_overflow = self.storage.remove_proportion(excess)

    # ===== 4. 管网渗漏（与当前蓄水量成正比）=====
    leakage_vol = self.storage.volume * self.leakage_fraction
    self.leakage_to_groundwater = self.storage.remove_proportion(leakage_vol)

statetemplate.add_behaviours(behaviour_type='run_behaviours',
                              behaviours=[sewer_water_balance])

statetemplate.dep_manager.register('WaterParcel', 'lib.nodes.waterparcel', 'WaterParcel')
statetemplate.dep_manager.register('ContainerState', 'core.state', 'ContainerState')

SewerSystem = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(SewerSystem)
StateBuilder.clean_dynamic_module('SewerSystem')
