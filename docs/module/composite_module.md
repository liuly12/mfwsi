For a *physical system made of sub-systems* (e.g., a `RuralHydro` containing a list
of land units, each land unit containing a soil column, each soil column
containing a vegetation module), a flat `Module` lacks the required structural flexibility. Use
`CompositeModule`: modules nested inside modules.

There are two modes to nest composite modules.

### Fixed sub-modules

At design time, use these when you already know which sub-module the `CompositeModule`
will hold:

```python
template.add_attr("PerviousHRU", "state_vars", {"_class": "PerviousHRU", ...})
```

The framework resolves the class from `modulelib/`, instantiates it as a submodule that becomes an attribute of the composite module.

### Dynamic sub-modules

A family of modules that share a template but are resolved at runtime. Dynamic
sub-modules are the framework's answer to, for example, *"I don't know how many land units
until runtime"*: you pass the collection in as module configuration data, and
the template resolves each item's Python class and instantiates it. Declare them as:

```python
template.add_attr(
    attr_name='landunits',
    attr_type='state_vars', 
    attr_value={
        'family': 'rural_catchment.pervioushru',  # Target folder in modulelib to scan for available classes
        'default_items': [],            # Default data formats if the user provides no items
        'init_config_per_item': {},     # Shared initialization args applied to every item
        'items': [],                    # List of dicts defining the specific initialization args for each sub-modules
    })
```

**How dynamic lists work:**
When this module is instantiated, MFWSI scans the `family` directory. It then takes the user-provided `items` (or `default_items` if empty), merges in the shared `init_config_per_item`, and generates a list of class instances stored at `self.landunits`.

For example, when instantiating the `RuralHydro` composite module, a user can pass specific `landunits` as follows:

```python
rural_module = RuralHydro(
    ...,
    landunits=[
        {'_class': 'PerviousHRU', 'name': 'maize', 'area': 1.5},
        {'_class': 'PerviousHRU', 'name': 'wheat', 'area': 0.5}
    ]
)
```
This means the framework will look into the `rural_catchment.pervioushru` family, instantiate two independent `PerviousHRU` sub-modules with the specified names and areas, and store them in the list `rural_module.landunits`. Any shared parameters defined in `init_config_per_item` will be automatically applied to both instances.

**Remember** to always add your submodules as dependencies via `rural_template.dep_manager.register` (See [Module](module.md)). Otherwise, it will never recognize your submodules.

## Module & composite module design lifecycle

```text
ModuleBuilder.build(template)
    |  generates the class
    v
YourClass(**kwargs)
    |
    +-- __init__ runs
    |     +-- super().__init__()           <- Module base
    |     +-- attribute initialisation     <- from template
    |     +-- behaviour registration       <- from template
    |     +-- self._auto_resolve()         <- composite: instantiate submodules
    |     +-- initialisation_behaviours    <- your functions
    |
    +---> ready for run_behaviours()
```

---

See

- [Tutorial 01b](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials/tutorial_01) — designing a composite `RunoffGeneration` module.
- `examples/design_*.py` — individual modules at different fidelity levels developed using this same
  wrapping process.
