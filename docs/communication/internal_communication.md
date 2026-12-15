# Internal Communication

> How data moves **inside** a composite module from one submodule to another over the module's **bulletin board**.

---

## The bulletin board

The bulletin board is a shared registry owned by the composite module.
A submodule puts a value on it (**publish**) and another submodule/the composite module itself reads it back (**acquire**). Messages flow **point-to-point between named board keys**, so coupling stays direct and cheap, without central broker, queue, or copy step.

```text
        submodule A                bulletin board                submodule B
   publish(key, val)  ──────►   { key : value, ... }   ──────►  acquire(key)
```

---

## How it works

### (1) Design: register subscribing keys

A submodule uses `acquire_keys` to map an external data source to its own input. When adding a submodule as an attribute of a composite module:

```python
template.add_attr("<attr_name>", "<attr_type>",
       {"_class": "<submodule_class_name>", 
        ...,
        "acquire_keys" : { ('<source_module>', '<tag>'): '<submodule_input_attr>' }
})
```

- **Where does the data come from?** Look at the key `(source_module, tag)`. It specifies exactly which submodule published the data, and under what tag you should look it up on the bulletin board.

- **Where does the data go?** Look at the value `submodule_input_attr`. This is the attribute on the acquiring submodule that will receive the data.

> Read it as: *"Acquire the data with the `tag` published by `source_module`, and set it as my `submodule_input_attr`."*

---

### (2) Initialisation: wiring the board

At **initialisation**, the `CompositeModule` binds the "Subscribers" to the "Publishers" before the simulation starts. 

It performs two key actions:

1. **Collect**: Scans all submodules and gathers all the `acquire_keys`.

2. **Inform**: Alerts the corresponding source modules exactly which of their attributes are acquired, ensuring they will be published to the bulletin board during the run.

---

### (3) Runtime: facilitated through running order

At runtime, the `CompositeModule` executes its submodules according to the **user-specified running order**. When a submodule's turn comes, it follows a strict lifecycle: **acquire** inputs from the board, **run** its behaviours, and **publish** outputs back to the board.

**Interleaving Composite Module's Behaviours**
Sometimes, a published value is not immediately usable by a downstream submodule (e.g., it needs to be summed, averaged, or unit-converted). To handle this, the running order allows you to interleave the composite module's own running behaviours with its submodules. 

The interleaved behaviour can acquire raw outputs from the board, process them, and republish the result under a **new board key** (specified within the interleaved behaviour using `self.publish()`).

**Execution Syntax**
In the running order list, a submodule (referenced as the [CompositeModule's attribute](../module/composite_module.md) defined in `template.add_attr`) is prefixed with `module:`, while the composite module's own behaviours use just their function name:

```python
template.set_running_behaviour_order([
    CompositeModule_running_behaviour1,
    module:submodule1,
    module:submodule2,
    CompositeModule_running_behaviour2
])
```

---

## Cautions

- **Direct cross-submodule references.** Submodules must only communicate through the bulletin board. Accidentally accessing a submodule's attributes or directly calling its behaviours breaks the non-invasive design rule. We are currently developing built-in mechanisms to detect and prevent such accidental coupling during module development.

---

## See [Tutorial 01b](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_01) 
— *Design a Composite Module* for a comprehensive example.

