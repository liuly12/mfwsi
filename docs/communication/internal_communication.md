# Internal Communication

> How data moves **inside** a composite module — from one child submodule to another over the module's **bulletin board**.

Within a **composite module**, the submodules exchange data through a shared **bulletin board**, and they never reach into each other directly. 
---

## The bulletin board

The bulletin board is a shared, in-memory registry owned by the composite module.
A submodule puts a value on it (**publish**) and another child reads it back (**acquire**). Messages flow **point-to-point between named board keys**, so coupling stays direct and cheap — there is no central broker, queue, or copy step.

```text
        child A                bulletin board                child B
   publish(key, val)  ──────►   { key : value, ... }   ──────►  acquire(key)
```

---

## How it works

(1) Design: register subscribing keys

A child declares what it needs with a **subscribing key** — a mapping of the form

```python
acquire_keys = { ('<source_module>', '<board_key>'): '<submodule_input_attr>' }
```

The **key** names the *source* (the module that will publish, and the board key it publishes under); the **value** names the *child's own input attribute* that should receive it. Read it as: *"before I run, acquire the value published under that board key into this attribute of mine."*

---

(2) Initialisation: wiring the board

At **initialisation** the composite module collects every subscribing key declared by its submodules and notifies the corresponding source submodules which of their attributes are required and must be published to the board. 

```text
   (a) declare            (b) initialise                 (c) run (per step)
 child.input.subscribe  →  collect all acquire_keys  →   in running order:
   ('HRU','surface_runoff')  → notify sources: "publish    each child acquires,
                              surface_runoff"               routes, publishes
```

---

(2) Runtime: facilitated through running order

At runtime the composite steps its submodule in a **user-specified running order**. Each submodule, when its turn comes, first **acquires** its inputs from the board, then runs its behaviours, then **publishes** its outputs. 
This running order can hybrid submodules with a `module:<name>` entry with the parent's own behaviours. This often happens when outputs cannot be used directly. Sometimes a published value is not, by itself, what a downstream submodule needs. In this case insert an extra **running behaviour** of the composite: it acquires the raw outputs from the board, processes them (e.g. sums them), and republishes the result under a **new board key** for downstream children to acquire.

```text
Parent_running_behaviour_1 
module:submodule_1 
module:submodule_2 
Parent_running_behaviour_2 
```

---

## Common pitfalls

- **Direct cross-submodule references.** submodules may only communicate through the board; reaching into a submodule or directly call a submodule’s behaviour in a composite module behaviour breaks the non-invasive rule. We are currently developing some mechanisms to identify and discourage this development method.

---

## See Tutorial 01b 
— *Design a Composite Module* (the worked example above, end to end) for a comprehensive example.

