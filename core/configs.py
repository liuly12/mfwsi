# -*- coding: utf-8 -*-
"""
Created on Sat Jan 10 15:15:32 2026

@author: leyan
"""

state_config

save_config
    def add_save_config(self, save_config: Dict[str, tuple]):
        """
        添加保存配置，验证并初始化保存设置
        参数:
            save_config: 字典格式 {属性名: (开始时间, 结束时间, 保存间隔)}
        """
        # 验证输入类型
        if not isinstance(save_config, dict):
            raise TypeError("save_config 必须是字典类型")
        
        # 检查每个配置项
        for attr_name, save_setting in save_config.items():
            # 0. 验证保存配置中的属性是否存在 - 这个会在nodebuilder里面验证
            for attr_name in self.save_config.keys():
                # 检查属性是否存在于状态配置中
                if not hasattr(self.state_config.attrs, attr_name):
                    try:
                        # 尝试获取属性以验证存在性
                        getattr(self.state_config.attrs, attr_name)
                    except AttributeError:
                        raise ValueError(
                            f"保存配置中的属性 '{attr_name}' "
                            f"不存在于状态配置中"
                        )
            # 1. 检查元组格式和长度
            if not isinstance(save_setting, tuple) or len(save_setting) != 3:
                raise ValueError(f"保存配置 '{attr_name}' 必须是三元组 (开始时间, 结束时间, 保存间隔)")
            
            save_start_time, save_end_time, save_n_t = save_setting
            
            # 2. 检查时间范围有效性
            if save_start_time >= save_end_time:
                raise ValueError(f"属性 '{attr_name}' 的开始时间{save_start_time}必须小于结束时间{save_end_time}")
            
            # 3. 检查保存间隔有效性
            if not isinstance(save_n_t, int) or save_n_t <= 0:
                raise ValueError(f"属性 '{attr_name}' 的保存间隔{save_n_t}必须是正整数")
        
        # 合并配置
        for attr_name, save_setting in save_config.items():
            if attr_name in self.setting:
                print(f"警告：属性 '{attr_name}' 的保存配置将被覆盖")
            self.save_config[attr_name] = save_setting


    def remove_save_config(self, attr_names: list):
        """移除保存配置"""
        if hasattr(self, '_save_config'):
            for attr_name in attr_names:
                if attr_name in self._save_config:
                    del self._save_config[attr_name]
                    del self._results[attr_name]
    
    def remove_save_config(self, attr_names: List[str]):
        """移除指定属性的保存配置"""
        removed = []
        for attr_name in attr_names:
            if attr_name in self.save_config:
                removed.append(attr_name)
                del self.save_config[attr_name]
        if removed:
            print(f"已移除属性保存配置: {', '.join(removed)}")
        else:
            print("未找到匹配的保存配置")