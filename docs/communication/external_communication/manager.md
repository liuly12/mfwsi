## All managed by `IOManager`

Every node has its own **`IOManager`**, which acts as the central communication hub. It encapsulates all the logic for sending and receiving data, isolating the physics module from the network topology.

Internally, the `IOManager` manages three core components:

1.  **The I/O Library**: A static rulebook containing the allowed request and handler templates.

2.  **Active Bindings**: The actual templates instantiated and matched against connected arcs at runtime.

3.  **The I/O Records**: The dict buffers that hold the values of attributes every time a request is processed during a timestep. See [multi-timestep message passing](../../orchestration/multi_timestep.md).

The lifecycle of the `IOManager` happens across three stages:

---
### (1) Design: request-handler lib

The lib is responsible for saving all the registered request and handler templates for each module. When it connects with new modules, the stored templates can be automatically loaded to match the connected module type, which can be stored as a `io_lib.yaml` for reuse.

```yaml
# io_lib.yaml -- stored beside the module file
request_templates:
  input_enquire:
    <self_attr>:
      (<ReceiverClass>, <request_name>):
        to_module_type: <ReceiverClass>
        enquire_attrs: [<attr>, ...]
        postprocessor: "..."        # optional DynamicFunction string
        ...
  output_notify:
    <self_attr>:
      (<ReceiverClass>, <request_name>):
        to_module_type: <ReceiverClass>
        target_attr: <receiver_attr>
        target_handler: <handler_name>
        preprocessor: "..."   # optional DynamicFunction string
        distribute_mode: sequential              # sequential (default) | parallel
        ...
handler_templates:
  <self_attr>:
    (<SenderClass>, <handler_name>):
      handler: "result = bound_attr + request.info"   # DynamicFunction string
      from_module_type: '*'                  # restrict which senders may trigger it
      accepted_info_type: float              # validates the incoming request.info
```

The lib can be extended before runtime:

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

### `extend_lib` — merging case-specific I/O into a loaded lib

Auto-loading `io_lib.yaml` installs only the *standard* contracts. When a study needs an extra request or handler that the stock library does not keep, `node.io_manager.extend_lib(extra_template)` merges it in, with the following rules:

| Merge Rule | What it means for you |
|---|---|
| **Append-only** | It only adds new requests/handlers. It will not accidentally delete or overwrite existing, unrelated entries. |
| **Warning overrides** | If you try to add an item with the same name but *different* logic, it warns you. |

To persist the extended library, call save_lib_to_yaml to write it back to the module's io_lib.yaml. These I/O rules can then be automatically reused whenever this module type is built again.

```text
modulelib/<category>/<module>/
|-- module.py        # computation
`-- io_lib.yaml      # external communication settings
```

### (2) Initialisation: match

**Binding is by type, not by node name.** When an arc points from a sender to a receiver of class `SomeReceiver`, the framework looks up declarations keyed by `('SomeReceiver', <request_name>)` from the sender sider and `('SomeSender', <handler_name>)` from the receiver side. If nothing matches (i.e., no 'SomeReceiver' = 'SomeSender' found), a warning is raised before running -- treat those warnings as real, as they may indicate requests that will fail to send at runtime.

### (3) Runtime: dispatch and receive

Message passing happens before and after the module's own computation at every timestep. A node updates its inputs first, computes, then offers its outputs.

```text
[sender] --request--> arc --> [receiver's handler] --> arc --feedback--> [sender]
```

```text
io_manager.prepare_step()     # 1. update inputs: issue all the input-enquire requests
module.run_behaviours()       # 2. compute (physics within the module behaviourss, no I/O here)
io_manager.finalize_step()    # 3. send outputs: issue output-notify requests
```
