# MFWSI — Multi-Fidelity Water System Integration

[![PyPI version](https://img.shields.io/pypi/v/mfwsi.svg)](https://pypi.org/project/mfwsi/)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://liuly12.github.io/mfwsi/)

**MFWSI** is a modular simulation framework for **multi-fidelity water-system modelling**. 
Fidelity is the degree of realism with which real-world processes are represented (Razavi et al., 2012). If you have ever tried to couple a lumped catchment model, a finite-difference groundwater solver, and a SWMM storm sewer, you know the integration pain. MFWSI exists to facilitate this: it lets you couple hydrological, hydraulic, and hydrogeological models of various fidelity levels, and **swap one for another without touching the coupling skeleton**.

---

## Why multi-fidelity?

Different water management sectors prefer different model fidelities:
- **Groundwater managers** use high-fidelity **MODFLOW** for head distributions.
- **Urban drainage operators** use high-fidelity **SWMM** for stormwater.
- **Catchment planners** use middle-fidelity models like **HBV** for budgets.
- **Environmental regulators** may use low-fidelity **machine learning** predictors.

Fixing a subsystem’s fidelity creates a dilemma in integrated management: it may provide too detailed or too coarse information for cross-sector coordination. To facilitate genuine system-level decision-making, integrated tools must accommodate diverse fidelity requirements by allowing modules to be inserted or switched as needs evolve.

MFWSI provides a **plug-and-play architecture** that meets this need without forcing you to rewrite the coupling logic.

---

## How MFWSI works

MFWSI is derived from the Water System Integration Modelling Framework ([WSIMOD](https://github.com/ImperialCollegeLondon/wsi)) and expanded with the following core features:

| Feature | What it means |
|---|---|
| **Generic module template** | Decouples computation from communication, ensuring that swapping one module won't break the system. |
| **Message-passing interfaces** | Provides standardized I/O contracts for seamless internal and external data exchange. |
| **Multi-timestep orchestration** | Each module has its own `delta_t`; the scheduler automatically derives the global hybrid step for transparent cross-timestep communication. |
| **Fidelity switching workflow** | A standardized procedure to swap a subsystem's model. |

---

## Built-in Module Library

We are building a preliminary **fidelity hierarchy** covering common water system modules:

| Subsystems | Low fidelity | Mid fidelity | High fidelity |
|---|---|---|---|
| Groundwater | — | `GroundwaterTank` | `GW_MF6` (MODFLOW 6) |
| Land | — | `Soil`, `HRU` | — |
| River | — | `RiverMuskingum` | — |
| Storm sewer | — | `Sewer` | `PySWMM` (SWMM 5) |
| Catchment | `MLP` | `RuralHydro`, `UrbanHydro`, `WWTP` | — |

We are actively expanding the module library. Contributions of your favoured subsystem modules are highly encouraged!

---

## Install

```bash
# Install via PyPI (recommended)
pip install mfwsi

# Or install from source for development
git clone https://github.com/liuly12/mfwsi.git
cd mfwsi
pip install -e .
```
---

## Documentation & Tutorial

- **Full documentation:** https://liuly12.github.io/mfwsi/
- **Tutorials:** Check out the `examples/tutorials/ folder` for step-by-step Jupyter Notebooks (from building your first module to multi-fidelity catchment coupling).

---

## Status & Contributing

MFWSI is under active development. The core architecture is stable, but user-friendly mechanisms and the module library are continuously growing.

Currently maintained by [Leyang Liu]((https://github.com/liuly12)). Feedback, bug reports, and pull requests are highly welcome! Please open a GitHub issue to start a discussion.

---

## Citation

If you use MFWSI in academic work, please cite:

```bibtex
@software{mfwsi,
  title  = {MFWSI: Multi-Fidelity Water System Integration},
  author = {Leyang Liu},
  year   = {2026},
  url    = {https://github.com/liuly12/mfwsi}
}
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
Copyright (c) 2025-2026 Leyang Liu.