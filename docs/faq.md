# FAQ

Organised by the stage of the MFWSI workflow where the issue typically surfaces.

---

## 1 · Installation & Environment

**Q: `pip install -e .` fails with `ModuleNotFoundError: No module named 'modulelib'`.**

You need to run it from the repo root (the directory containing `setup.py`).
`modulelib` lives under `src/`, and the editable install expects the repo layout.

**Q: `ImportError: libmf6.so: cannot open shared object file`.**

`libmf6` is the MODFLOW 6 native library. It's not bundled with the Python
packages. Download it from the [MODFLOW 6 releases page](https://github.com/MODFLOW-ORG/modflow6/releases)
and put it somewhere on your `PATH`, or point to it explicitly via
`_mf6_lib_path` in your config.

**Q: `ModuleNotFoundError: No module named 'pyswmm'`.**

Same: `pip install pyswmm`. It's only needed if you use `PySWMM_Module`.

---

## 2 · Module Design & Development

**Q: `ModuleNotFoundError: No module named 'modulelib.<category>.<name>'`.**

The module hasn't been built yet. Run the design script under
`examples/module_design/design_<name>.py`. It produces
`src/modulelib/<category>/<name>/module.py`.

**Q: `TypeError: _default_preprocessor() missing 1 required positional argument: 'attr_records'`.**

An unbound default preprocessor was restored from io_lib.yaml and set as an
instance attribute. This is a serialization/rebinding issue — see
`TemplateBase._resolve_loaded_value` and `_rebindable_attrs`. If you see this,
check whether your `TemplateBase` / `RequestTemplate` subclasses declare
`_rebindable_attrs = ('preprocessor', 'postprocessor')`.

**Q: My `initialisation_behaviours` don't run.**

Check that the behaviour name isn't misspelled and appears in the generated
`module.py`. The generator embeds the list at `__init__` time; a typo in the
template silently produces an empty bucket.

**Q: Auxiliary behaviour runs when I didn't expect it to.**

It doesn't. Auxiliary behaviours never run automatically — only when another
behaviour calls them. If you're seeing execution, check your
`running_behaviours` list for a stray reference.

**Q: I need to add a parameter without rebuilding the module.**

You can't — parameters are part of the class's `__init__` signature. For
case-specific values that aren't true parameters, use `state_vars` and set them
post-construction.

**Q: A MODFLOW 6 run crashes with `mfsim.nam` not found.**

`workspace:` must be an **absolute** path to a real MODFLOW 6 workspace — a
directory containing `mfsim.nam`, `gwf1.dis`, `gwf1.ic`, `gwf1.npf`, `gwf1.sto`,
and the boundary package files. See Tutorial 04 for a working example.

**Q: PySWMM subprocess dies silently (`Empty` on `res_queue.get`).**

Several possible causes:

- `import pyswmm` in `module.py`'s top level fails in the child's environment.
  Fix: remove `pyswmm` from `dep_manager.register` so it's not imported at
  module top level; import it only inside the subprocess entry function.
- `mp.spawn` reload of `__main__` fails in Jupyter / Spyder. Fix: run the
  driving script from a `.py` file, not a notebook.
- The INP file references a missing DLL (e.g. `swmm5.dll`). Fix: `pyswmm`
  usually bundles it; check `pyswmm.__file__`'s parent directory.

Add diagnostics: in `_start_subprocess`, print `self._process.pid`,
`self._process.exitcode` after `self._process.start()` and `time.sleep(2)`. If
`exitcode` is non-`None` before the 60 s timeout, the child crashed with the
given code.

---

## 3 · I/O & Communication

**Q: `no valid handler found for attribute 'X' from 'Y'`.**

An arc connects two nodes, but the receiving node's `_handler_lib` doesn't have a
`(Y, handler_name)` entry for attribute `X`. Either:

- the shipped `io_lib.yaml` doesn't cover this combination (add via `extend_lib`), or
- the arc's `exclude_requests_self_attr` is excluding it unintentionally.

Inspect with:

```python
print(receiver.io_manager._handler_lib.get('X', {}))
```

**Q: A node has outputs but the receiver sees nothing.**

Two things to check, in order:

1. **Request/handler match.** Does the receiver's `_handler_lib` have a
   `(sender_type, handler_name)` entry for the `target_attr`?
2. **`exclude_requests_self_attr`.** Is the sender's `self_attr` being excluded
   on this arc?

```python
# inspect sender's outgoing requests
for req_type, by_attr in sender.io_manager._request_lib.items():
    for attr, by_key in by_attr.items():
        print(req_type, attr, list(by_key.keys()))

# inspect receiver's handlers
for attr, by_key in receiver.io_manager._handler_lib.items():
    print(attr, list(by_key.keys()))
```

The `(sender_type, name)` pairs must have a common key.

**Q: How do I see what a `DynamicFunction` is doing?**

Print it during a handler:

```python
dynamic_function = DynamicFunction("""
    print(f'bound={bound_attr}, request.info={request.info}, aux={aux_attrs}')
    result = ...
""")
```

`print` inside a `DynamicFunction` goes to stdout, visible during simulation.

---

## 4 · Model Assembly & Orchestration

**Q: I changed `delta_t` on one node and now the simulation is 100× slower.**

The scheduler uses the GCD of all `delta_t`s. If one node has `delta_t = 60` and
the rest have `86400`, `hybrid_time_step = 60`, and the simulation advances 1440
steps per day instead of one. **Set every `delta_t` to the same value** at the
coupling layer.

**Q: `ValueError: Unrecognized string time format: 2025-06-01T00:00:00`.**

The framework's `parse_datetime` may not support ISO 8601 with the `T` separator
on your version. Use `YYYY-MM-DD HH:MM:SS` (space, not `T`) in YAML. To fix
permanently, add `datetime.fromisoformat` early in `parse_datetime`.

---

## 5 · Running & Inspecting Results

**Q: `results_*.parquet` is empty after `model.run()`.**

Check three things:

1. `_save_config` is present on at least one node.
2. The attributes listed in `_save_config` are scalars. Lists, dicts, and
   ndarrays can't be written to a parquet cell — they either get silently
   skipped or routed to the JSON file.
3. `_results` on the node is non-empty after the run:

```python
print({n: {k: len(v) for k, v in node._results.items()}
       for n, node in model.nodes.items()})
```

If `_results` is empty, `add_save_target` was never called (check `_save_config`
propagated from YAML to node), or the time window in `_save_config` doesn't
overlap the simulation.

---

## 6 · Contributing

**Q: How do I add a new module to the library?**

1. Write a design script under `examples/module_design/design_<name>.py`.
2. Use `ModuleTemplate` + `ModuleBuilder.build(template, is_temp=False)`.
3. Add an `io_lib.yaml` next to the generated `module.py` describing its
   external contracts.
4. Add a test under `tests/` that instantiates and runs one step.
5. Add a tutorial if it illustrates a new concept.

**Q: How do I fix a bug in the framework?**

Open an issue first describing the bug, then submit a PR. The project uses
the convention "one PR = one concept" — bugfixes and features in separate PRs.

**Q: I have an idea for a new feature.**

Open a GitHub issue with the `enhancement` label. Describe:

- The use case (what problem does it solve?)
- The proposed API (how would users call it?)
- Whether it breaks the four-layer architecture (see `docs/architecture.md`)

Discuss before implementing — architecture changes need sign-off from maintainers.

**Q: How do I report a documentation bug?**

Same: open an issue with the `documentation` label. Be specific — paste the
offending paragraph and say what's wrong.

---

## See also

- `docs/getting_started.md`
- `docs/architecture.md`
- `docs/communication.md` — for I/O debugging tips

