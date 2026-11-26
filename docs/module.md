---

# `docs/module.md`

```markdown
# Modules and Composite Modules

> A module is the physics unit. You write it, the framework wraps it.

## Anatomy of a module

Every module has **attributes** (state, parameters, data) and **behaviours**
(methods that do work). Both are declared via `ModuleTemplate`.

### Four kinds of attributes

| Kind | Meaning | Example |
|---|---|---|
| `parameters` | Fixed at construction. Don't change during the sim. | `residence_time`, `area`, `_mf6_lib_path` |
| `inputs` | Written by inbound handlers. Refreshed every timestep. | `inflow`, `rainfall` |
| `outputs` | Read by outbound notify templates. Refreshed every timestep. | `outflow`, `total_outflow_volume` |
| `state_vars` | Internal persistent state. Not communicated. | `storage`, `_engine`, `_step_count` |

The distinction matters because **`IOManager` reads `_attr_types` to know which
attributes to sync** — `inputs` are synced before `run_behaviours`, `outputs`
after. `parameters` and `state_vars` are *not* synced (they belong to the module).

### Three kinds of behaviours

| Kind | When it runs | Typical use |
|---|---|---|
| `initialisation_behaviours` | Once, at `__init__` | Validate params, derive quantities, load files, open engines |
| `running_behaviours` | Every timestep (`run_behaviours`) | The core physics |
| `auxiliary_behaviours` | **Never automatically** — only when called by another behaviour | Helpers, intermediate values, validation utilities |

The `auxiliary` category is the easy one to misunderstand: **registering a
function as auxiliary does not run it**. It's a named helper. If nothing calls it,
it never executes.

The order of `running_behaviours` is fixed by `set_behaviour_running_order([...])`.
This matters when one running behaviour depends on another.

## The 30-line module

A linear reservoir (`RoutingTank`) needs 4 attributes and 1 behaviour:

```python
from mfwsi.design import ModuleTemplate, ModuleBuilder

template = ModuleTemplate(class_name='RoutingTank',
                          base_class='Module',
                          category='tank')

template.add_attr('storage',        'state_vars', 0.0, 'm³', 'Storage volume')
template.add_attr('inflow',         'inputs',     0.0, 'm³', 'Inflow volume')
template.add_attr('outflow',        'outputs',    0.0, 'm³', 'Outflow volume')
template.add_attr('residence_time', 'parameters', 1.0, 'day', 'Residence time')

def routing_balance(self):
    self.storage += self.inflow
    self.outflow  = self.storage / self.residence_time
    self.storage -= self.outflow

template.add_behaviours('running_behaviours', [routing_balance])
RoutingTank = ModuleBuilder.build(template, is_temp=False)
ModuleBuilder.build produces a real Python class with all the framework
plumbing attached. The is_temp=False writes modulelib/tank/routingtank/module.py
so it's importable and reusable.

See Tutorial 01 for the
walkthrough — including how initialisation and auxiliary behaviours fit in.

CompositeModule — modules inside modules
For "physical system made of sub-systems" — a RuralHydro containing a list of
land units, each land unit containing a soil column, each soil column containing
a vegetation module — a flat Module doesn't cut it. Use CompositeModule.

Two flavours:

Fixed sub-modules
One specific class, instantiated once at construction. Declared in the parent
template via set_type_default:

python
template.set_type_default('PerviousHRU', {'_class': 'PerviousHRU', ...})
The framework resolves the class from modulelib/, instantiates it as a child,
and wires run_behaviours so it cascades.

Dynamic sub-modules
A family of modules with a shared template, resolved at runtime. Declared as:

python
template.add_attr('landunits', 'state_vars', {
    'family': 'LandUnit',   # ← the template
    'items':  [],           # ← user provides the list at construction
})
At __init__, each item in kwargs['landunits'] becomes a child instance
(typically a PerviousHRU, ImperviousHRU, etc., all deriving from LandUnit).
self.landunits is a list of module instances, not dicts.

Dynamic sub-modules are the framework's answer to "I don't know how many land
units until runtime" — you pass them in as construction data, the template
resolves each item's class and instantiates.

See Tutorial 02 for the
composite pattern in practice.

Module lifecycle
text
ModuleBuilder.build(template)
    │ generates class
    ▼
YourClass(**kwargs)
    │
    ├─ __init__ runs
    │     ├─ super().__init__()          ← Module base
    │     ├─ attribute initialisation    ← from template
    │     ├─ behaviour registration      ← from template
    │     ├─ self._auto_resolve()        ← composite: instantiate children
    │     └─ initialisation_behaviours   ← your functions
    │
    └─► ready for run_behaviours()
Behaviour registration is name-based, not object-based. The generated
module.py contains a list of behaviour names for each bucket; run_behaviours
does getattr(self, name)() in order. That's why auxiliary behaviours can call
each other by name, and why set_behaviour_running_order can reference them.

What a module does NOT know
A module does not know about:

Arcs, nodes, or the graph

Other modules (except its own sub-modules in a composite)

The scheduler, the hybrid timestep, or the running order

IO templates or requests

A module only knows self and its own attributes. All the plumbing lives in the
upper three layers (see docs/architecture.md).

See also
docs/communication.md — how modules send/receive data

docs/architecture.md — the bigger picture

examples/module_design/ — design scripts for every built-in module