

\# MFWSI — Multi-Fidelity Water System Integration



!\[Python](https://img.shields.io/badge/python-3.10%2B-blue)

!\[License: MIT](https://img.shields.io/badge/License-MIT-green.svg)

!\[Status](https://img.shields.io/badge/status-alpha-orange)



\*\*MFWSI\*\* is a modular simulation framework for \*\*multi-fidelity water-system modelling\*\*.

It lets you couple heterogeneous hydrological / hydraulic / hydrogeological models

across water systems behind a single, declarative orchestration layer, and swap one for another

\*\*without touching the coupling skeleton\*\*.



If you have ever tried to bolt a lumped catchment model to a finite-difference groundwater

solver and to a SWMM storm sewer, you know the pain. MFWSI exists to facilitate this process.



\---



\## Why MFWSI?



Most integrated water models are either:



\- \*\*Monolithic\*\* — one big script that hard-codes the coupling, so replacing one compartment

&#x20; means rewriting the whole pipeline; or

\- \*\*Ad-hoc\*\* — a graveyard of `pd.read\_csv` + `np.interp` + unit-conversion bugs stitched

&#x20; together with hope.



MFWSI is derived based on the Water System Integration Modelling Framework (WSIMOD). WSIMOD

can couple catchment-scale modules with middle-fidelity mass balance features. It is then

expanded with the following features to make the model coupling adapt to multi-fidelity, which

is of great need in integrated water management to balance both the needs for system-level

interactions and subsystem details for subsystem stakeholders.



| Feature | What it means |

|---|---|

| \*\*Generic module template\*\* | Separate computation from communication so that switching one module won't impact the rest. |

| \*\*Message-passing interfaces\*\* | Tailored for internal and external communications. |

| \*\*Multi-timestep by design\*\* | Every node has its own `delta\_t`; the scheduler derives the global hybrid step. Nested sub-step solvers (SWMM, MODFLOW 6) plug in natively. |

| \*\*Fidelity switching workflow\*\* | Swap a compartment's model at runtime without editing the coupling skeleton. |



\---



\## What's in the box?



\*\*Fidelity spectrum\*\* — pick the cheapest tool that answers your question, then upgrade when

you need to:



| Compartment | Low fidelity | Mid | High |

|---|---|---|---|

| Groundwater | `RoutingTank` (linear reservoir) | `GroundwaterTank` / `GroundwaterTankExHead` | `GW\_MF6` (MODFLOW 6) |

| River | `RoutingTank` | `RiverMuskingum` | — |

| Storm sewer | `RoutingTank` | — | `PySWMM\_Module` (SWMM 5) |

| Catchment | `RoutingTank` | `RuralHydro`, `UrbanHydro`, `WWTP` | — |



Plus `DataStorage` as a passive time-series provider and `OpenSurfaceTank` as a generic

storage element.



\---



\## Install



```bash

git clone https://github.com/<your-org>/mfwsi.git

cd mfwsi

pip install -e .

```



\---



\## Citation



If you use MFWSI in academic work, please cite:



```bibtex

@software{mfwsi,

&#x20; title  = {MFWSI: Multi-Fidelity Water System Integration},

&#x20; author = {<Your name>},

&#x20; year   = {2025},

&#x20; url    = {https://github.com/<your-org>/mfwsi}

}

```



\*(Placeholder — will update on first tagged release.)\*



\---



\## Status



MFWSI is alpha — the core architecture is stable, the module library is growing, and APIs may

still change. It is currently developed by Leyang Liu on his own, but he dedicates all his

efforts to making it usable. Feedback and contributions are very welcome.



\---



\## License



MIT © 2025 <Your name>

