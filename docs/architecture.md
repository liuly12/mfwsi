# Architecture Overview

MFWSI is organized as a **three-stage** framework, with each stage solves one type of concerns.

```text
┌──────────────────────────────────────────────────────────────────────────
│ 1 · MODULE DESIGN                                        
│    Module / CompositeModule                                   
│    ModuleTemplate → ModuleBuilder → CodeGenerator             
│    Responsibility: Physics, attributes, behaviours            
├──────────────────────────────────────────────────────────────────────────
│ 2 · COMMUNICATION                                             
│    Bulletin-board publish–acquire interface                   
│    IOTemplate → IOManager → request-handler interface         
│    Responsibility: Message passing inside and across modules  
├──────────────────────────────────────────────────────────────────────────
│ 3 · ORCHESTRATION                                             
│    Node → Arc → Scheduler → Model                             
│    Responsibility: Running order, hybrid timestep, save data 
└──────────────────────────────────────────────────────────────────────────
```

The three stages are deliberately decoupled:

- **Module** knows nothing about communication — it only holds its own computational logic.
- **Communication** knows nothing about scheduling — it only moves messages.
- **Orchestration** knows nothing about physics — it only calls `run_one_timestep`.

This strict separation is the foundation that makes module switching flexible and plug-and-play.

## The Five Core Objects

### 1. Module

A `Module` is a Python class that owns the attributes and behaviours. It exposes input/output attributes as deterministic entry points for communicating with the others.
A `CompositeModule` is a `Module` that contains other modules and composes them into a coherent subsystem.

> See [Modules & Composites](module.md) for details.

### 2. IOManager

It enquires the data it needs to update its input attributes and delivers the output data a module produces.

> See [Communication](communication.md) for details.

### 3. Node

A `Node` binds one instantiated `Module` to one `IOManager` and acts as the basic computational unit in the integrated model. 

> See [Orchestration/Assemble a Node](orchestration/assembler.md) for details.

### 4. Arc

An `Arc` is a directed edge between two nodes. It carries the coupling relationship (i.e., which node is sender and which node is receiver) and is the unit the scheduler uses to reason about data dependencies.

> See [Communication](communication/external_communication/manager.md) for details.

### 5. Model

The `Model` is the complete and executable coupled system: the set of nodes and arcs, plus a scheduler that derives a valid `running_order`. It is the top-level object you build, configure, and run.

> See [Model & Orchestration](orchestration/model.md) for details.

## How the Stages Align

A single simulation step traverses all three stages in a fixed order. The scheduler picks the next node, the `IOManager` loads its inputs, the module advances its physics, and the `IOManager` publishes its outputs downstream.

```text
for node in model.running_order:                 # [3] ORCHESTRATION
    # The Scheduler decides "who runs next"
    │
    ▼
node.run_one_timestep()
    │
    ├─► io_manager.prepare_step()                # [2] COMMUNICATION
    │       Pull incoming data, set module inputs
    │
    ├─► module.run_behaviours()                  # [1] MODULE
    │       Advance the physics for one step
    │
    └─► io_manager.finalize_step()               # [2] COMMUNICATION
            Push outgoing data, notify downstream
```