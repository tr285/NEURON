# NEURON — Floating Quick Brain Window & Global Shortcut

- **Native Window**: Configured in `apps/desktop/src-tauri/tauri.conf.json` as `"floating"` (`460x560`, `alwaysOnTop: true`, `visible: false`, `url: "/?window=floating"`), rendered by `FloatingWindow.tsx`.
- **Global Shortcut**: `tauri-plugin-global-shortcut v2.4.1` registers `Alt+Space` (`Option+Space` on macOS) on startup in `src-tauri/src/lib.rs`, showing and focusing the floating window.
- **Dynamic Rebinding & Conflict Handling**: `update_global_shortcut` unregisters the previous shortcut, checks for conflicts/invalid syntax, and rolls back if registration fails.
- **Capabilities**: Always-on-top toggle, project selector, quick task context preparation, memory search, copy context JSON, expand to main dashboard (`show_main_window`), and hide (`toggle_floating_window`).
