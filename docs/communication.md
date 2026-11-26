---

# `docs/communication.md`

```markdown
# Communication — Internal and External

> How data flows inside a module, and how it flows between modules.

There are two distinct communication paths in MFWSI, and they use totally
different machinery. Confusing them is the #1 source of bugs.

| | **Internal** | **External** |
|---|---|---|
| Between whom | Behaviours of the same module | Different nodes in the graph |
| Mechanism | `self.<attr>` (shared instance state) | `IOManager` + arcs + requests |
| Declared by | Nothing — just Python | `io_lib.yaml` + arcs in `config.yaml` |
| Runs when | Inside one `run_behaviours()` call | Between `prepare_step` and `finalize_step` |

## Internal communication — trivially simple

If behaviour A writes `self.something` and behaviour B reads `self.something`,
that's internal communication. No framework involvement. This is just Python
attribute passing within one module instance.

This is how composite modules wire their children: the parent's `run_behaviours`
calls `child.run_behaviours()`, and the child's outputs are read by the parent's
next behaviour.

**You never declare internal communication.** It just works.

## External communication — the interesting part

Between nodes, all communication goes through **arcs**. An arc is a directed edge
in the node graph, declared in `config.yaml`:

```yaml
arcs:
  - {from_node: ds, to_node: rg}
  - {from_node: rg, to_node: gw, exclude_requests_self_attr: ['surface_runoff']}
Each arc carries zero or more requests. There are two directions:

enquire — receiver pulls from sender
text
[receiver] ──enquire──▶ [sender]
           ◀──data─────
The receiver (to_node) initiates. It asks the sender (from_node) for the
current value of an attribute. The framework matches the enquire against the
sender's handlers.

Use enquire when: the receiver needs data at its own decision time, and the
sender is a passive oracle (like DataStorage).

notify — sender pushes to receiver
text
[sender] ──data──────▶ [receiver]
The sender (from_node) initiates. After its run_behaviours, it pushes its
output value to the receiver's target_attr via the specified handler.

Use notify when: the sender has fresh data that downstream nodes need, and the
sender's timing matters (typical for physics-to-physics coupling).

exclude_requests_self_attr — filter by sender's attribute
By default, every request the sender has for this arc's receiver type will
travel. To suppress some, list them by the sender's self_attr:

yaml
arcs:
  - from_node: rg
    to_node: river
    exclude_requests_self_attr: ['recharge']   # don't send recharge over this arc
Note: this is the sender's attribute name, not the receiver's. A
recharge output on rg would normally be matched to a recharge handler on
river; exclude_requests_self_attr says "never match this one on this arc".

This is how one sender with multiple outputs can talk to different receivers via
different arcs without accidentally cross-wiring.

The IO contract — IOTemplate and io_lib.yaml
Each module ships a YAML file describing its external communication surface:

text
modulelib/tank/routingtank/
├── module.py          ← physics
└── io_lib.yaml        ← IO contract
The structure:

yaml
request_templates:
  input_enquire:
    <self_attr>:
      (<from_type>, <request_name>):
        <spec>
  output_notify:
    <self_attr>:
      (<to_type>, <request_name>):
        <spec>

handler_templates:
  <self_attr>:
    (<from_type>, <handler_name>):
      <spec>
request_templates — messages this node will send or enquire. Organised
by self_attr (which attribute of this module is being sent) and keyed by
(<other_node_type>, <request_name>).

handler_templates — messages this node will handle. Organised by
self_attr (which attribute of this module receives data) and keyed by
(<sender_type>, <handler_name>).

Binding is by type, not by node name. When a RunoffGeneration arc points
to a GroundwaterTank, the framework looks up ('RunoffGeneration', <request_name>)
in the tank's handler templates. If nothing matches, the arc silently carries
nothing — this is why debugging "missing data" usually starts by inspecting
_request_lib and _handler_lib.

See Tutorial 03 for the full
walkthrough.

DynamicFunction — behaviour as data
Handlers and preprocessors can be plain Python functions, or DynamicFunction —
a string of Python code compiled with a per-function dependency registry:

python
HandlerTemplate(
    handler_name='add_inflow',
    self_attr='inflow',
    handler=DynamicFunction("result = bound_attr + request.info"),
    from_module_type='RoutingTank',
    accepted_info_type='float',
)
Inside the string, the following names are available:

Name	Meaning
self	The receiving module instance
bound_attr	The current value of self_attr (before the handler)
request	The inbound Request object (request.info is the payload)
aux_attrs	Auxiliary attribute values declared in the handler template
DynamicFunction is what makes io_lib.yaml hot-swappable — you can
serialise, edit, and reload behaviour code without touching Python files.

Extending a node's IO post-build
Shipped io_lib.yaml files cover the standard patterns. For case-specific IO,
use IOManager.extend_lib(extra_template):

python
from mfwsi.communication.io.io_template import IOTemplate
from mfwsi.communication.io.request import InputEnquireTemplate, OutputNotifyTemplate
from mfwsi.communication.io.dynamic_function import DynamicFunction

extra = IOTemplate()
extra.add_request_templates([
    InputEnquireTemplate(
        'enquire_rainfall', 'rainfall', 'DataStorage',
        enquire_attrs=('rainfall',),
        postprocessor=DynamicFunction("result = {'G1': float(attr_records.latest['rainfall'])}"),
    ),
])
node.io_manager.extend_lib(extra)
extend_lib merges into the live lib. Guarantees:

Only grows — never wipes a sibling subtree.

Warns on conflict — if a leaf (module_type, name) already exists with a
different object, it logs a warning before overwriting. Re-adding the same
object is silent (idempotent reloads stay clean).

No deep copy by default — handlers share references with the source
template; deep-copying DynamicFunction would drag in compiled code.

See Tutorial 04 and
05 for extend_lib in action.

Common mistakes
Using the receiver's attribute in exclude_requests_self_attr. It's the
sender's attribute. recharge excluded from an arc means the sender's
recharge output doesn't travel; the receiver's recharge input is irrelevant.

Assuming enquire and notify are interchangeable. enquire pulls when the
receiver asks; notify pushes when the sender is done. Timing differs by one
behaviour call, which matters for physics-to-physics coupling.

Forgetting accepted_info_type on a handler. Without it, type checking
is skipped and payload mismatches surface as silent data corruption.

Using io_lib.yaml for case-specific IO. The shipped YAML is the module's
public contract. Case-specific overrides go through extend_lib so the shipped
YAML stays clean and reusable.

See also
docs/architecture.md — where communication sits in the four layers

docs/module.md — what's inside a module

Tutorial 03 — end-to-end I/O tutorial