---

# `docs/fidelity_switching.md`

```markdown
# Fidelity Switching Workflow

> The framework's headline feature. Swap a module for a higher-fidelity one
> without touching the coupling skeleton or the producing modules.

## What "fidelity switching" means

In an integrated water model, each compartment has multiple valid implementations:

| Compartment | Low fidelity | Mid | High |
|---|---|---|---|
| Groundwater | `RoutingTank` (linear reservoir) | `GroundwaterTank` | `GW_MF6` (MODFLOW 6) |
| River | `RoutingTank` | `RiverMuskingum` | (TBD) |
| Storm sewer | `RoutingTank` | — | `PySWMM_Module` (SWMM 5) |

"Fidelity switching" means: **change which implementation is used for one
compartment, without touching anything else**. The other nodes, the arcs, the
running order, the save schema — all stay identical.

You do this by changing **one line** in `config.yaml`:

```yaml
nodes:
  gw:
    _module_type: RoutingTank    # ← low fidelity
    # ... (rest unchanged)

  # becomes

  gw:
    _module_type: GW_MF6         # ← high fidelity
    # ... (rest mostly unchanged, plus GW_MF6-specific params)
How the framework makes this possible
Three design choices work together:

1. Type-driven binding
Arcs bind by module type, not by node reference. A send_baseflow request
from gw is matched to a handler in the receiver by looking up
(sender_type, request_name) — never by looking up the specific node object.

Swapping RoutingTank → GW_MF6 changes the sender type from RoutingTank to
GW_MF6. Arcs that worked will silently stop binding — not error, just not
deliver data.

This is the cost of type-driven binding: the framework doesn't know that
"these two types are conceptually the same role". You must add the corresponding
request/handler to each side.

2. extend_lib for case-specific contracts
Shipped io_lib.yaml files cover the standard contracts. To add a new one
without modifying the shipped YAML, use extend_lib:

python
# Register a new request on the gw node's lib
gw_extra = IOTemplate()
gw_extra.add_request_templates([
    OutputNotifyTemplate('send_baseflow', 'baseflow', 'RoutingTank',
                         target_attr='inflow', target_handler='general_handler'),
])
gw_node.io_manager.extend_lib(gw_extra)
Now gw's lib has both its shipped requests and this new one. The sender's
type is GW_MF6; the receiver is RoutingTank — this arc will bind at
initialize().

3. The arc skeleton is unchanged
config.yaml's arcs: block doesn't know (or care) which types connect:

yaml
arcs:
  - {from_node: rg,  to_node: gw}
  - {from_node: gw,  to_node: river}
Whether gw is a RoutingTank or a GW_MF6, the arc points from rg to gw
to river. The type lookup at initialization resolves the concrete bindings.

The five-step switching workflow
Step 1 — Identify what changes
Before touching config, ask:

Which node's type changes?

Which requests does the old type send that the new type sends differently (or
not at all)?

Which handlers does the old type have that the new type needs?

The answer tells you which extend_lib calls you need.

For RoutingTank → GW_MF6:

Side	Old (RoutingTank)	New (GW_MF6)	Adapter needed
recharge input	inflow: float	rch_data: list of tuples	handler: scalar → grid rows
baseflow output	outflow: float	baseflow: {boundname: float}	preprocessor: dict → sum
external resources	none	MODFLOW 6 workspace + libmf6	config params
Step 2 — Extend the IO on both sides
The producer side (rg) needs to send to the new type (GW_MF6); the consumer
side (river) needs to accept from the new type.

python
# rg side: send recharge to GW_MF6
rg_extra = IOTemplate()
rg_extra.add_request_templates([
    OutputNotifyTemplate('send_recharge_to_mf6', 'recharge', 'GW_MF6',
                         target_attr='rch_data', target_handler='recharge_from_rg'),
])

# gw side: receive recharge, send baseflow
gw_extra = IOTemplate()
gw_extra.add_handler_templates([
    HandlerTemplate('recharge_from_rg', 'rch_data',
                    DynamicFunction(RECHARGE_ADAPTER_CODE),
                    from_module_type='RunoffGeneration',
                    accepted_info_type='float'),
])
gw_extra.add_request_templates([
    OutputNotifyTemplate('notify_baseflow', 'baseflow', 'RoutingTank',
                         target_attr='inflow', target_handler='baseflow_from_mf6'),
])

# river side: accept from GW_MF6
river_extra = IOTemplate()
river_extra.add_handler_templates([
    HandlerTemplate('baseflow_from_mf6', 'inflow',
                    DynamicFunction("result = bound_attr + sum((request.info or {}).values())"),
                    from_module_type='GW_MF6', accepted_info_type='dict'),
])

# Apply
for node_name, extra in [('rg', rg_extra), ('gw', gw_extra), ('river', river_extra)]:
    model.nodes[node_name].io_manager.extend_lib(extra)
The adapter handlers are where the interface difference lives:
GW_MF6.baseflow is a dict keyed by boundname; RoutingTank.inflow is a scalar.
The baseflow_from_mf6 handler is the bridge.

Step 3 — Swap the config block
Change _module_type and supply the new type's construction params:

yaml
# Before (RoutingTank)
nodes:
  gw:
    _module_type: RoutingTank
    delta_t: 86400
    residence_time: 30.0

# After (GW_MF6)
nodes:
  gw:
    _module_type: GW_MF6
    delta_t: 86400
    workspace: /abs/path/to/mf6_workspace
    _mf6_lib_path: /abs/path/to/libmf6.so
    end_time: 2025-06-10 00:00:00
    _save_config:
      baseflow: [2025-06-01, 2025-06-10, 1]
      leakage:  [2025-06-01, 2025-06-10, 1]
The arcs block stays unchanged. Same running_order too.

Step 4 — Initialize and verify binding
model.initialize() will:

Re-derive hybrid_time_step.

Re-resolve every arc by type.

Warn if any request has no matching handler (or vice versa).

If _request_lib has an entry but _handler_lib on the other side doesn't,
that's a missing extension. The initialization should surface this — if it
doesn't, check both libs manually:

python
print('gw requests:', list(model.nodes['gw'].io_manager._request_lib['output_notify']))
print('river handlers:', list(model.nodes['river'].io_manager._handler_lib['inflow']))
Step 5 — Compare results before trusting
Two checks:

Sanity check: the swapped model should have a plausible hydrograph at the
receiving node — similar shape, similar timing, but not identical. If it's
wildly off, either the adapter math is wrong or the type binding didn't fire.

The point of the switch: verify that the new type answers a question the old
type couldn't. For RoutingTank → GW_MF6, that's the drawdown cone around
the pumping well — a 3D spatial feature the reservoir tank cannot represent at
any parameter setting. The absence of this feature in the baseline and its
presence in the swapped model is the honest validation of the switch.

What does NOT change
When you do a fidelity switch correctly:

Producer modules (ds, rg, river) — not one line changes. Not the
class, not the config, not the IO.

Arc skeleton — same arcs, same endpoints.

Running order — same order.

Save schema at the producer/receiver — same _save_config keys.

Analysis scripts — same output format at the receiving nodes.

This is what "swap without touching the coupling skeleton" means in practice.

When NOT to switch
Fidelity switching is the tool, not the goal. Don't switch if:

The low-fidelity model answers your question. A linear reservoir is fine for
"does the catchment respond faster or slower under scenario X".

You don't have the external engine available (libmf6, SWMM). The shipped
modules need them.

You don't need the extra feature. If you don't care about spatial drawdown,
RoutingTank is cheaper in every way.

Switch when the question requires the fidelity — "what's the drawdown at the
well after 10 years of pumping" is a MODFLOW question. "Does baseflow peak
earlier under scenario A" is not.

See also
docs/communication.md — extend_lib and IO contracts

docs/multi_timestep.md — the scheduling underneath

Tutorial 04 — full walkthrough