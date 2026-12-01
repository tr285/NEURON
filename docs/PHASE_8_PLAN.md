# NEURON — Phase 8 Implementation Plan: Living Neural World & Multi-Agent Simulation

## 1. Objectives
Transform NEURON into an interactive, event-driven 3D multi-agent simulation and neural visualization environment built with Three.js / React Three Fiber, backed by persistent SQLite state, deterministic agent orchestration, and Apple Silicon M1 performance presets (`low`, `balanced`, `high`).

## 2. Database Migration (`007_phase8_living_world.sql`)
- `world_locations`: 10 named 3D districts with coordinates `(x, y, z)` and district types.
- `world_agents`: 6 persistent agents (`ORION`, `ATLAS`, `NOVA`, `ECHO`, `SAGE`, `AEGIS`) with roles, locations, states, and avatar colors.
- `world_tasks`: Persistent task queue with status, progress, and project isolation.
- `world_conversations` & `world_messages`: Persistent agent-to-agent and collaboration meeting messages with evidence references.
- `world_events`, `world_agent_relationships`, `world_simulation_settings`.

## 3. Backend Engines (`backend/world/`)
- `simulation.py`: `WorldSimulationEngine` orchestrating real multi-agent workflows across NEURON's Phase 1–7 services (`search_files`, `search_memory`, `prepare_task_context`, `generate_report`) and emitting live `EventBus` WebSocket events.
- `cnn_lab.py`: Lightweight deterministic 2D CNN pipeline (`Conv2D -> ReLU -> MaxPool -> Flatten -> Dense -> Softmax`) supporting uploaded images and a clearly labeled demonstration mode.

## 4. 3D World & UI (`apps/desktop/src/`)
- `LivingWorldPage.tsx`: Full-screen Three.js / React Three Fiber 3D world with 10 architectural districts, 6 articulated 3D agent characters, event-driven Central Neural Core, camera presets, and Low/Balanced/High quality modes.
- `NeuralModelLabPage.tsx`: Interactive CNN layer & feature-map visualizer.
