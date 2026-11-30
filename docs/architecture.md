# Architecture Overview

MFWSI is organised as a **three-stage** framework. Each stage owns exactly one concern,
so you only ever touch the layer that solves your problem.

```text
┌───────────────────────────────────────────────────────────────┐
│ 1 · DESIGN A MODULE                                           │
│    Module / CompositeModule                                   │
│    ModuleTemplate → ModuleBuilder → CodeGenerator             │
│    Responsibility: physics, attributes, behaviours            │
├───────────────────────────────────────────────────────────────┤
│ 2 · COMMUNICATION                                             │
│    Bulletin-board publish–acquire                             │
│    IOManager → IOTemplate → Request ↔ Handler                 │
│    Responsibility: message passing inside a composite and     │
│    across modules                                             │
├───────────────────────────────────────────────────────────────┤
│ 3 · ORCHESTRATION                                             │
│    Node → Arc → Scheduler → Model                             │
│    Responsibility: running order, hybrid timestep,            │
│    save / restore                                             │
└───────────────────────────────────────────────────────────────┘
```

The three stages are deliberately independent:

- **Module** knows nothing about communication — it only holds its own internal computational logic.
- **Communication** knows nothing about scheduling — it only moves messages.
- **Orchestration** knows nothing about physics — it only calls `run_one_timestep`.

This separation is what makes module switching flexible and plug-and-play.

## The five core objects

### Module

The physics unit. A module is a plain Python class that owns the state, attributes and
behaviours of one process. It exposes a single deterministic entry point,
`run_one_timestep()`, and never reaches outside itself to fetch data.

A `CompositeModule` is a `Module` that contains other modules and composes them into a
coherent subsystem.

> See [module.md](module.md) for details.

### IOManager

The communication hub of a node. It publishes the data a module produces and acquires the
data it consumes through a *bulletin-board* pattern, so producers and consumers never refer
to each other directly. It is driven by `IOTemplate` definitions and resolved at runtime
through `Request ↔ Handler` matching.

> See [communication.md](communication.md) for details.

### Node

A `Node` binds one `Module` to one `IOManager` and is therefore a vertex of the model graph.
A node holds:

- a single module instance,
- its own `IOManager` (the live IO binding),
- its save configuration (which attributes to record, and when),
- a `delta_t` — the coupling timestep for that node.

`Node.run_one_timestep()` is the method the scheduler calls.

### Arc

An `Arc` is a directed edge between two nodes. It carries the coupling relationship —
which node's outputs feed which node's inputs — and is the unit the scheduler uses to reason
about data dependencies.

### Model

The `Model` is the complete, executable graph: the set of nodes and arcs, plus a `Scheduler`
that derives a valid `running_order`. It is the top-level object you build, configure and run.

## How the stages align

A single simulation step traverses all three stages in a fixed order. The scheduler picks the
next node, the IOManager loads its inputs, the module advances its physics, and the IOManager
publishes its outputs downstream.

```text
for node in model.running_order:                 # ORCHESTRATION
    # the Scheduler decides "who runs next"
    │
    ▼
node.run_one_timestep()
    │
    ├─► io_manager.prepare_step()                # COMMUNICATION
    │       pull incoming data, set self.inputs
    │
    ├─► module.run_behaviours()                  # MODULE
    │       advance the physics for one step
    │
    └─► io_manager.finalize_step()               # COMMUNICATION
            push outgoing data, notify downstream
```

The same loop repeats every coupling timestep, allowing nodes with different `delta_t` values
to coexist within one run — this is the basis of MFWSI's hybrid-timestep support.

## See also

- [Getting Started](getting_started.md)
- [Modules](module.md)
- [Communication](communication.md)
- [Multi-Timestep Coupling](multi_timestep.md)
- [Fidelity Switching](fidelity_switching.md)
- [FAQ](faq.md)
