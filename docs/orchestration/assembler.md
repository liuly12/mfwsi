### The Assembler

`Assembler.create_node(module, io_template=None, init_config=...)` wraps a module into a runtime **node** with a specified I/O setting. The `io_template` argument resolves three ways:

| `io_template` argument | resolved as |
|---|---|
| an `IOTemplate` instance | used directly |
| a `str` / `Path` | loaded from that YAML file |
| `None` (default) | auto-searches `io_lib.yaml` next to the module's `module.py` |

`init_config` is a dictionary containing administrative settings for the node. It currently supports two specific keys:

- `x` and `y`: Spatial coordinates for visualising the model topology.
- `save_config`: A dictionary defining which variables to persist and at what time intervals.

> Each node owns its **own** `io_manager` and its **own** live lib. Two nodes built from the same class hold **independent** libs, so extending one never touches the other.

### Declaring what to save

A node can save its attribute values through a `save_config` mapping

```text
{variable: (t_start, t_end, stride)}
```

- **`variable`** -- an attribute on the module to be saved (e.g. `'outflow'`, `'recharge'`).
- **`t_start`, `t_end`** -- the saving window; outside it the variable is not saved.
- **`stride`** -- how often to save inside the window (`1` = every step, `2` = every other step, ...).

```python
# save_config as a key inside init_config
node = Assembler.create_node(
    mod, io_template=None,
    init_config={'save_config': {'<var_a>': (t_start, t_end, 1),
                                 '<var_b>': (t_start, t_end, 1)}},
)
```

Alternatively, it can be set as in config.yaml. See [Build a model](model.md)
