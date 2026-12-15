# External Communication

> How data moves **between nodes** across directed **arcs**, carried by **requests** and resolved by **handlers**, all administered by each node's **`IOManager`**.

---

## Connecting nodes -- arcs

Between nodes (= instantiated module + IOManager (See [how to assemble a node](../../orchestration/assembler.md))), all communication goes through **arcs**. An arc is a directed edge demonstrating a *matching typology* and a *router* for passing messages.

```python
arc = Arc(from_node=<sender>, to_node=<receiver>)   # from -> to = request direction
```

> **Be careful about the arc direction.** `from_node` must always be the node that actively sends the message out. A reversed arc will leave message unable to sent in without warnings.