# Fidelity Switching

> **Fidelity switching** is replacing one subsystem's representation with another at a different fidelity level — *without touching the coupling skeleton and without touching the other modules’ computation*. MFWSI fixes it into a repeatable **four-step workflow**.
>
> Each step below simply *reuses* a mechanism already documented elsewhere in these docs; this page does not re-explain those mechanisms. It states only what each step is for and **what to watch out for when switching**.

---

## The four steps at a glance

```text
     STEP 1            STEP 2              STEP 3            STEP 4
 design the new     register I/O &      set delta_t &     initialise:
 module             re-wire the arc     running order     auto-checks,
 -> repository      (both ends)         -> Gantt          then run
 -------------------------------------------------------------------------------->
 builds on          builds on           builds on         builds on
 module.md          external_comm.      multi_timestep    build_model_and_run
```

---

## Step 1 — Design the new module for replacement

**Reuses:** [Modules](module.md) — building a module (and composite modules) with the generic `ModuleTemplate`.

The mechanism is used only to add the representation at the appropriate fidelity level to the repository as a self-contained, independently runnable module. 

**Switch-specific cautions**

- A wrapped external solver may require external input files/engines (E.g., SWMM/MODFLOW), which can be wrapped as state_vars/parameters. See modulelib/examples. 

---

## Step 2 — Register I/O and re-wire the arc

**Reuses:** [External communication](external_communication.md) — request generators, handlers, `extend_lib`, and arc `exclude_requests_self_attr`.

Register the new request generators and handlers between the new pair of modules through extend_lib.

**Switch-specific cautions**

- **Reconcile interface and units in the adapter handler/preprocessor — deliberately, never by accident.** `This is common as new modules with different fidelity provide different data formats and units. This normally requires designing spatial and units conversions in the newly-registered handlers/preprocessors.
- Remember to change the arc ‘from_node/to_node’ details to finish the rebinding.

---

## Step 3 — Set timestep and running order

**Reuses:** [Multi-timestep orchestration](multi_timestep.md) — the synchronisation timestep, the running order, and the Gantt check.

Declare the new module's `delta_t` and its position/frequencies in the `running_order`, then read the Gantt before running.

**Switch-specific cautions**

- **Producer before consumer.** Order the swapped module ahead of whoever reads its output so its result lands in the *same* step — that ordering *is* the semi-implicit coupling. No hidden one-step lag.
- **Nested time scales appear when the new module wraps an engine.** The coupling `delta_t` and the engine's internal step (`routing_step` in `PySWMM_Module`) coexist under one `run()`. Keep the internal step clearly finer than the coupling step.

---

## Step 4 — Initialise, then run

**Reuses:** [Build model and run](build_model_and_run.md) — `initialize()` + `run()` through either entry point.

Initialisation runs the automatic checks that cover exactly what a switch can get wrong: every new connection has its generators matched to handlers (an unmatched target warns rather than binding silently), and the timestep/running order are consistent with the synchronisation period. Once these pass, the model runs with no other module recompiled.

---

## After the switch: verify before you trust

A run that finishes is not a run that is *right*. Specifically check whether both the wrapped module generate correct internal results and also the communications are expected as set.

---

## See

- Tutorial 04a and 04b
