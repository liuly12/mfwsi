### (1) Disable sending some requests

When a node is connected to several nodes of the same module class but should deliver a specific request to only one of them, `exclude_requests_self_attr` can be set on the arc, which lists the **sender's** attribute names blocked within this arc.

```python
arc = Arc(from_node=<sender>, to_node=<receiver>,
          exclude_requests_self_attr=['<sender_attr>'])   # don't send *this attr* over this arc
```

### (2) Requests sending modes

When a request's `target_class` matches more than one connected receiver, the mode decides how the value is delivered.

**Sequential** (default). Where several connected nodes satisfy the same `to_module_type`, the requests are dispatched one after another in the order of arcs connected to the node and applicable to this request (in `node.io_manager.request_templates['input_enquire'/'output_notify'][<self_attr>][(<ReceiverClass>, <request_name>)].arcs`). Each dispatch will be collected and the feedback will be used to update the `self_attr`. After each update,  another dispatch will be launched, which means **each dispatched request may carry different values**.

**Parallel**. Set `distribute_mode='parallel'` on the `OutputNotifyTemplate` to send the same value out to **all** matching receivers, each running its own handler, and will be collected simultaneously, which means **each dispatched request always carry the same value**.

### (3) Tweaking the values sent to different nodes

**Arc ratio**. You can specify this parameter to amplify or shrink the value the receiver will receive. This often happens when one output must be *split* across receivers. The receiver will receive `request.info * arc_ratio`.

```python
arc = Arc(from_node=<sender>, to_node=<receiver>,
          arc_ratio=['<sender_attr>: ratio'])
```

---

See 

- [Tutorial 03](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_03) -- *Design and Dispatch I/O*.
- [Tutorials 04a/04b](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_04) -- `extend_lib` in a full model.
