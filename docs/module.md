# Modules and Composite Modules

> A module is the physics unit. You write it, the framework wraps it.

A module bundles the state, parameters, and behaviours of one physical unit. You
describe *what* it is through a `ModuleTemplate`; `ModuleBuilder` turns that
description into a real, runnable Python class with all framework plumbing
attached.

## Anatomy of a module

Every module has **attributes** (state, parameters, data) and **behaviours**
(methods that do work). Both are declared through a `ModuleTemplate`.

### Four kinds of attributes

| Kind | Meaning | Example |
| --- | --- | --- |
| `state_vars` | Internal persistent state. Not changed from outside. | `storage`, `_engine`, `_step_count` |
| `parameters` | Definition. Not changed from outside. | `residence_time`, `area`, `_mf6_lib_path` |
| `inputs` | Definition. Updated based on external information. | `inflow`, `rainfall` |
| `outputs` | Definition. Aims to notify other modules. | `outflow`, `total_outflow_volume` |

### Three kinds of behaviours

| Kind | When it runs | Typical use |
| --- | --- | --- |
| `initialisation_behaviours` | Once, at `__init__` | Validate params, derive quantities, load files, open engines |
| `running_behaviours` | Every timestep (`run_behaviours`) | The core physics |
| `auxiliary_behaviours` | **Never automatically** — only when called by the other two types | Helpers, intermediate values, validation utilities |

The execution order of `running_behaviours` is fixed by
`set_running_behaviour_order([...])`. This matters whenever one running
behaviour depends on the result of another.

## How to build a module

A module is assembled from two objects: `ModuleTemplate` (the declarative
description) and `ModuleBuilder` (the compiler that materialises it).

```python
from mfwsi.design import ModuleTemplate, ModuleBuilder

template = ModuleTemplate(
    class_name=...,      # e.g. "RoutingTank"
    base_class=...,      # e.g. Module
    category=...,        # e.g. "routing"
)

# Declare an attribute: name, kind, then the definition/default.
template.add_attr("storage", "state_vars", ...)

def running_behaviour(self):
    ...  # core physics for a single timestep

template.add_behaviours("running_behaviours", [running_behaviour])

# Optional; if omitted the order defaults to the order of add_behaviours calls.
template.set_running_behaviour_order([...])

RoutingTank = ModuleBuilder.build(template, is_temp=False)
```

`ModuleBuilder.build` produces a real Python class with all the framework
plumbing attached. Passing `is_temp=False` additionally writes the class to
`modulelib/<category>/<class_name>/module.py`, so it becomes importable and
reusable across projects.

## Composite modules

For a *physical system made of sub-systems* — a `RuralHydro` containing a list
of land units, each land unit containing a soil column, each soil column
containing a vegetation module — a flat `Module` does not cut it. Use
`CompositeModule`: modules nested inside modules.

There are two flavours.

### Fixed sub-modules

Use these when you already know, at design time, which sub-module the parent
will hold:

```python
template.add_attr("PerviousHRU", {"_class": "PerviousHRU", ...})
```

The framework resolves the class from `modulelib/`, instantiates it as a child,
and wires `run_behaviours` so execution cascades down into the child.

### Dynamic sub-modules

A family of modules that share a template but are resolved at runtime. Dynamic
sub-modules are the framework's answer to *"I don't know how many land units
until runtime"*: you pass the collection in as module configuration data, and
the template resolves each item's class and instantiates it. Declare them as:

```python
template.add_attr("landunits", "state_vars", {
    "family": "LandUnit",   # the shared template / base family
    "items":  [],           # user provides the list at construction
})
```

At `__init__`, each item in `kwargs["landunits"]` becomes a child instance
(typically a `PerviousHRU`, `ImperviousHRU`, etc., all deriving from
`LandUnit`). The resulting `self.landunits` is a list of module instances, not
a list of dicts.

## Module design lifecycle

```text
ModuleBuilder.build(template)
    |  generates the class
    v
YourClass(**kwargs)
    |
    +-- __init__ runs
    |     +-- super().__init__()           <- Module base
    |     +-- attribute initialisation     <- from template
    |     +-- behaviour registration       <- from template
    |     +-- self._auto_resolve()         <- composite: instantiate children
    |     +-- initialisation_behaviours    <- your functions
    |
    +---> ready for run_behaviours()
```

## See also

- [Tutorial 01](tutorial_01.md) — designing a `RoutingTank` module.
- [Tutorial 02](tutorial_02.md) — designing a composite `RunoffGeneration` module.
- `examples/design_*.py` — individual modules developed with this same
  wrapping process.
