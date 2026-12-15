# FAQ

Getting started with a new framework takes time—especially for an integrated tool like MFWSI, which spans water and environmental modelling domains. To help you troubleshoot as you go, the FAQs below are organized by the workflow stage where issues typically arise.

If you encounter a bug or have suggestions, please open a [GitHub issue](https://github.com/liuly12/mfwsi/issues) or contact the developer directly. We are continuously working to make MFWSI easier and more convenient to use.

---

## 1 · Installation & Environment

**Q: `ImportError: libmf6.so: cannot open shared object file`.**

`libmf6` is the MODFLOW 6 native library. It's not bundled with the Python
packages. Download it from the [MODFLOW 6 releases page](https://github.com/MODFLOW-ORG/modflow6/releases)
and put it somewhere on your `PATH`, or point to it explicitly via
`_mf6_lib_path` in your config.

**Q: `ModuleNotFoundError: No module named 'pyswmm'`.**

Same: `pip install pyswmm`. It's only needed if you use `PySWMM` module in the modulelib.

---

## 2 · Module Design & Development

**Q: `ModuleNotFoundError: No module named 'modulelib.<category>.<name>'`.**

The module hasn't been built yet. Run the design script under
`examples/module_design/design_<name>.py`. If you are developing a new module, try to use these scripts as templates. It will produce
`src/modulelib/<category>/<name>/module.py`.

**Q: My `initialisation_behaviours` don't run.**

Check that the behaviour name isn't misspelled and appears in the generated
`module.py`. The generator embeds the list at `__init__` time; a typo in the
template silently produces an empty bucket.

**Q: Auxiliary behaviour runs when I didn't expect it to.**

It doesn't. Auxiliary behaviours never run automatically — only when another
behaviour calls them. If you're seeing execution, check your
`running_behaviours` list for a stray reference.

**Q: I need to add a parameter without rebuilding the module.**

You cannot modify an existing module directly within MFWSI. Instead, create a derived module by setting `base_class` to the original class name:

```python
template = ModuleTemplate(
    class_name='<NewClassName>',
    base_class='<ExistingClassName>',
    category='...',
)
```

The new module inherits all attributes and behaviours from the base class—you only need to define the additions or overrides. See [`design_gwtank.py`](https://github.com/liuly12/mfwsi/blob/main/examples/module_design/design_gwtank.py) for an example, where `GroundwaterTankExHead` is built on `GroundwaterTank`.

**Q: A MODFLOW 6 run crashes with `mfsim.nam` not found.**

`workspace:` must be an **absolute** path to a real MODFLOW 6 workspace — a
directory containing `mfsim.nam`, `gwf1.dis`, `gwf1.ic`, `gwf1.npf`, `gwf1.sto`,
and the boundary package files. See [Tutorial 04a](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_04) for a working example.

**Q: PySWMM subprocess dies silently.**

Several possible causes exist, but one common cause is **missing the `if __name__ == '__main__':` guard in your parent script**. On Windows (and with `spawn`-based multiprocessing), child processes re-import the parent script; without this guard, the subprocess may recursively re-run your model setup and crash silently. Move all model setup and execution code inside `if __name__ == '__main__':` and retry. See [Tutorial 04b](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_04) for a working example.

---

## 3 · I/O Communication

**Q: `no valid handler found for attribute 'X' from 'Y'`.**

An arc connects two nodes, but the receiving node's `_handler_lib` doesn't have a
`(Y, handler_name)` entry for attribute `X`. Check whether the shipped `io_lib.yaml` covers this combination (add via `extend_lib`).

**Q: A node has outputs but the receiver sees nothing.**

Check the following:

1. **Request/handler match.** Does the receiver's `_handler_lib` contain a `(sender_type, handler_name)` entry for the `target_attr`?
2. **Arc `exclude_requests_self_attr`.** Is the sender's `self_attr` being excluded on this arc?
3. **Handler compatibility.** Do the handler's `from_module_type` and `accepted_info_type` match the sender's request?

**Q: How do I see what a `DynamicFunction` is doing?**

Print it during a handler to verify:

```python
dynamic_function = DynamicFunction("""
    print(f'bound={bound_attr}, request.info={request.info}, aux={aux_attrs}')
    result = ...
""")
```

---

## 4 · Model Running & Inspecting Results

**Q: `results_*.parquet/json` does not show after `model.run()`.**

Check:

1. `_save_config` is present on at least one node.
2. `config.yaml`'s `output_dir` defines the folder of results to be saved.

---

## 5 · Contributing

**Q: How can I contribute a new module to the MFWSI module library?**

We would love to see more modules in MFWSI! If you have a module you would like to share, a good starting point is:

1. Write a design script under `examples/module_design/design_<name>.py`.
2. Add an `io_lib.yaml` next to the generated `module.py` to describe its external contracts.
3. Include a brief test in the design script that instantiates the module and runs one step.
4. If the module introduces a new concept, adding a short tutorial would be very helpful.
5. Open a GitHub issue or reach out to the developer to discuss including it in the official library.

**Q: How do I report or fix a bug in the framework?**

If something isn't working as expected, please feel free to open an issue describing the problem. If you would also like to submit a fix, a Pull Request is always welcome. As a small convention, we try to keep "one PR = one concept"—separating bug fixes and new features into different PRs makes reviewing much easier.

**Q: I have an idea for a new feature.**

We are always happy to hear new ideas! Please feel free to open a GitHub issue with the `enhancement` label. To help us understand it better, it would be great if you could describe:

- The use case (what problem would it help solve?)
- A rough idea of the API (how might users call it?)
- How it fits with the [architecture](architecture.md)?

MFWSI is still growing, and any thoughts or discussions that help make integrated modelling easier and more practical are warmly welcome.
