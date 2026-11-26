\# MFWSI — Multi-Fidelity Water System Integration



\[!\[Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org)

\[!\[License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

\[!\[Status](https://img.shields.io/badge/status-alpha-orange)]()



\*\*MFWSI\*\* is a modular simulation framework for \*\*multi-fidelity water-system modelling\*\*.

It lets you couple heterogeneous hydrological / hydraulic / hydrogeological models

— from a 3-line linear reservoir to a full MODFLOW 6 simulation — behind a single,

declarative orchestration layer, and swap one for another \*\*without touching the

coupling skeleton\*\*.



If you have ever tried to bolt a lumped catchment model to a finite-difference

groundwater solver and to a SWMM storm sewer, you know the pain. MFWSI exists to

make that pain go away.



\---



\## Why MFWSI?



Most integrated water models are either:



\- \*\*Monolithic\*\* — one big script that hard-codes the coupling, so replacing one

&#x20; compartment means rewriting the whole pipeline; or

\- \*\*Ad-hoc\*\* — a graveyard of `pd.read\_csv` + `np.interp` + unit-conversion bugs

&#x20; stitched together with hope.



MFWSI is a middle ground:



| Feature | What it means |

|---|---|

| \*\*Type-driven coupling\*\* | Arcs bind by module \*type\*, not by hard-coded references. Swap `RoutingTank` → `GW\_MF6` in `config.yaml`; the rest is untouched. |

| \*\*Declarative YAML orchestration\*\* | A whole catchment is a `config.yaml` (nodes + arcs + running order). Programmatic API stays for dynamic cases. |

| \*\*Multi-timestep by design\*\* | Every node has its own `delta\_t`; the scheduler derives the global hybrid step. Nested sub-step solvers (SWMM, MODFLOW 6) plug in natively. |

| \*\*Auto-bound IO contracts\*\* | Each module ships an `io\_lib.yaml`. Arcs bind requests ↔ handlers automatically; extend-lib covers case-specific I/O. |

| \*\*Hot-swappable dependencies\*\* | `DynamicFunction` + `DependencyManager` let you redefine behaviour from strings, with a per-function dependency registry. |

| \*\*Serialisable by construction\*\* | Templates, modules, and IO libraries round-trip through YAML without losing bound methods, tuples, or nested objects. |



\---



\## What's in the box?



\*\*Fidelity spectrum\*\* — pick the cheapest tool that answers your question, then

upgrade when you need to:



| Compartment | Low fidelity | Mid | High |

|---|---|---|---|

| Groundwater | `RoutingTank` (linear reservoir) | `GroundwaterTank` / `GroundwaterTankExHead` | `GW\_MF6` (MODFLOW 6) |

| River | `RoutingTank` | `RiverMuskingum` | — |

| Storm sewer | `RoutingTank` | — | `PySWMM\_Module` (SWMM 5) |

| Catchment | `RoutingTank` | `RuralHydro`, `UrbanHydro`, `WWTP` | — |



Plus `DataStorage` as a passive time-series provider and `OpenSurfaceTank` as a

generic storage element.



\---



\## Install



```bash

git clone https://github.com/<your-org>/mfwsi.git

cd mfwsi

pip install -e .



Citation

If you use MFWSI in academic work, please cite:



bibtex

@software{mfwsi,

&#x20; title  = {MFWSI: Multi-Fidelity Water System Integration},

&#x20; author = {<Your name>},

&#x20; year   = {2025},

&#x20; url    = {https://github.com/<your-org>/mfwsi}

}

(Placeholder — will update on first tagged release.)



Status

MFWSI is alpha — the core architecture is stable, the module library is

growing, and APIs may still change. Feedback and contributions are very welcome.

See CONTRIBUTING.md for how to get involved.



License

MIT © 2025 <Your name>

