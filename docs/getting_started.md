# Getting Started

Welcome to MFWSI! This guide will help you install the framework and point you to the best resources to start building your multi-fidelity water system models.

## 1. Installation

MFWSI requires Python 3.10 or higher.

```bash
pip install mfwsi
```

> **Note:** High-fidelity modules in the modulelib like `GW_MF6` and `PySWMM` wrap external engines. If you plan to use them, you will also need to install their dependencies:
>
> ```bash
> pip install flopy modflowapi pyswmm
> ```

## 2. The Best Way to Learn: Tutorials

To avoid the trap where you run code without understanding it, we highly recommend starting directly with our step-by-step Jupyter Notebooks.

They are designed to guide you from the ground up, explaining not just *how* to write the code, but *why* the framework is designed that way.

👉 [**Explore the Tutorials Folder**](https://github.com/liuly12/mfwsi/tree/main/examples/tutorials)

Here is the recommended learning path:

1.  **Tutorial 01a Your First Module:** Learn how to define a simple linear reservoir (`RoutingTank`) from scratch.
2.  **Tutorial 01b Composing Modules:** Learn how to nest modules inside modules.
3.  **Tutorial 02 Wiring up I/O:** Understand how arcs, requests, and handlers connect different subsystems.
4.  **Tutorial 03 Build and Run a Model :** Learn how to integrate modules into a model and run simulations using either Python code or YAML configuration.
5.  **Tutorial 04a & 04b Fidelity Switching & Multi-Timestep:** See how to swap a simple tank for MODFLOW 6, or couple SWMM with river at different running timesteps.

## 3. Core Concepts (At a Glance)

When you go through the tutorials, you will encounter five core objects. Here is a quick reference:

| Object        | What it is                                                                                   |
| :------------ | :------------------------------------------------------------------------------------------- |
| `Module`      | A Python class describing the internal dynamics of a subsystem.                        |
| `IOManager`   | A component that manages message passing between modules.                                    |
| `Node`        | An instantiated `Module` wrapped with an `IOManager`, enabling it to execute its internal dynamics and communicate with other modules. |
| `Arc`         | A directed edge connecting two nodes.                                                        |
| `Model`       | The scheduler that orchestrates the execution of the entire coupled system.                  |

*(Read the [Framework Architecture](architecture.md) for a deep dive into how they interact.)*