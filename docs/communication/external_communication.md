# External Communication

> How data moves **between separate modules** -- across directed **arcs**, carried by **requests** and resolved by **handlers**, all administered by each module's **`IOManager`**.

---

## Connecting modules -- arcs

Between nodes, all communication goes through **arcs**. An arc is a directed edge demonstrating a *matching constraint*: it makes the framework check that the class at the far end matches a declared `target_class`, and only then enables communication.

```python
arc = Arc(from_node=<initiator>, to_node=<responder>)   # from -> to = request direction
```

---

## Sending requests

Requests map one-to-one onto the input and output attributes they serve. A request has a basic format of:

```python
@dataclass
class Request:
    """Message payload for inter-module communication."""
    _type: str
    self_attr: str
    target_attr_handler: Any
    valid_until: datetime
    info: Any = None
    feedback: Any = None
```

| | **input-enquire** (pull) | **output-notify** (push) |
|---|---|---|
| Triggered in | *before* the sender runs | *after* the sender runs |
| Intent | update one of my **inputs** from a partner | deliver one of my **outputs** to a partner |
| Who decides the merge | the receiver just supplies the value | the **receiver's handler** combines it |
| Needs to register a handler? | a default general-enquire handler | a separate, explicit handler |

- An **input-enquire** says, in effect: *"before I run, read attribute `Y` from a module of class `X` and write it into my attribute `Z`."* The responder does nothing -- it simply *has* the attribute and registers no handler.
- An **output-notify** says: *"after I finish, take attribute `X` and ask a module of class `Y` to run **its** handler `H` on attribute `W`."* The receiver owns that handler and so owns the rule for how the incoming value combines with what it already holds -- this is the half the sender cannot do alone. It may then process the returned feedback and deliver it back, which may need postprocessing.

A **request generator** states what a module may send or enquire and is tied to input/output attributes only; one attribute may carry many request generators.

```yaml
request_templates:
  input_enquire:
    <self_attr>:                       # the attribute on *this* module that receives
      (<partner_type>, <request_name>):
        <spec>                         # attrs to read, optional postprocessor, ...
  output_notify:
    <self_attr>:                       # the attribute on *this* module that is sent
      (<partner_type>, <request_name>):
        <spec>                         # target attr, target handler, optional preprocessor, ...
```

A generator may wrap an optional **preprocessor** (transform the value before it is sent -- e.g. aggregate a distributed field into a single figure) and a **postprocessor** (handle returned feedback -- e.g. redistribute flow a receiver cannot accept). When a module exposes many outputs, one class pair can host several generators without ambiguity.

---

## Handling requests -- handlers

A **handler** is the receiver declaring how to process an incoming value into an attribute the receiver already owns.

```yaml
handler_templates:
  <self_attr>:                         # the attribute on *this* module to mutate
    (<sender_type>, <handler_name>):
      <spec>                           # the handler body, accepted_info_type, ...
```

- A sender references a handler **by its exact name** in `target_handler=...`.
- `from_module_type` restricts which sender classes may use a handler (`'*'` = any).
- `accepted_info_type` validates the **incoming payload** type. If it does not match, the handler will not fire.
- Every module also carries a default **general-enquire** handler for read-only input-enquire requests on all its attributes.

---

## `DynamicFunction`

Handlers, preprocessors, and postprocessors are formulated as `DynamicFunction` -- a string of Python compiled with a per-function dependency registry. This essentially lets users write a function as a string and have it compiled into a real Python function. Inside the string, the following variables are always available:

| name | meaning |
|---|---|
| `bound_attr` | the current value of the relevant attribute (before the change) |
| `request` | the inbound request object (`request.info` is the payload) |
| `aux_attrs` | extra attributes the owning node must provide so the calculation can be completed |
| `result` | the new value used to update the attribute |

---

## All managed by `IOManager`

### (1) Design: request-handler lib

The lib is responsible for saving all the registered request generators and handlers for each module. When it connects with new modules, the stored request generators and handlers are automatically loaded to match the connected module type. Its on-disk shape mirrors the two skeletons above, combined into a single `io_lib.yaml`:

```yaml
# io_lib.yaml -- the external-communication contract, stored beside the module file
request_templates:
  input_enquire:
    <self_attr>:
      (<SourceClass>, <name>):
        target_class: <SourceClass>
        enquire_attrs: [<attr>, ...]
        postprocessor: "result = ..."        # optional DynamicFunction string
  output_notify:
    <self_attr>:
      (<TargetClass>, <name>):
        target_class: <TargetClass>
        target_attr: <receiver_attr>
        target_handler: <handler_name>
        preprocessor: "request.info = ..."   # optional DynamicFunction string
        distribute_mode: single              # single (default) | parallel
handler_templates:
  <self_attr>:
    (<SenderClass>, <handler_name>):
      handler: "result = bound_attr + request.info"
      from_module_type: '*'                  # restrict which senders may call it
      accepted_info_type: float              # validates the incoming request.info
```

The lib can be extended at runtime:

```python
extra = IOTemplate()
extra.add_request_templates([
    InputEnquireTemplate(
        '<name>', '<target_attr>', '<SourceClass>',
        enquire_attrs=('<attr>',),
        postprocessor=DynamicFunction("result = ..."),
    ),
])
node.io_manager.extend_lib(extra)   # merges into the live lib
```

It can finally be saved as `io_lib.yaml` in the same folder as the module file, to be reloaded and reused automatically whenever that module type is built.

```text
modulelib/<category>/<module>/
|-- module.py        # physics
`-- io_lib.yaml      # external communication contract
```

### (2) Initialisation: match

**Binding is by type, not by node name.** When an arc points from a sender to a receiver of class `SomeReceiver`, the framework looks up declarations keyed by `('SomeReceiver', <request_name>)` and `('SomeSender', <handler_name>)`. If nothing matches, a warning is raised before running -- treat those warnings as real, as they may indicate requests that will fail to send at runtime.

### (3) Runtime: dispatch and receive

Communication runs around the module's own computation at every timestep. A module reaches out mid-computation: it updates its inputs first, computes, then offers its outputs.

```text
[sender] --request--> arc --> [receiver's handler] --feedback--> [sender]
```

```text
io_manager.prepare_step()     # 1. pull: issue input-enquire requests
module.run_behaviours()       # 2. compute (physics -- private, no I/O here)
io_manager.finalize_step()    # 3. push: issue output-notify requests
```

---

## Advanced settings

### (1) Disable sending some requests

When a node is connected to several nodes of the same module class but should deliver a specific request to only one of them, `exclude_requests_self_attr` can be set on the arc.

```python
arc = Arc(from_node=<sender>, to_node=<receiver>,
          exclude_requests_self_attr=['<sender_attr>'])   # don't send *this sender's* attr over this arc
```

`exclude_requests_self_attr` lists the **sender's** attribute names; "excluded" means that sender output does not travel this arc.

### (2) Requests sending modes

When a request's `target_class` matches more than one connected receiver, the mode decides how the value is delivered.

**Sequential** (default). The request is resolved to a single responder per declaration; where several connected nodes satisfy the same `target_class`, the matches are dispatched one after another in running order, each receiving the value as produced (after any `preprocessor`). This keeps the familiar one-arc-to-one-receiver behaviour.

**Parallel**. Set `distribute_mode='parallel'` on the `OutputNotifyTemplate` to fan the same value out to **all** matching receivers in one step, each running its own handler. Use it when a single output genuinely feeds several downstream partners of the same class -- for example one recharge figure shared across neighbouring groundwater tanks.

**Arc ratio**. When one output must be *split* across receivers rather than sent whole to each, a weight can be attached to each matching arc and the IOManager apportions the value across the arcs accordingly (the receiver handlers still apply their own combine rule to the share they receive). weights are configured on the arcs, not in the request template.

```python
arc = Arc(from_node=<sender>, to_node=<receiver>,
          arc_ratio=['<sender_attr>: ratio'])
```

---

## Common pitfalls

- **Wrong arc direction.** `from_node` must always be the node that *initiates* the request (input-enquire or output-notify). A reversed arc will leave `register_arcs()` unable to pair the template, and the request silently never fires.

---

## See 

- Tutorial 03 -- *Design and Dispatch I/O without `Model`* -- the dispatch machinery wired by hand.
- Tutorials 04 / 05 -- `extend_lib` in a full model.

