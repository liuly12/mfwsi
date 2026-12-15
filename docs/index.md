# Welcome to MFWSI

**MFWSI** (Multi-Fidelity Water System Integration) is a modular simulation framework designed to couple heterogeneous hydrological, hydraulic, and hydrogeological models across various fidelity levels.

## Why MFWSI?

MFWSI is derived from the Water System Integration Modelling Framework ([WSIMOD](https://github.com/ImperialCollegeLondon/wsi)) and expanded with the following core features:

| Feature | What it means |
|---|---|
| **Generic module template** | Decouples computation from communication, ensuring that swapping one module won't break the system. |
| **Message-passing interfaces** | Provides standardized I/O settings for seamless internal and external data exchange. |
| **Multi-timestep orchestration** | Each module has its own `delta_t`; the scheduler automatically derives the global synchronization timestep to ensure transparent communication across different time scales. |
| **Fidelity switching workflow** | A standardized procedure to swap a subsystem's model. |

## Explore the Documentation
<div class="grid cards" markdown>

-   :material-rocket-launch: **Getting Started**

    ---

    New to MFWSI? Learn how to install.

    [:octicons-arrow-right-24: Read the guide](getting_started.md)

-   :material-book-open-variant: **Tutorials**

    ---

    Follow step-by-step Jupyter Notebooks, from building your first module to multi-fidelity catchment coupling.

    [:octicons-arrow-right-24: View tutorials](../examples/tutorials/)

-   :material-sitemap: **Architecture Overview**

    ---

    Deep dive into the three-stage design, how modules communicate, and the math behind fidelity switching.

    [:octicons-arrow-right-24: Understand the design](architecture.md)

-   :material-help-circle: **FAQ & Contributing**

    ---

    Have questions? Find answers to common issues, or learn how to contribute your own modules to the library.

    [:octicons-arrow-right-24: Read FAQ](faq.md)

</div>