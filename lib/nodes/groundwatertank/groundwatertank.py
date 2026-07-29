import core.utilities as utilities
import core.constants as constants
from lib.nodes.waterparcel import WaterParcel as WaterParcel
from core.state import ContainerState as ContainerState

class GroundwaterTank(ContainerState):
    """动态生成的节点类"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if "behaviour_running_order" not in kwargs:
            self._behaviour_running_order = ['mass_balance', 'state:storage']

        # 初始化属性分类容器
        self._attr_types.setdefault("inputs", []).extend([attr for attr in ['recharge', 'well_fluxes', 'external_heads', 'external_inflows'] if attr not in self._attr_types["inputs"]])
        self._attr_types.setdefault("outputs", []).extend([attr for attr in ['external_inflow_demands', 'external_outflows'] if attr not in self._attr_types["outputs"]])
        self._attr_types.setdefault("states", []).extend([attr for attr in ['storage', 'head'] if attr not in self._attr_types["states"]])
        self._attr_types.setdefault("parameters", []).extend([attr for attr in ['capacity', 'z_surface', 'z_bottom', 'area', 's', 'external_conductance'] if attr not in self._attr_types["parameters"]])

        # NEW INPUTS ATTRIBUTES
        self.recharge = kwargs.get("recharge", {})

        # - - 地上入渗，按照所连接的land_name设置，list of WaterParcel
        self.well_fluxes = kwargs.get("well_fluxes", {})

        # - - 井抽水/注入，按照所连接的well_name设置，list of volume
        self.external_heads = kwargs.get("external_heads", {'gw': {}, 'surface_wb': {}, 'pipe': {}})

        # - - 与额外边界交互的水头，按照所连接的node_name设置，区分是river/pipe与gw等
        self.external_inflows = kwargs.get("external_inflows", {})

        # - - 与额外边界交互的入流通量,，按照所连接的node_name设置，+表示流出gw，-表示流入gw
        # NEW OUTPUTS ATTRIBUTES
        self.external_inflow_demands = kwargs.get("external_inflow_demands", {})

        # - - 与额外边界交互的入流通量,，按照所连接的node_name设置，+表示流出gw，-表示流入gw
        self.external_outflows = kwargs.get("external_outflows", {})

        # - - 与额外边界交互的出流通量,，按照所连接的node_name设置，+表示流出gw，-表示流入gw
        # NEW STATES ATTRIBUTES
        _cfg_storage = {'_class': 'WaterParcel', 'init_config': {}}
        _ovr_storage = kwargs.get("storage", {})
        if isinstance(_ovr_storage, dict):
            _cfg_storage["init_config"] = utilities.recursive_override_dicts(
                _cfg_storage["init_config"],
                _ovr_storage
            )
        self._pending_state_configs["storage"] = _cfg_storage
        self._defined_states["static"].append("storage")
        setattr(self, "storage", None)

        # - - 存储
        self.head = kwargs.get("head", 0)

        # m(above sea level) - 水头
        # NEW PARAMETERS ATTRIBUTES
        self.capacity = kwargs.get("capacity", 1000000000.0)

        # m3 - 容积
        self.z_surface = kwargs.get("z_surface", 100)

        # m(above sea level) - 地表平均高程
        self.z_bottom = kwargs.get("z_bottom", 0)

        # m(above sea level) - 含水层底部平均高程
        self.area = kwargs.get("area", 100)

        # m2 - 面积
        self.s = kwargs.get("s", 0.01)

        # m3 - 储水系数，对应于非承压层sy与承压层ss
        self.external_conductance = kwargs.get("external_conductance", {})

        # m2/day - 与额外边界交互的导水率，按照所连接的node_name设置
        # 初始化方法分类容器
        # 合并父类方法与新配置方法列表
        self._behaviours["initialise_behaviours"].extend([behaviour_name for behaviour_name in ['initialise'] if behaviour_name not in self._behaviours["initialise_behaviours"]])
        self._behaviours["run_behaviours"].extend([behaviour_name for behaviour_name in ['mass_balance'] if behaviour_name not in self._behaviours["run_behaviours"]])
        self._behaviours["auxiliary_behaviours"].extend([behaviour_name for behaviour_name in ['update_head'] if behaviour_name not in self._behaviours["auxiliary_behaviours"]])
        # ===== 自动解析所有延迟依赖和动态组件 =====
        self._auto_resolve()

        # 执行初始化行为
        self.initialise()

    # ----------------- NEW INITIALISE_BEHAVIOURS 方法
    def initialise(self):
        """初始化尺寸参数"""
        self.storage.volume = (self.head - self.z_bottom) * self.area * self.s # [m3]
        self.capacity = (self.z_surface - self.z_bottom) * self.area * self.s # [m3]
        
        # 初始化external_inflows
        self.external_inflows = {external_name: self.storage.generate_blank_waterparcel() for external_name in self.external_conductance.keys()}
    
    # ----------------- NEW RUN_BEHAVIOURS 方法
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
    
    # ----------------- NEW AUXILIARY_BEHAVIOURS 方法
    def update_head(self):
        """更新head"""
        self.head = self.storage.volume / self.area / self.s + self.z_bottom # [m]
    