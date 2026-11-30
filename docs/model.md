# Building and Running a Model

> How standalone nodes become a runnable `Model`, and how that `Model` is driven through time. MFWSI exposes **two interchangeable ways to build** the same simulation — an imperative path driven by `Assembler` and `Model` calls, and a declarative path driven by a single `config.yaml`. Both converge on one orchestration layer and one `run()` loop.

Once the I/O contract of each module is designed (see `module.md`, `external_communication.md`), building a model is a fixed pipeline:

```text
load modules -> wrap into nodes (auto-load io_lib.yaml)
             -> (merge case-specific I/O with extend_lib)
             -> wire arcs -> fix running order -> initialize -> run
```

The two build styles differ only in how the first half of that pipeline is expressed. Pick either; the resulting `Model` is identical.

---

## Shared foundations

Both build styles rest on the same three primitives. Understand them once, reuse them in either path.

### The Assembler boundary — `create_node`

`Assembler.create_node(module, io_template=None, init_config=...)` wraps a computational module into a runtime **node** and decides where that node's I/O contracts come from. The `io_template` argument resolves three ways:

| `io_template` argument | resolved as |
|---|---|
| an `IOTemplate` instance | used directly |
| a `str` / `Path` | loaded from that YAML file |
| `None` (default) | auto-searches `io_lib.yaml` next to the module's `module.py` |

Passing `None` is what pulls in the module's **standard library** — every contract that ships with the module is present from the start, with no code. `init_config` carries the node's constructor / runtime settings (coordinates, what to persist, ...).

> Each node owns its **own** `io_manager` and its **own** live lib. Two nodes built from the same class hold **independent** libs, so extending one never touches the other.

### `extend_lib` — merging case-specific I/O into a loaded lib

Auto-loading `io_lib.yaml` installs only the *standard* contracts. When a study needs an extra request or handler that the stock library does not ship, `io_manager.extend_lib(extra_template)` merges it in — without redeclaring the standard contracts and without writing into the manager's private dicts.

`extend_lib` merges another `IOTemplate`'s declarations into the node's live lib using the **same key rules** the lib itself uses, with three guarantees:

| guarantee | behaviour |
|---|---|
| **add-only** | recurses only down to the `attr` level and writes leaf `(module_type, name)` keys one by one, so it never wipes a sibling subtree |
| **same-name warning** | if a leaf already holds a *different* object it `logger.warning`s before overwriting; re-adding the *same* object is silent, so idempotent reloads stay clean |
| **shared by reference** | `copy=False` by default — a lib shares references with its source `IOTemplate`; deep-copying handler templates would drag in compiled code, so it stays off unless requested |

Merging is a three-step loop:

```text
extend_lib(extra)        ->   model.initialize()        ->   save_lib_to_yaml(...)
 (merge into the lib)        (re-derive runnable            (persist extras back
                             templates from libs)            into io_lib.yaml)
```

After `save_lib_to_yaml`, the extras are baked into the module's `io_lib.yaml`, so the next build already carries them and the merge code can be dropped.

### What a `Model` does to its nodes

A `Model` does exactly three things to the nodes you hand it:

| call | role |
|---|---|
| `add_nodes(...)` | register nodes in the graph |
| `add_arcs(...)` | register arcs in the graph |
| `connect_arcs()` | bind every arc's sender <-> receiver and **(re)derive each node's runnable templates from its lib** — the *batched* form of the manual `prepare_step / run_behaviours / finalize_step` dispatch |
| `set_running_order([...])` | fix the per-timestep execution order |

Then `initialize()` makes everything concrete (idempotent: it re-derives templates from the libs, which is where any `extend_lib` extras bind), and `run()` advances time.

---

## Way 1 — Imperative (Assembler-driven)

Build the graph step by step in code. This is the most flexible form: you can branch, loop, and conditionally wire nodes.

```python
# 1. load the computational classes
ModA = find_class_in_modulelib('<ModuleTypeA>')
ModB = find_class_in_modulelib('<ModuleTypeB>')

# 2. instantiate modules and wrap each into a node (io_template=None -> auto-load io_lib.yaml)
node_a = Assembler.create_node(<mod_a>, io_template=None, init_config={...})
node_b = Assembler.create_node(<mod_b>, io_template=None, init_config={...})

# 3. (optional) merge case-specific I/O
node_b.io_manager.extend_lib(<extra IOTemplate>)

# 4. wire arcs and assemble the model
arcs = [Arc(node_b, node_a), ...]          # direction & request are carried by each Arc
model = Model(name='<name>')
model.add_nodes([node_a, node_b, ...])
model.add_arcs(arcs)
model.connect_arcs()
model.set_time_range('<t_start>', '<t_end>')
model.set_running_order(['a', 'b', ...])
model.run()
```

---

## Way 2 — Declarative (`config.yaml`)

The whole imperative build collapses into **one declarative file plus one call** (`build_nodes_arcs_from_yaml`). The file has a flat top level and a few block kinds:

| block | what it declares |
|---|---|
| `name` / `t_start` / `t_end` | model identity + simulation period |
| `running_order` | node execution order (must satisfy every enquire-before-consume edge) |
| `nodes.<id>` | `_module_type` (**required**) + `delta_t` + that module's business attributes, passed straight to the module constructor; omitting `io_template` => auto-load `io_lib.yaml` |
| `arcs` | pure topology: `{from_node, to_node, request, ratios, exclude_requests_self_attr}` |

A minimal skeleton:

```yaml
name: <model name>
t_start: "<YYYY-MM-DD>"
t_end:   "<YYYY-MM-DD>"
running_order: [<a>, <b>, <c>]

nodes:
  <a>:
    _module_type: <ModuleTypeA>
    delta_t: <seconds>
    <business attributes ...>
  <b>:
    _module_type: <ModuleTypeB>
    delta_t: <seconds>
    <business attributes ...>

arcs:
  - {from_node: <b>, to_node: <a>}          # enquire: b asks a
  - {from_node: <b>, to_node: <c>}          # notify: b pushes to c
```

```python
model = Model()
model.build_nodes_arcs_from_yaml('config.yaml')   # nodes + arcs + running_order in one call
# case extras are NOT part of the YAML build:
#   <node>.io_manager.extend_lib(<extra>)          # merge, exactly as in Way 1
model.initialize()    # connect_arcs(), set_time_range('<t_start>', '<t_end>'), set_running_order(['a', 'b', ...])
model.run()
```

> **Key constraint.** `build_nodes_arcs_from_yaml` always builds nodes with `io_template=None` (auto-load), so the YAML gives you **no slot** to pass extra templates at build time. The supported way to add case-specific I/O is *after* building, via `extend_lib` + `initialize()` — the same mechanism from Way 1. Once you call `save_lib_to_yaml`, those extras live in `io_lib.yaml` and the next YAML build carries them directly.

---

## Choosing between the two

| prefer imperative when | prefer declarative when |
|---|---|
| wiring is logic-driven or conditional | the configuration is the artefact you want to version / review |
| the node set is built programmatically (loops, sweeps) | runs must be reproducible from one file |
| rapid prototyping and debugging a single step | many near-identical runs share one topology |

The two compose freely: build the bulk of a graph declaratively, then extend it imperatively.

---

## Saving and inspecting results

Both build paths share one result pipeline: a node *declares* what to keep at build time,
`model.run()` writes every declared variable to a result file, and inspection is just that
file read back.

### Declaring what to keep -- `save_config`

A node persists selected state through a `save_config` mapping

```text
{variable: (t_start, t_end, stride)}
```

- **`variable`** -- a state attribute on the module worth keeping (e.g. `'outflow'`, `'recharge'`).
- **`t_start`, `t_end`** -- the recording window; outside it the variable is not sampled.
- **`stride`** -- how often to sample inside the window (`1` = every step, `2` = every other step, ...).

Only the listed variables are recorded; the run loop does no bookkeeping of its own. The
same mapping is supplied in two interchangeable forms -- one per build path:

| build path | where it is written | field name |
|---|---|---|
| Way 1 (imperative) | inside `create_node(..., init_config=...)` | `save_config` |
| Way 2 (declarative) | under each node block in `config.yaml` | `_save_config` |

```python
# Way 1 - save_config as a key inside init_config
node = Assembler.create_node(
    mod, io_template=None,
    init_config={'save_config': {'<var_a>': (t_start, t_end, 1),
                                 '<var_b>': (t_start, t_end, 1)}},
)
```

```yaml
# Way 2 - _save_config under the node block in config.yaml
nodes:
  <id>:
    _module_type: <ModuleType>
    delta_t: <seconds>
    _save_config:
      <var_a>: ["<YYYY-MM-DD>", "<YYYY-MM-DD>", 1]
      <var_b>: ["<YYYY-MM-DD>", "<YYYY-MM-DD>", 1]
```

Both forms carry the identical `{variable: (t_start, t_end, stride)}` contract; only the
field name (`save_config` vs `_save_config`) and the date encoding differ.

### Reading results back -- Parquet + JSON

Once `model.run()` finishes, every declared variable from every node lands in files named
after the model (e.g. `results_<model_name>.parquet` / `results_<model_name>.json`). The
result is split into **two files by value shape**:

| file | holds | shape |
|---|---|---|
| `results_<model_name>.parquet` | **scalar** time series | one row per `(node, variable, time)` with a `value` column |
| `results_<model_name>.json` | **non-scalar** values (arrays / spatial fields / dicts) | keyed by `(node, variable, time)` |

A scalar series is recovered from the Parquet by filtering `node` + `variable` and indexing
on `time`; non-scalar values are recovered from the JSON with the same keys.

```python
# inspect time - read the single Parquet back as a tidy long table
import pandas as pd
df = pd.read_parquet(f'results_{model_name}.parquet')
df['time'] = pd.to_datetime(df['time'])

def series_of(node, var):
    return (df[(df['node'] == node) & (df['variable'] == var)]
            .set_index('time')['value'])
```

Because results live in tidy structures keyed by `node` / `variable`, adding an output is
only a `save_config` / `_save_config` edit on the owning node -- the plotting and downstream
checks never change.

---


## Common pitfalls

- **Editing the lib must happens before `connect_arcs()`** — extras merged with `extend_lib` become runnable templates only after ` connect_arcs ()` re-derives them.
- **Assuming same-class nodes share a lib** — they do not; each node owns an independent lib, so extend every node that needs the extra.
- **Expecting `config.yaml` to carry extras** — it cannot; add case-specific I/O with `extend_lib` after the build, then persist with `save_lib_to_yaml`.
- **Auto-load miss** — `io_template=None` requires an `io_lib.yaml` next to the module's `module.py`; without it the node has no standard contracts.

---

## See

- Tutorial 05
