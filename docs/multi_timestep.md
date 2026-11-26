---

# `docs/multi_timestep.md`

```markdown
# Multi-Timestep Orchestration

> Three time scales, one simulation. This document explains how they coexist.

## The three time scales

Every MFWSI simulation has **at most three** time scales active at once:

| Layer | Value controlled by | Owns |
|---|---|---|
| **Coupling interval** | `delta_t` on each node | When data is exchanged |
| **Physics internal step** | The module (e.g. `routing_step` on PySWMM) | Numerical stability |
| **Data resolution** | Your CSV / timeseries | How often the forcing changes |

These are independent. You can have a 1-hour coupling interval with a 30-second
internal routing step and 6-hour rainfall data — the framework handles it.

## The coupling interval (`delta_t`)

Every node has a `delta_t`. The model's `hybrid_time_step` is derived from
**all** node `delta_t`s — in the current implementation, the GCD.

If all four nodes use `delta_t = 900` (15 min), `hybrid_time_step = 900`.
The scheduler advances by 900 s per iteration; `total_steps` = horizon / 900.

**If you set different `delta_t`s**, `hybrid_time_step` becomes the GCD. This is
*technically* correct but almost never what you want — a single misconfigured node
shrinks the global step, slowing down every other node. **Set every `delta_t` to
the same value** at the coupling layer; put heterogeneous time scales inside the
module (see the next section).

## Physics internal steps — inside the module

If a module wraps a solver (SWMM, MODFLOW 6), the solver's internal timestep is
a **module attribute**, not `delta_t`. Example:

```yaml
nodes:
  swmm:
    _module_type: PySWMM_Module
    delta_t: 900          # ← coupling interval, 15 min
    routing_step: 30      # ← SWMM internal routing, 30 s
The SWMM subprocess takes delta_t / routing_step = 30 sub-steps per coupling
step. This is where the "multi" in "multi-timestep" happens: one 15-min data
exchange interval contains 30 SWMM routing steps.

Rule of thumb: for hydraulic solvers (SWMM, MODFLOW), set
routing_step < delta_t / 10. The CFL condition on the internal physics usually
needs a factor of 10–100 headroom. For instance, 30 s in a 0.6 m pipe with 1 m/s
velocity has Δx/v ≈ 100 s — 30 s is comfortably below.

Data resolution — external to the framework
Time series fed to DataStorage (via _data_source) have their own resolution.
Match it to delta_t when possible:

Data resolution	Effect
= delta_t	One lookup per step. Cleanest.
> delta_t	Last-known-value held between data points. Safe, physically "lazy".
< delta_t	Downsampled — intermediate values ignored.
Match data to delta_t for textbook-clean semantics. Coarser data is fine
physically but makes debugging harder (a step change appears one step late).

Running order — the coupling scheme
running_order = [ds, rg, gw, river] is not arbitrary. The order is the
coupling scheme.

Two rules:

Data sources first. DataStorage runs before its consumers so that
enquiries hit fresh values. In practice: put ds first.

Downstream after upstream. A physics module runs after its data producers,
before its data consumers. rg → gw → river: runoff feeds groundwater,
groundwater feeds the river.

The framework runs the entire running_order list inside one coupling step.
There is no automatic one-step lag between upstream and downstream. If rg runs
at step *t* and gw runs at step *t* (after rg), gw sees rg's step-t
output, not step (t−1)'s. This is semi-implicit coupling: every node in a
step sees the freshest upstream data of that same step.

The exception: enquire vs notify
notify runs after the sender's physics, so downstream sees the fresh value
within the same step. enquire runs before the receiver's physics, pulling
from the sender's current state — which, if the sender ran earlier in the same
step, is its fresh value; if not, is its previous value.

This is why running order matters for enquire arcs: an enquire arc from
river to ds requires ds to run first in the step.

Nested solvers — the multi-timestep case
When a module wraps an external solver (SWMM, MODFLOW 6), the solver owns its own
internal clock. The framework doesn't care about that clock — it only calls
run_behaviours() once per coupling step.

The module's job is to:

Accept the coupling step's inputs (prepare_step).

Run the solver internally for delta_t / routing_step sub-steps (run_behaviours).

Package the result into the coupling step's outputs (finalize_step).

This is exactly what PySWMM_Module and GW_MF6 do. See
Tutorial 05 for a full walkthrough
with rainfall → SWMM → river.

A worked example
The 4-node multi-timestep topology from Tutorial 05:

text
ds (dt=900) ──enquire rainfall──▶ swmm (dt=900, routing=30s) ──notify──▶ river_dn (dt=900)
    │                                                                        ▲
    └──enquire base_inflow──▶ river_up (dt=900) ────────notify──────────────┘
Time scales:

Coupling: 900 s = 15 min

SWMM internal: 30 s

Data resolution: 15 min

River reservoir: τ = 4–8 steps

Total steps: 12 hours / 900 s = 48 coupling steps.
SWMM internal sub-steps: 48 × 30 = 1440.

At each of the 48 steps, the scheduler runs ds → swmm → river_up → river_dn.
swmm internally runs 30 SWMM sub-steps. The physics looks continuous; the
scheduler sees a single 15-min interval.

Common mistakes
Different delta_t per node. Collapses hybrid_time_step to the GCD —
often dramatically slower than intended, with no obvious error.

routing_step = delta_t. Not actually multi-timestep; risks numerical
instability during fast transients.

Wrong running_order for enquire arcs. An enquire from a node that
runs before its data source sees the previous step's data. Silent, but wrong.

Coarser data than delta_t. Works via last-known-value, but produces
step-function forcing that doesn't match the physical ramp.

See also
docs/communication.md — how enquire/notify arcs work

docs/architecture.md — where the scheduler sits

Tutorial 05 — the full worked example