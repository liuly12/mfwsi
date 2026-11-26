The five objects you need to know
Object	What it is	Where it lives
Module	Physics unit. Attributes + behaviours.	modulelib/<category>/<name>/module.py
Node	Module + IOManager. Can be part of a graph.	In-memory, created by Assembler.create_node
Arc	Directed edge between nodes. Carries a request.	YAML arcs: block
IOTemplate	A node's external communication contract.	io_lib.yaml next to each module.py
Model	The graph + scheduler. Runs the simulation.	Your script
Where to go next
You have two paths depending on what you need:

"I want to use the framework as-is."

Tutorial 01 — build a module from scratch (30 lines)

Tutorial 03 — how I/O contracts bind

docs/yaml_reference.md — every YAML field

"I want to understand the design."

docs/architecture.md — the four layers

docs/module.md — modules and composite modules

docs/communication.md — internal vs external communication

docs/multi_timestep.md — how the scheduler works

docs/fidelity_switching.md — the framework's selling point