# -*- coding: utf-8 -*-
"""
Unit tests for mfwsi.structure.composite_module module.
Validates dependency resolution, instantiation, and the core execution loop.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import patch

from mfwsi.structure.module import Module
from mfwsi.structure.composite_module import CompositeModule
from mfwsi.utils.deferred_expression import DeferredExpr


# =========================================================================
# Mock Classes
# =========================================================================

class MockLeafModule(Module):
    """A simple concrete sub-module for testing."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._attr_types['inputs'] = ['inflow']
        self._attr_types['outputs'] = ['outflow']
        
        self.inflow = kwargs.get('inflow', 0.0)
        self.outflow = kwargs.get('outflow', 0.0)
        self.multiplier = kwargs.get('multiplier', 1.0)
        self.executed = False

    def execute_calc(self):
        self.executed = True
        self.outflow = self.inflow * 2 * self.multiplier


# =========================================================================
# Fixtures
# =========================================================================

@pytest.fixture
def composite_mod():
    """Returns a fresh CompositeModule instance."""
    return CompositeModule(name="RootComposite", t=datetime(2000, 1, 1), delta_t=60)


# =========================================================================
# 1. Configuration & Instantiation Tests
# =========================================================================

def test_init_type_defaults(composite_mod):
    """Test injecting type defaults from class attribute and kwargs."""
    # Set as class attribute so __init__ can see it
    CompositeModule._template_type_defaults = {
        "MockLeafModule": {"param1": 10, "param2": 20}
    }
    
    try:
        new_mod = CompositeModule(
            name="Test", 
            type_defaults={"MockLeafModule": {"param2": 30, "param3": 40}}
        )
        
        assert new_mod._type_defaults["MockLeafModule"]["param1"] == 10
        assert new_mod._type_defaults["MockLeafModule"]["param2"] == 30 # Override
        assert new_mod._type_defaults["MockLeafModule"]["param3"] == 40
    finally:
        # Clean up class attribute to avoid leaking into other tests
        delattr(CompositeModule, '_template_type_defaults')


def test_create_module_instance(composite_mod):
    """Test creating a sub-module, applying defaults, and injecting the bulletin board."""
    config = {
        "init_config": {"inflow": 5.0, "multiplier": 3},
        "acquire_keys": {("Source", "outflow"): "inflow"}
    }
    
    with patch.object(composite_mod._comm_registry, 'register_acquire') as mock_register:
        instance = composite_mod._create_module_instance(
            module_name="TestChild",
            module_config=config,
            module_class=MockLeafModule
        )
        
        assert isinstance(instance, MockLeafModule)
        assert instance._name == "TestChild"
        assert instance.inflow == 5.0
        assert instance.multiplier == 3
        assert instance._bulletinboard is composite_mod._bulletinboard
        
        assert "TestChild" in composite_mod._defined_modules['static']
        assert composite_mod._module_index["TestChild"] == instance
        mock_register.assert_called_once_with("TestChild", {("Source", "outflow"): "inflow"})


# =========================================================================
# 2. Dependency Resolution Tests
# =========================================================================

def test_auto_resolve_topological_order(composite_mod):
    """Test that modules are instantiated in the correct order based on DeferredExpr."""
    composite_mod._pending_module_configs = {
        "ModuleA": {
            "_class": MockLeafModule,
            "init_config": {"inflow": 10.0}
        },
        "ModuleB": {
            "_class": MockLeafModule,
            "init_config": {
                "inflow": DeferredExpr("{ModuleA.outflow}", variables={"ModuleA.outflow"})
            }
        }
    }
    
    def mock_create_instance(name, config, **kwargs):
        # Extract module_class from config dict since _auto_resolve doesn't pass it as kwarg
        module_class = config.get('_class', MockLeafModule)
        instance = module_class(name=name, **config.get('init_config', {}))
        instance.outflow = 20.0  # Dummy computed value
        setattr(composite_mod, name, instance)
        composite_mod._module_index[name] = instance
        composite_mod._defined_modules['static'].append(name)
        return instance

    with patch.object(composite_mod, '_create_module_instance', side_effect=mock_create_instance) as mock_create:
        composite_mod._auto_resolve()
        
        calls = [call.args[0] for call in mock_create.call_args_list]
        assert calls.index("ModuleA") < calls.index("ModuleB")
        assert composite_mod._module_index["ModuleB"].inflow == 20.0


# =========================================================================
# 3. Execution Loop Tests
# =========================================================================

def test_run_behaviours_orchestration(composite_mod):
    """Test the main execution loop with data routing and time advancement."""
    source_mod = composite_mod._create_module_instance("Source", {"init_config": {"outflow": 100.0}}, MockLeafModule)
    sink_mod = composite_mod._create_module_instance("Sink", {"init_config": {"inflow": 0.0}}, MockLeafModule)
    
    source_mod.execute_calc = lambda: None 
    sink_mod.execute_calc = lambda: setattr(sink_mod, 'outflow', sink_mod.inflow + 10)
    
    source_mod._behaviours = {'running_behaviours': ['execute_calc']}
    source_mod._behaviour_running_order = ['execute_calc']
    
    sink_mod._behaviours = {'running_behaviours': ['execute_calc']}
    sink_mod._behaviour_running_order = ['execute_calc']

    composite_mod._comm_registry.register_acquire("Sink", {("Source", "outflow"): "inflow"})
    
    composite_mod._behaviour_running_order = [
        "Source:run_behaviours",
        "Sink:run_behaviours"
    ]

    with patch.object(composite_mod, '_validate_behaviour_running_order'):
        composite_mod.run_behaviours()
        
        assert sink_mod.inflow == 100.0
        assert sink_mod.outflow == 110.0
        
        expected_time = datetime(2000, 1, 1) + timedelta(seconds=60)
        assert source_mod.t == expected_time
        assert sink_mod.t == expected_time


# =========================================================================
# 4. Validation Tests
# =========================================================================

def test_validate_running_order_undefined_module(composite_mod):
    """Test that referencing an undefined module in the running order raises ValueError."""
    composite_mod._create_module_instance("DefinedMod", {}, MockLeafModule)
    composite_mod._behaviour_running_order = ["UndefinedMod:run_behaviours"]
    
    with pytest.raises(ValueError, match="Running order contains undefined modules"):
        composite_mod._validate_behaviour_running_order()


def test_validate_running_order_direct_call_forbidden(composite_mod):
    """Test that calling run_behaviours directly in a composite behaviour raises ValueError."""
    def bad_behaviour(self):
        self.run_behaviours()
        
    composite_mod.bad_behaviour = bad_behaviour.__get__(composite_mod)
    composite_mod._behaviour_running_order = ["bad_behaviour"]
    
    with pytest.raises(ValueError, match="directly calls 'run_behaviours\\(\\)'"):
        composite_mod._validate_behaviour_running_order()


# =========================================================================
# 5. Dynamic Module Loading Tests
# =========================================================================

def test_resolve_dynamic_modules(composite_mod):
    """Test dynamic module family instantiation."""
    composite_mod._dynamic_configs = {
        "dynamic_list": {
            "family": "mock_family",
            "default_items": ["ClassA", "ClassB"],
            "items": [{"_class": "ClassB", "name": "CustomB"}]
        }
    }
    
    with patch("mfwsi.structure.composite_module.scan_module_family") as mock_scan:
        mock_scan.return_value = {"ClassA": MockLeafModule, "ClassB": MockLeafModule}
        
        composite_mod._resolve_dynamic_modules()
        
        assert len(composite_mod.dynamic_list) == 2
        assert composite_mod.dynamic_list[0]._name == "dynamic_list_0"
        assert composite_mod.dynamic_list[1]._name == "CustomB"
        assert "dynamic_list" in composite_mod._defined_modules['dynamic']