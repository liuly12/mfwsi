import core.utilities as utilities
import core.constants as constants
from core.state import State as State

class Vegetation(State):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # 初始化属性分类容器
        self._attr_types.setdefault("states", []).extend([attr for attr in ['current_stage', 'crop_factor', 'crop_cover', 'ground_cover'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['rooting_depth', 'et_depletion_factor', 'crop_stage_days', 'max_crop_factors_per_stage', 'crop_factor_bare_soil', 'max_crop_cover_per_stage', 'max_ground_cover_per_stage', 'current_stage_timeseries', 'crop_factor_timeseries', 'crop_cover_timeseries', 'ground_cover_timeseries'] if attr not in self._attr_types["parameters"]])

        # NEW STATES ATTRIBUTES
        self.current_stage = kwargs.get("current_stage", 'fallow')

        # - - 当天所处的生长阶段，fallow表示休耕期
        self.crop_factor = kwargs.get("crop_factor", 1)

        # - - 作物蒸发系数
        self.crop_cover = kwargs.get("crop_cover", 0)

        # - - 作物生长状态
        self.ground_cover = kwargs.get("ground_cover", 0)

        # - - 作物生长覆盖土壤状态
        # NEW PARAMETERS ATTRIBUTES
        self.rooting_depth = kwargs.get("rooting_depth", 1)

        # m - 根系长度
        self.et_depletion_factor = kwargs.get("et_depletion_factor", 1)

        # m - 水分胁迫系数，即土壤水低于百分比时使植物降低蒸发
        self.crop_stage_days = kwargs.get("crop_stage_days", {'initial': (0, 30), 'development': (31, 180), 'mature': (181, 210), 'harvest': (211, 240)})

        # day - 作物生长日历
        self.max_crop_factors_per_stage = kwargs.get("max_crop_factors_per_stage", {'initial': 0.2, 'development': 0.8, 'mature': 1.15})

        # - - 每生长阶段最大作物系数
        self.crop_factor_bare_soil = kwargs.get("crop_factor_bare_soil", 0.15)

        # - - 裸露地表作物系数
        self.max_crop_cover_per_stage = kwargs.get("max_crop_cover_per_stage", {'initial': 0.09, 'development': 0.9, 'mature': 0.9})

        # - - 每生长阶段最大作物覆盖
        self.max_ground_cover_per_stage = kwargs.get("max_ground_cover_per_stage", {'initial': 0.03, 'development': 0.3, 'mature': 0.3})

        # - - 每生长阶段最大地面覆盖
        self.current_stage_timeseries = kwargs.get("current_stage_timeseries", [])

        # - - 全年生长阶段序列
        self.crop_factor_timeseries = kwargs.get("crop_factor_timeseries", [])

        # - - 全年作物系数序列
        self.crop_cover_timeseries = kwargs.get("crop_cover_timeseries", [])

        # - - 全年作物覆盖序列
        self.ground_cover_timeseries = kwargs.get("ground_cover_timeseries", [])

        # - - 全年土地覆盖序列
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['validate_config', 'calculate_vegetation_lifecycle'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['obtain_vegetation_status'] if behaviour_name not in self._behaviours["run_behaviours"]])
        # 执行初始化行为
        self.validate_config()
        self.calculate_vegetation_lifecycle()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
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
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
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
    