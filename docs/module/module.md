# Modules

> A module describes a subsystem's internal dynamics. You write it, the framework wraps it.

## Anatomy of a module

Every module has **attributes** (state variables, parameters, inputs and outputs) and **behaviours**
(functions that describe subsystem internal dynamics).

### Four kinds of attributes

| Type | Definition | Accessible from outside | Example |
| --- | --- | --- | --- |
| `state_vars` | Describe the module's current status. | No | `storage`, `_engine`, `_step_count` |
| `parameters` | Internal configuration and driver data facilitating internal computation. | No | `residence_time`, `area`, `_mf6_lib_path` |
| `inputs` | Boundary conditions supplied by external modules or actively enquired from them. | Yes | `inflow`, `rainfall` |
| `outputs` | Computed results ready for influencing other modules. | Yes | `outflow`, `total_outflow_volume` |

**Design Constraint**: `state_vars` and `parameters` can never be directly modified from outside, while `inputs` and `outputs` constitute the only channels through which external communication occurs. 

### Three kinds of behaviours

| Type | Definition | Input args | Output args | When it runs | Typical use |
| --- | --- | --- | --- | --- | --- |
| `initialisation_behaviours` | Prepare the module for running. | Only module attributes | None | Once, at `__init__` | Validate params, derive quantities, load files, open engines |
| `running_behaviours` | Contain the governing equations executed within each timestep. | Only module attributes | None | Every timestep (`run_behaviours`) | The core physics |
| `auxiliary_behaviours` | Perform reusable calculations called by the former two to avoid code duplication and improve modularity. | Any | Any | **Never automatically** — only when called by the other two types | Helpers, intermediate values, validation utilities |

The execution order of `running_behaviours` is fixed by
`set_running_behaviour_order([...])`. This matters whenever one running
behaviour depends on the result of another.

## How to build a module

A module is assembled from two objects: `ModuleTemplate` (the declarative
description) and `ModuleBuilder` (the compiler).

```python
from mfwsi.design import ModuleTemplate, ModuleBuilder

template = ModuleTemplate(
    class_name=...,      # e.g. "RoutingTank"
    base_class=...,      # e.g. Module
    category=...,        # e.g. "tank"
)

# Declare an attribute
template.add_attr(
    attr_name='storage',        # attribute name (as accessed via self.<attr_name>)
    attr_type='state_vars',     # one of: parameters / inputs / outputs / state_vars
    attr_value=0.0,             # default initial value
    attr_unit='m3',             # unit (documentation only — no conversion applied)
    attr_doc='Storage volume',  # short description (documentation only)
)

# Declare a behaviour
def running_behaviour(self):
    ...  # core physics for a single timestep

template.add_behaviours("running_behaviours", [running_behaviour])

# Optional; if omitted, the order defaults to the order of add_behaviours calls.
template.set_running_behaviour_order([...])

# Produces a real Python class
RoutingTank = ModuleBuilder.build(template, 
			   is_temp=False) # writes the class to `modulelib/<category>/<class_name>/module.py`, so it becomes importable and
                              # reusable across projects.

```

### Optional: Register Dependencies

If your behaviours need to use external modules, classes, or third-party libraries (e.g., `numpy`, `pandas`, or other MFWSI modules), you can register them via `dep_manager`. 

This tells the code generator to automatically inject the required imports into the final `module.py`, so you don't need to write `import` statements inside your behaviour functions.

```python
rural_template.dep_manager.register(
    alias='RoutingTank',                                   # The variable name used in your behaviour code
    module_path='mfwsi.modulelib.tank.routingtank.module', # The absolute Python import path
    module_class='RoutingTank'                             # The specific class to import (leave empty to import the module itself)
)
```

---

See

- [Tutorial 01a](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_01) — designing a `RoutingTank` module.
