# Auto-generated behaviors file
# User-defined functions extracted from template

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

def mass_balance(self):
    """
    水箱质量平衡计算
    完整处理水量、质量、浓度的同步更新，确保物质守恒
    """
    self.storage.mix(self.inflow)
    
    outflow_volume = self.storage.volume / self.residence_time
    self.outflow = self.storage.remove_proportion(outflow_volume)

