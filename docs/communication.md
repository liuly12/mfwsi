\# Communication — Internal and External

> How data flows inside a module, and how it flows between modules.

There are two distinct communication paths in MFWSI, and they use totally
different machinery. Confusing them is the #1 source of bugs.

| | \*\*Internal\*\* | \*\*External\*\* |
|---|---|---|
| Between whom | submodules within a composite module | between different modules |
| Mechanism | `self.<attr>` (shared instance state) | `IOManager` + arcs + requests-handlers |
| Declared by | when design or nodes in 'config.yaml' | `io\_lib.yaml` + arcs in `config.yaml` |
| Runs when | Inside one `run\_behaviours()` call | `prepare\_step` before a module runs and `finalize\_step` after a module runs |


