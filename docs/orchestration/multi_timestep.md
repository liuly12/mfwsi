
# Multi-Timestep Arrangement

> How modules that run at **different timesteps** (`delta_t`) are coordinated in a single simulation -- through one **synchronisation timestep**, an explicit **running order**, and a **timestamped IO-record** mechanism that decides cross-timestep message passing.

Modules at different fidelities naturally work at different temporal resolutions. The hard part is not merely *how* to process a sequence of values but **when** a module sends, **how often**, **how** a receiver folds incoming values together, and **when** it refreshes its own state -- together, termed *orchestration*. MFWSI makes this a generic protocol applied to arbitrary module pairings, instead of logic hard-coded into pair-specific driver scripts.

---

## The synchronisation timestep

Each `Node` carries its own `delta_t`. Once the configuration is complete, the framework collects all `delta_t` values and takes their **least common multiple** as the **synchronisation timestep** -- the basic coordination period. 

## User-specified running order:

The schedule is a single **ordered list of node names**, written in the sequence the nodes should execute within one synchronisation timestep. Each entry represents one execution. To run a node multiple times, list it multiple times; to run it after another, place it later in the list.

```python
Model.set_running_order([node1, node2, ... ])
```

Before the first step, the framework validates the running order, with each node's occurrence count equals the synchronization timestep/`delta_t`, so no node over- or under-runs the period. A valid list is rendered as a Gantt chart for inspection when [the model is built](model.md).

---

## Timestamped IO records

Cross-timestep coordination rests on a record mechanism inside each `IOManager`. Whenever a handler processes a request and updates an input attribute, the new value is stored as a **record** carrying the *sender's identity* (in the name of arc which delivers the request) and the *timestamp* at which it was generated.

```python
node.io_manager.records.inputs/outputs = 
    {<self_attr>: 
        {(<from_arc_name>, <timestamp>): <value>}
    }
```

- **Selecting the most updated value for running.** When a module begins a timestep, it consumes the record with the **latest timestamp** as its most-updated input.
- **Expiry.** After the receiver completes a step ending at time `t`, every record whose timestamp is `<= t` expires and is removed; records with a timestamp `> t` stay available to later steps.

Two asymmetric directions show the example behaviour.

### Short -> long

For example, during a single 1-hour step, a 15-min SWMM module triggers the River's handler (designed for inflow accumulation) multiple times, generating a series of records. When the River finally runs, it consumes the latest record as its total inflow, while the entire batch expires together at the end of the hour.

```text
Time axis ────────────────────────────────────────────────────────►

Short     [ s0 ]     [ s1 ]     [ s2 ]     [ s3 ] 
           │          │          │          │
           ▼          ▼          ▼          ▼  (Sends data every step)
Long  [=================================================]
        1. Handler is designed to accumulates s0, s1, s2, s3 
        2. Short module uses s3 for running
        3. Records clear, next cycle begins
```

### Long -> short

A Groundwater module (1 day) delivers a baseflow record. The River (1 hour) module reuses that one record across all of its internal steps until the long step ends, at which point the record expires, and the whole process repeats for the next period.

```text
Time axis ────────────────────────────────────────────────────────►

Long  [=================================]
                                         │
          ──────────────────────────────────
         ▼
Short   [ l0 ]   [ l0 ]   [ l0 ]   [ l0 ]
       1. Long module triggers handler once, leaving record l0.
       2. Short module reuses l0 across steps until expiry.
       3. Records clear, next cycle begins
```

### Customizing how message sequence is processed

The protocol dictates *when* data is acquired and expires, while the **handler** defines *how* it is reduced (e.g., sum, mean, interpolation), which is left for users to design. This keeps all cross-timestep exchanges explicit, flexible and traceable.

---

## Cautions

- **Running order not matched.** If a consumer is scheduled *before* its producer within the same step, it reads the previous record rather than the freshly published one.
- **Skipping the Gantt check.** The schedule is only validated at initialisation; always inspect the rendered running order before a long run, which can be visualized when set `model.set_running_order(..., draw_gantt_chart = True)` or `model.initialize(draw_gantt_chart = True)` .

---

See

- [Tutorial 04b](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_04) for a multi-timestep message passing arrangement example.
