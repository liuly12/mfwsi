
# Multi-Timestep Orchestration

> How modules that run at **different timesteps** (`delta_t`) are coordinated in a single simulation -- through one **synchronisation timestep**, an explicit **running order**, and a **timestamped IO-record** mechanism that decides *which value a module consumes at each step*.

Modules at different fidelities naturally work at different temporal resolutions. The hard part is not merely *how* to process a sequence of values but **when** a module sends, **how often**, **how** a receiver folds incoming values together, and **when** it refreshes its own state -- together, *orchestration*. MFWSI makes this a generic protocol applied to arbitrary module pairings, instead of logic hard-coded into pair-specific driver scripts.

```text
a fast module feeding a slow one   ->  accumulate many small steps into one input
a slow module feeding a fast one   ->  hold one coarse value steady across many fine steps
```

---

## The synchronisation timestep

Each `Node` carries its own `delta_t`. Once the configuration is complete, the framework collects all `delta_t` values and takes their **least common multiple** as the **synchronisation timestep** -- the basic coordination period. Within one period the user declares how many times each module runs and in what order; the framework validates that order and renders it as a Gantt chart, so the schedule is explicit and inspectable before any run.

```text
module      delta_t         runs per sync-step      position in running order
fast        dt_fast         many                    first, repeated
mid         dt_mid          several                 interleaved
slow        dt_slow         once                    once, per period
           `--------------------------------------`
            one synchronisation timestep = lcm(dt_fast, dt_mid, dt_slow)
```

User-specified running order:

The schedule is a single **ordered list of node names**, written in the sequence the nodes should execute within one synchronisation timestep. Each entry stands for one execution, so a node that runs several times per period simply appears several times, and a node that must act *after* another must appear *after* it in the list.

```text
Model.set_running_order([node1, node2, ... ])
                 └── one entry == one execution ──┘
```

To set it, list every node by its registered name in the desired execution order, repeating a name once for each run you want that node to perform during the period. No separate counts or offsets are written -- the number of occurrences *is* the run count, and the relative position *is* the order.

Before the first step the framework validates the list end-to-end, with each node's occurrence count equals `sync_step / delta_t`, so no node over- or under-runs the period;

A valid list is rendered as a Gantt chart for inspection; an invalid one raises at initialisation, not part-way through a run.

---

## Timestamped IO records

Cross-timestep coordination rests on a small record mechanism inside each `IOManager`. Whenever a handler processes a request and writes an input attribute, the new value is stored as a **record** carrying the *sender's identity* and the *timestamp* at which it was generated.

- **Selecting a value.** When a module begins a timestep, it consumes the record with the **latest timestamp** as its most-updated input.
- **Expiry.** After the receiver completes a step ending at time `t`, every record whose timestamp is `<= t` expires and is removed; records with a timestamp `> t` stay available to later steps.

Two asymmetric directions exhaust the behaviour.

### Short -> long : accumulate, then flush

A short-timestep module triggers a long-timestep module's handler several times within one synchronisation timestep, producing a run of records from successive fine steps. When the long module finally runs, it consumes the aggregate / latest of those records as its input; the whole batch then expires together at the end of the long step.

```text
fast    f0  f1  f2 ... fn        each step -> one record
          \   \   \    /
           \   \   \  /          handler accumulates  -> r0 .. rn
slow    --------------------------|   runs on rn, then r0..rn all expire
```

### Long -> short : hold, then refresh

A long-timestep module publishes a **single** record stamped with its own (coarse) timestamp. The short module reuses that one record across all of its internal steps until the long step ends, at which point the record expires and a new one is created for the next period.

```text
slow    |==================== record R (timestamp T) ====================|
fast      g0  g1  g2 ... gm          every step re-reads the same R
                                                          | next period: R expires, R' created
```

Customising how sequences combine

The protocol fixes *when* a value is taken and *when* it expires; the *combination rule* stays the user's. Because the value a receiver ends up holding is produced by its **handler**, you customize the cross-timestep reduction through ordinary handler logic -- sum, mean, max/min, linear or other interpolation, extrapolation, or simply "latest wins". Default general-enquire behaviour keeps a value held; an accumulating handler turns successive records into a total. The history behind each
exchange therefore stays explicit and traceable.

---

## Common pitfalls

- **Running order not matched.** If a consumer is scheduled *before* its producer within the same step, it reads the previous (stale) record rather than the freshly published one.
- **Skipping the Gantt check.** The schedule is only validated at initialisation; always inspect the rendered running order before a long run, which can be visualized when set ghantt_chart = True -- mis-set order surfaces there, not at runtime.

---

## See

- Tutorial 05
