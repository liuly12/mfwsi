# Building and Running a Model

> How standalone nodes become a runnable `Model`, and how that `Model` is driven through time. MFWSI exposes **two interchangeable ways to build** the same simulation — an imperative path driven by `Assembler` and `Model` calls, and a declarative path driven by a single `config.yaml`. Both converge on one orchestration layer and one `run()` call.

Once the IOManager of each module is designed, building a model is a fixed pipeline:

```text
load modules -> wrap into nodes (auto-load io_lib.yaml)
             -> wire arcs -> fix running order -> set running time span -> run
```

The two build styles differ only in how the first half of that pipeline is expressed. Pick either; the resulting `Model` should be identical.

---

### What a `Model` does?

A `Model` does exactly three things to the nodes you hand it:

| call | role |
|---|---|
| `add_nodes(...)` | register nodes |
| `add_arcs(...)` | register arcs |
| `connect_arcs()` | bind every arc's sender <-> receiver and load each pair of node's applicable requests-handlers from its lib |
| `set_running_time([...])` | fix the start and end running time |
| `set_running_order([...])` | fix the per-timestep execution order |

---

## Way 1 — Imperative

Build the model step by step in code.

```python
# 1. load the computational classes
ModA = find_class_in_modulelib('<ModuleTypeA>')
ModB = find_class_in_modulelib('<ModuleTypeB>')

# 2. instantiate modules and wrap each into a node (io_template=None -> auto-load io_lib.yaml)
node_a = Assembler.create_node(<mod_a>, io_template=None, init_config={...})
node_b = Assembler.create_node(<mod_b>, io_template=None, init_config={...})

# 4. wire arcs and assemble the model
arcs = [Arc(node_b, node_a), ...]
model = Model(name='<name>')
model.add_nodes([node_a, node_b, ...])
model.add_arcs(arcs)
model.connect_arcs()
model.set_time_range('<t_start>', '<t_end>')
model.set_running_order(['a', 'b', ...])
model.run()
```

---

## Way 2 — Declarative

The whole imperative build collapses into one declarative `config.yaml` file:

| block | what it declares |
|---|---|
| `name` / `t_start` / `t_end` | model identity + simulation period |
| `running_order` | node execution order (must satisfy every enquire-before-consume edge) |
| `nodes` | `_module_type` + all the attributes passed to instantiate a module; auto-load `io_lib.yaml` |
| `arcs` | all the attributes passed to instantiate an arc |
| `output_dir` | direction for saving results |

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
    <attributes ...>
  <b>:
    _module_type: <ModuleTypeB>
    delta_t: <seconds>
    <attributes ...>

arcs:
  - {from_node: <b>, to_node: <a>}
  - {from_node: <b>, to_node: <c>}
```

```python
model = Model()
model.build_nodes_arcs_from_yaml('config.yaml')   # nodes + arcs + running_order in one call
model.initialize()    # connect_arcs(), set_time_range('<t_start>', '<t_end>'), set_running_order(['a', 'b', ...])
model.run()
```

> **Key constraint.** `build_nodes_arcs_from_yaml` always builds nodes with `io_template=None` (auto-load), so the YAML gives you **no slot** to pass extra templates at build time. The supported way to add case-specific I/O is between building and initialize, via `extend_lib`. See [fidelity switching page](../fidelity_switching.md)

---

### Reading results -- Parquet + JSON

Once `model.run()` finishes, every declared variable from every node is saved in files named
after the model (i.e. `results_<model_name>.parquet` / `results_<model_name>.json` stored in the output direction specified in config.yaml). The
result is split into **two files by value shape**:

| file | holds | shape |
|---|---|---|
| `results_<model_name>.parquet` | **scalar** time series | `node, variable, time, value` columns |
| `results_<model_name>.json` | **non-scalar** values (arrays / spatial fields / dicts) | keyed by `(node, variable, time)` |

A scalar series is recovered from the Parquet by filtering `node` + `variable` and indexing
on `time`; non-scalar values are recovered from the JSON with the same keys.

```python
# read the single Parquet back as a tidy long table
import pandas as pd
df = pd.read_parquet(f'results_{model_name}.parquet')
df['time'] = pd.to_datetime(df['time'])

def series_of(node, var):
    return (df[(df['node'] == node) & (df['variable'] == var)]
            .set_index('time')['value'])
```

---

See

- [Tutorial 03](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_03) for building example models through these two paths.