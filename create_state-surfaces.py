# -*- coding: utf-8 -*-
"""
Created on Mon May 18 19:03:40 2026

@author: leyan
"""

# %%
from core.templates import StateTemplate
from core.factory import StateBuilder
################################
# 例1.1 vegetation
################################
# Vegetation 类
statetemplate = StateTemplate(class_name='Vegetation', base_class='State')
statetemplate.add_attr(attr_name = 'rooting_depth', attr_type = 'parameters', attr_value = 1, attr_unit = 'm', attr_doc = '根系长度')
statetemplate.add_attr(attr_name = 'et_depletion_factor', attr_type = 'parameters', attr_value = 1, attr_unit = 'm', attr_doc = '水分胁迫系数，即土壤水低于百分比时使植物降低蒸发')

statetemplate.add_attr(attr_name = 'crop_stage_days', attr_type = 'parameters', attr_value = {'initial': (0, 30), 'development': (31, 180), 'mature': (181, 210), 'harvest': (211, 240)}, attr_unit = 'day', attr_doc = '作物生长日历')
statetemplate.add_attr(attr_name = 'max_crop_factors_per_stage', attr_type = 'parameters', attr_value = {'initial': 0.2, 'development': 0.8, 'mature': 1.15}, attr_unit = '-', attr_doc = '每生长阶段最大作物系数')
statetemplate.add_attr(attr_name = 'crop_factor_bare_soil', attr_type = 'parameters', attr_value = 0.15, attr_unit = '-', attr_doc = '裸露地表作物系数')
statetemplate.add_attr(attr_name = 'max_crop_cover_per_stage', attr_type = 'parameters', attr_value = {'initial': 0.09, 'development': 0.9, 'mature': 0.9}, attr_unit = '-', attr_doc = '每生长阶段最大作物覆盖')
statetemplate.add_attr(attr_name = 'max_ground_cover_per_stage', attr_type = 'parameters', attr_value = {'initial': 0.03, 'development': 0.3, 'mature': 0.3}, attr_unit = '-', attr_doc = '每生长阶段最大地面覆盖')

statetemplate.add_attr(attr_name = 'current_stage_timeseries', attr_type='parameters', attr_value=[], attr_unit='-', attr_doc='全年生长阶段序列')
statetemplate.add_attr(attr_name = 'crop_factor_timeseries', attr_type = 'parameters', attr_value = [], attr_unit = '-', attr_doc = '全年作物系数序列')
statetemplate.add_attr(attr_name = 'crop_cover_timeseries', attr_type = 'parameters', attr_value = [], attr_unit = '-', attr_doc = '全年作物覆盖序列')
statetemplate.add_attr(attr_name = 'ground_cover_timeseries', attr_type = 'parameters', attr_value = [], attr_unit = '-', attr_doc = '全年土地覆盖序列')

statetemplate.add_attr(attr_name = 'current_stage', attr_type='states', attr_value='fallow', attr_unit='-', attr_doc='当天所处的生长阶段，fallow表示休耕期')
statetemplate.add_attr(attr_name = 'crop_factor', attr_type = 'states', attr_value = 1, attr_unit = '-', attr_doc = '作物蒸发系数')
statetemplate.add_attr(attr_name = 'crop_cover', attr_type = 'states', attr_value = 0, attr_unit = '-', attr_doc = '作物生长状态')
statetemplate.add_attr(attr_name = 'ground_cover', attr_type = 'states', attr_value = 0, attr_unit = '-', attr_doc = '作物生长覆盖土壤状态')

def validate_config(self):
    """检查参数有效性：涵盖原 unified_crop_calendar 中的所有校验"""
    required_stages = ['initial', 'development', 'mature', 'harvest']
    total_days = 367

    # ========== 1. 阶段存在性与范围校验 ==========
    for stage in required_stages:
        if stage not in self.crop_stage_days:
            raise ValueError(
                f"Vegetation {self._name}初始化失败：crop_stage_days 缺少阶段: {stage}"
            )
        days = self.crop_stage_days[stage]
        if not (isinstance(days, tuple) and len(days) == 2):
            raise ValueError(
                f"Vegetation {self._name}初始化失败：crop_stage_days['{stage}'] "
                f"必须为 (start, end) 二元组"
            )
        start, end = days
        if start < 0 or end > 366:
            raise ValueError(
                f"Vegetation {self._name}初始化失败：crop_stage_days['{stage}'] 的 "
                f"start={start}, end={end} 超出合法范围 [0, 366]"
            )

    # ========== 2. 阶段连续性校验（检查四个阶段的三个衔接） ==========
    for i in range(len(required_stages) - 1):
        curr_end = self.crop_stage_days[required_stages[i]][-1]
        next_start = self.crop_stage_days[required_stages[i + 1]][0]
    
        # 正常衔接：前一天结束，下一天开始
        if curr_end + 1 == next_start:
            continue
        # 环形衔接：年末 (366) → 年初 (0)，适用于跨年阶段
        if curr_end == 366 and next_start == 0:
            continue
    
        raise ValueError(
            f"Vegetation {self._name}初始化失败：阶段 '{required_stages[i]}' 的结束日 ({curr_end}) "
            f"与阶段 '{required_stages[i+1]}' 的开始日 ({next_start}) 不连续。"
            f"要求前一阶段结束日+1 等于下一阶段开始日，或跨年时从 366 连接至 0。"
        )
    
    # ========== 3. 四阶段内部重叠检查（不要求覆盖全年） ==========
    coverage = [False] * 367
    
    for stage in required_stages:
        start, end = self.crop_stage_days[stage]
        
        if start <= end:
            day_range = range(start, end + 1)
        else:
            # 跨年：从 start 到年底，再从年初到 end
            day_range = list(range(start, 367)) + list(range(0, end + 1))
        
        for day in day_range:
            if coverage[day]:
                raise ValueError(
                    f"Vegetation {self._name}初始化失败：生长阶段 '{stage}' 的第{day}天与其他阶段重叠。"
                )
            coverage[day] = True
    
    # 注意：此处不再检查 uncovered_days，允许 fallow 期存在

    # ========== 4. 其他参数校验（按需扩展） ==========
    # 检查max_crop_factors_per_stage必须包含所有阶段（除harvest外）
    for stage in ['initial', 'development', 'mature']:
        if stage not in self.max_crop_factors_per_stage:
            raise ValueError(f"Vegetation {self._name}初始化失败：max_crop_factors_per_stage 缺少阶段: {stage}")
        if not (0 <= self.max_crop_factors_per_stage[stage] <= 2.0):
            raise ValueError(
                f"Vegetation {self._name}初始化失败：max_crop_factors_per_stage['{stage}'] = "
                f"{self.max_crop_factors_per_stage[stage]}，应在 [0, 2.0] 范围内"
            )

    # 检查max_crop_cover_per_stage
    for stage in ['initial', 'development', 'mature']:
        if stage not in self.max_crop_cover_per_stage:
            raise ValueError(f"Vegetation {self._name}初始化失败：max_crop_cover_per_stage 缺少阶段: {stage}")
        if not (0 <= self.max_crop_cover_per_stage[stage] <= 1.0):
            raise ValueError(
                f"Vegetation {self._name}初始化失败：max_crop_cover_per_stage['{stage}'] = "
                f"{self.max_crop_cover_per_stage[stage]}，应在 [0, 1.0] 范围内"
            )

    # 检查max_ground_cover_per_stage
    for stage in ['initial', 'development', 'mature']:
        if stage not in self.max_ground_cover_per_stage:
            raise ValueError(f"Vegetation {self._name}初始化失败：max_ground_cover_per_stage 缺少阶段: {stage}")
        if not (0 <= self.max_ground_cover_per_stage[stage] <= 1.0):
            raise ValueError(
                f"Vegetation {self._name}初始化失败：max_ground_cover_per_stage['{stage}'] = "
                f"{self.max_ground_cover_per_stage[stage]}，应在 [0, 1.0] 范围内"
            )

    # 检查rooting_depth
    if self.rooting_depth <= 0:
        raise ValueError(
            f"Vegetation {self._name}初始化失败：rooting_depth = {self.rooting_depth}，必须大于 0"
        )

def calculate_vegetation_lifecycle(self):
    """
    根据统一生长日历和各阶段最大参数，生成每天的实际作物系数、作物覆盖和地面覆盖时间序列。
    支持跨年阶段定义（如 harvest: (340, 30)）。

    插值规则（保证阶段间连续）：
    - initial：      从 bare_soil 到 max[initial]
    - development：  从 max[initial] 到 max[development]
    - mature：       从 max[development] 到 max[mature]
    - harvest：      从 max[mature] 到 bare_soil（progress 从0到1）
    - fallow 日：    三个值均为裸土状态
    """
    total_days = 367
    cs_timeseries = [''] * total_days
    cf_timeseries = [0.0] * total_days
    cc_timeseries = [0.0] * total_days
    gc_timeseries = [0.0] * total_days

    # 定义各阶段的起止值映射
    cf_start_end = {
        'initial':      (self.crop_factor_bare_soil, self.max_crop_factors_per_stage['initial']),
        'development':  (self.max_crop_factors_per_stage['initial'], self.max_crop_factors_per_stage['development']),
        'mature':       (self.max_crop_factors_per_stage['development'], self.max_crop_factors_per_stage['mature']),
        'harvest':       (self.max_crop_factors_per_stage['mature'], self.crop_factor_bare_soil),
    }
    cc_start_end = {
        'initial':      (0.0, self.max_crop_cover_per_stage['initial']),
        'development':  (self.max_crop_cover_per_stage['initial'], self.max_crop_cover_per_stage['development']),
        'mature':       (self.max_crop_cover_per_stage['development'], self.max_crop_cover_per_stage['mature']),
        'harvest':       (self.max_crop_cover_per_stage['mature'], 0.0),
    }
    gc_start_end = {
        'initial':      (0.0, self.max_ground_cover_per_stage['initial']),
        'development':  (self.max_ground_cover_per_stage['initial'], self.max_ground_cover_per_stage['development']),
        'mature':       (self.max_ground_cover_per_stage['development'], self.max_ground_cover_per_stage['mature']),
        'harvest':       (self.max_ground_cover_per_stage['mature'], 0.0),
    }

    stages_growing = ['initial', 'development', 'mature', 'harvest']

    # ---------- 辅助函数：判断某天是否属于某个阶段并返回 0~1 的 progress ----------
    def _get_stage_progress(day, start, end):
        """返回 (是否属于该阶段, progress值 0~1)。跨年阶段 (start > end) 统一映射到 [0,1]。"""
        if start <= end:
            # 非跨年阶段
            if start <= day <= end:
                if end == start:
                    return True, 1.0
                return True, (day - start) / (end - start)
            return False, None
        else:
            # 跨年阶段：从 start 到年底 (366)，再从年初 (0) 到 end
            n_days = total_days - start + end + 1  # 阶段总天数
            if day >= start:
                return True, (day - start) / (n_days - 1)
            elif day <= end:
                return True, (total_days - start + day) / (n_days - 1)
            return False, None

    for day in range(total_days):
        active_stage = None
        progress = None

        # 顺序查找当天所属阶段
        for stage in stages_growing:
            start, end = self.crop_stage_days[stage]
            belongs, prog = _get_stage_progress(day, start, end)
            if belongs:
                active_stage = stage
                progress = prog
                break

        if active_stage is None:
            # 非生长季：裸土状态
            cs_timeseries[day] = 'fallow'
            cf_timeseries[day] = self.crop_factor_bare_soil
            cc_timeseries[day] = 0.0
            gc_timeseries[day] = 0.0
        else:
            stage = active_stage
            cs_timeseries[day] = stage

            # 线性插值：val = start + (end - start) * progress
            cf_start, cf_end = cf_start_end[stage]
            cf_timeseries[day] = cf_start + (cf_end - cf_start) * progress

            cc_start, cc_end = cc_start_end[stage]
            cc_timeseries[day] = cc_start + (cc_end - cc_start) * progress

            gc_start, gc_end = gc_start_end[stage]
            gc_timeseries[day] = gc_start + (gc_end - gc_start) * progress

    self.current_stage_timeseries = cs_timeseries
    self.crop_factor_timeseries = cf_timeseries
    self.crop_cover_timeseries = cc_timeseries
    self.ground_cover_timeseries = gc_timeseries

def obtain_vegetation_status(self):
    """
    根据当前日期 self.t 从时间序列中读取对应的植被状态，
    更新 crop_factor、crop_cover、ground_cover 三个状态变量。
    """
    # 确保 t 是整数且在有效范围内
    day_of_year = self.t.timetuple().tm_yday   # 返回 1~366（闰年366，平年365）
    day = day_of_year - 1                       # 转为 0-based 索引，对齐时间序列的 0~365
    self.current_stage = self.current_stage_timeseries[day]
    self.crop_factor = self.crop_factor_timeseries[day]
    self.crop_cover = self.crop_cover_timeseries[day]
    self.ground_cover = self.ground_cover_timeseries[day]

statetemplate.add_behaviours(behaviour_type = 'initialise_behaviours', behaviours = [validate_config, calculate_vegetation_lifecycle])
statetemplate.add_behaviours(behaviour_type = 'run_behaviours', behaviours = [obtain_vegetation_status])
Vegetation = StateBuilder.create_state_class(statetemplate)
StateBuilder.generate_class_code(Vegetation)

#################################### test
from lib.nodes.vegetation import Vegetation
# # 不跨年
# config = {# --- 根系 ---
#           'rooting_depth' : 1.2,   # 大豆根系约 1.2 m

#           # --- 生长日历（日序：0~366，对应 1月1日~12月31日）---
#           # 播种 ~ 出苗 ~ 分枝 ~ 开花结荚 ~ 鼓粒成熟 ~ 收获
#           'crop_stage_days' : {
#                               'initial':      (121, 140),   # 5/1 ~ 5/20，出苗期，约20天
#                               'development':  (141, 228),   # 5/21 ~ 8/16，分枝~鼓粒，约88天
#                               'mature':       (229, 258),   # 8/17 ~ 9/15，成熟期，约30天
#                               'harvest':       (259, 259),   # 9/16，收获（1天迅速完成）
#                               },

#           # --- 各阶段最大作物系数（基于 FAO-56）---
#           'max_crop_factors_per_stage' : {
#                               'initial':      0.40,    # 出苗期，地表覆盖低
#                               'development':  1.15,    # 盛花期~鼓粒，叶面积最大
#                               'mature':       0.50,    # 成熟期，叶片衰老
#                               },

#           # --- 各阶段最大作物覆盖 ---
#           'max_crop_cover_per_stage' : {
#                               'initial':      0.10,    # 出苗期覆盖度约10%
#                               'development':  0.90,    # 最大覆盖度约90%
#                               'mature':       0.70,    # 成熟期覆盖度下降
#                               },

#           # --- 各阶段最大地面覆盖（残茬+落叶）---
#           'max_ground_cover_per_stage' : {
#                               'initial':      0.05,    # 初期地面覆盖稀少
#                               'development':  0.30,    # 生长期有一定凋落物
#                               'mature':       0.60,    # 成熟期落叶增加地面覆盖
#                               },

#           # --- 裸露地表作物系数 ---
#           'crop_factor_bare_soil' : 0.15,
#           }
# 跨年
config = {
        # --- 根系 ---
        'rooting_depth': 1.5,       # 冬小麦根系可达 1.5 m
    
        # --- 生长日历（日序：0~366，1月1日 ~ 12月31日）---
        # 10月初播种，次年5月底收获，生长季跨越年末
        'crop_stage_days': {
            'initial':      (274, 303),    # 10/1 ~ 10/30，出苗期，30天
            'development':  (304, 66),    # 10/31 ~ 12/31，分蘖越冬，63天
            'mature':       (  67, 119),    # 1/1 ~ 4/29，返青拔节抽穗，120天
            'harvest':       (120, 147),    # 4/30 ~ 5/27，成熟收获，28天
        },
    
        # --- 各阶段最大作物系数 ---
        'max_crop_factors_per_stage': {
            'initial':      0.40,          # 出苗期，覆盖度低
            'development':  0.70,          # 越冬期，生长缓慢，系数中等
            'mature':       1.15,          # 抽穗开花，叶面积最大
        },
    
        # --- 各阶段最大作物覆盖 ---
        'max_crop_cover_per_stage': {
            'initial':      0.10,          # 刚出苗，覆盖约10%
            'development':  0.50,          # 分蘖期覆盖增加
            'mature':       0.90,          # 抽穗期封垄，覆盖最大
        },
    
        # --- 各阶段最大地面覆盖 ---
        'max_ground_cover_per_stage': {
            'initial':      0.05,
            'development':  0.20,
            'mature':       0.40,          # 后期残茬落叶增多
        },
    
        # --- 裸露地表作物系数 ---
        'crop_factor_bare_soil': 0.15,
    }

vegetation = Vegetation(**config)

import matplotlib.pyplot as plt
plt.plot(vegetation.crop_factor_timeseries)
plt.plot(vegetation.crop_cover_timeseries)
plt.plot(vegetation.ground_cover_timeseries)

