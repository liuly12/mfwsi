---

# `docs/architecture.md`

```markdown
# Architecture Overview

MFWSI is a **four-layer** framework. Each layer is independent; you only touch
the layer that solves your problem.
┌─────────────────────────────────────────────────────────────────┐
│ ORCHESTRATION │
│ Model → Node → Arc → Scheduler │
│ Responsibility: running order, hybrid timestep, save/restore │
├─────────────────────────────────────────────────────────────────┤
│ COMMUNICATION │
│ IOManager → IOTemplate → Request ↔ Handler │
│ Responsibility: type-driven binding, message passing │
├─────────────────────────────────────────────────────────────────┤
│ MODULE │
│ Module / CompositeModule │
│ Responsibility: physics, attributes, behaviours │
├─────────────────────────────────────────────────────────────────┤
│ DESIGN │
│ ModuleTemplate → ModuleBuilder → CodeGenerator │
│ Responsibility: write a module in ~30 lines │
└─────────────────────────────────────────────────────────────────┘
↕
modulelib/ (the library)

text

## The four layers in one sentence each

| Layer | You touch it when... |
|---|---|
| **Design** | You write a new physics module. |
| **Module** | You want to subclass / inspect / parameterise a module. |
| **Communication** | You need two nodes to exchange data. |
| **Orchestration** | You compose a full model and run it. |

Most users only touch **Orchestration** (via `config.yaml`) and **Communication**
(via `io_lib.yaml`). The other two are for framework developers and library
authors.

## How the layers compose

A single simulation step traverses all four layers:
Scheduler decides "who runs next"
│
▼
Node.run_one_timestep()
│
├─► IOManager.prepare_step() ← COMMUNICATION
│ pulls incoming data, sets self.inputs
│
├─► Module.run_behaviours() ← MODULE
│ runs the physics for one step
│
└─► IOManager.finalize_step() ← COMMUNICATION
pushes outgoing data, notifies downstream

text

The scheduler lives in **Orchestration** and decides *which* node runs *when*.

## The five core objects

### Module

The physics unit. A pure `Python` class that holds:

- **attributes** in four buckets: `parameters` (fixed), `inputs` (from upstream),
  `outputs` (to downstream), `state_vars` (internal persistent state)
- **behaviours** in three buckets: `initialisation` (runs once at `__init__`),
  `running` (runs every timestep), `auxiliary` (helper methods, called by other
  behaviours)

See [`docs/module.md`](module.md) for details.

### CompositeModule

A `Module` that contains other modules. Two flavours:

- **Dynamic sub-modules**: a family of modules with a shared template (e.g., an
  arbitrary list of `RoutingTank` representing land units). Resolved at runtime
  from a template in `modulelib/`.
- **Fixed sub-modules**: a specific class instantiated once (e.g., a `Vegetation`
  inside a `PerviousHRU`).

Behaviour dispatch traverses the composite tree: parent's `running` behaviours
may call `sub_module.run_behaviours()`.

### Node

A `Module` + an `IOManager`. Nodes are the graph vertices. A node:

- holds one module instance
- holds its own `IOManager` (the live IO binding)
- holds save config (which attributes to record, when)
- has a `delta_t` (the coupling timestep)

`Node.run_one_timestep()` is what the scheduler calls.

### Arc

A directed edge between two nodes. Carries one or both of:

- an **enquire** (receiver asks sender for data)
- a **notify** (sender pushes data to receiver)

Arcs are declared in `config.yaml`:

```yaml
arcs:
  - {from_node: ds, to_node: rg}
  - {from_node: rg, to_node: gw, exclude_requests_self_attr: ['surface_runoff']}
The exclude_requests_self_attr list filters out specific request types that
should not travel over this particular arc. See docs/communication.md.

IOTemplate
The communication contract for one node. Lives in io_lib.yaml next to the
module's module.py. Contains:

request templates — messages the node sends or enquires

handler templates — how the node responds to inbound messages

When a node is created, Assembler._resolve_io_template auto-loads this file.
To add case-specific I/O without touching the shipped YAML, use extend_lib.

The data flow at run time
text
              Scheduler (Orchestration)
                     │
     ┌───────────────┼─────────────────┐
     ▼               ▼                 ▼
  node_ds        node_rg            node_river
     │               │                 │
     ├─prepare──┐    │    ┌──prepare───┤
     │          │    │    │            │
     │          ▼    ▼    │            │
     │       IOManager (Communication) │
     │          │         │            │
     │          ▼         ▼            │
     │      Module.run_behaviours (Module)
     │          │         │            │
     │          ▼         ▼            │
     │       IOManager.finalize_step   │
     │          │         │            │
     │          └────arcs─┴────────────┘
     │
     └─► results recorded to node._results
The Scheduler (Orchestration) is the outermost loop. On each hybrid timestep,
it iterates over running_order and calls run_one_timestep() on each node.

What the four layers do NOT do
Design does NOT know about IO — it only produces classes.

Module does NOT know about arcs or nodes — it only knows self.

Communication does NOT know about scheduling — it only moves messages.

Orchestration does NOT know about physics — it only calls run_one_timestep.

This separation is what makes "swap the gw module without touching the arcs"
possible: the arcs, the scheduler, and the IO contract don't know (or care) which
class is behind the gw node.

See also
docs/module.md — Module and CompositeModule in depth

docs/communication.md — how arcs, requests, and handlers fit together

docs/multi_timestep.md — how the scheduler decides who runs when

docs/fidelity_switching.md — the framework's headline use case

Tutorial 02 (examples/tutorials/02_composing_modules.ipynb) — composite modules in practice