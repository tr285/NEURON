# NEURON — Neural Brain Visualization (Phase 6)

- **Implementation**: `apps/desktop/src/pages/BrainPage.tsx` renders an interactive 2D SVG graph directly from SQLite `knowledge_entities` and `knowledge_relationships`.
- **Event-Driven States**: Subscribes to `ws://127.0.0.1:8765/api/v1/events/ws` and updates live brain states (`Idle`, `Indexing`, `Connecting`, `Context preparation`, `Completed`), illuminating exact `file_paths` returned in `context_prepared` events.
- **Interactions**: Zoom, pan, entity-type filter, project filter, search, node selection, relationship traversal, reset view, and full-screen mode.
