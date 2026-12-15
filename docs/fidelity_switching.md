# Fidelity Switching

> **Fidelity switching** is replacing one subsystem's representation with another at a different fidelity level without touching the other modules’ computation. MFWSI fixes it into a repeatable **four-step workflow**. Each step *reuses* a mechanism already documented previously in these docs.

---

## Step 1 — Design the new module for replacement

Use [Modules](module/module.md) — designing a module/composite module at a fidelity that suits the user's purpose by using the generic `ModuleTemplate`.

> A wrapped external solver may require external input files/engines (E.g., SWMM/MODFLOW), which can be wrapped as state_vars/parameters. See modulelib/examples/design_pyswmm or design_gw_mf6. 

---

## Step 2 — Register I/O, assemble nodes, and re-wire the arc

Use [External communication](communication/external_communication/overview.md) — register the new `request` and `handler` templates between the new pair of modules through `extend_lib`.
Use [Assemble a node](orchesration/assembler.md) — assemble and instantiate the new node, via calling `assembler` or revising the `config.yaml`.

> - **Data formats and units** This is common as new modules with different fidelity provide different data formats and units. This normally requires designing spatial and units conversions in the newly-registered handlers/preprocessors.

> - Check whether the old arc setting details still applies for the new pair of nodes.

---

## Step 3 — Set timestep and running order

Uses [Multi-timestep orchestration](orchestration/multi_timestep.md) — Declare the new module's `delta_t` and its position/frequencies in the `running_order`, then read the Gantt chart before running.

> **Producer before consumer.** Position the swapped node after its data sources and before its data consumers.

---

## Step 4 — Initialise, then run

Uses [Build an integrated model](orchestration/model.md) — to rebuild the new integrated model.

`initialisatize()` runs the automatic checks that cover exactly what a switch can get wrong: every new connection has its generators matched to handlers, and the timestep/running order are consistent with the synchronisation period. Once these pass, the model can run initially as a fidelity-switched version.

> **After the switch: verify before you trust**: A run that finishes is not a run that is *right*. A good practice is to set a relatively short simulation period and check whether both the wrapped module generate correct internal results as well as the communications are expected as set.

---

See

- [Tutorial 04a](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_04) for a groundwater fidelity switching example