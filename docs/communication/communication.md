# Message Passing — Internal and External

> How data flows inside a module, and how it flows between modules.

There are two distinct communication paths in MFWSI, and they use totally different mechanisms. The table below summarizes the key differences:

| | **Internal Communication** | **External Communication** |
|---|---|---|
| **Between whom** | Sub-modules within a `CompositeModule` | Different `Node`s in the integrated model |
| **Mechanism** | Bulletin-board publish-acquire | `IOManager` + Arcs + Request-Handler matching |
| **Declared by** | Register subscribing keys when design or in `config.yaml` | `IOTemplate` and saved to `io_lib.yaml` for reuse |
| **When it runs** | Inside a `run_behaviours()` call within a `CompositeModule` | Synchronously via `prepare_step()` and `finalize_step()` within a `Node` |

---

## Dive Deeper

To keep things organized, we have detailed guides for each communication path. Please continue to the relevant section:

- 🏢 **[Internal Communication](internal_communication.md)**
  *Learn how sub-modules share data using the Bulletin Board.*

- 🌐 **[External Communication](external_communication.md)**
  *Learn how nodes exchange data via Arcs, how I/O contracts bind at runtime, and how to use `extend_lib` for case-specific adaptations.*