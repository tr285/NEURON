-- NEURON Phase 6: Dashboard, Floating Window, Shortcut & Resource Settings
-- Version: 005

INSERT OR IGNORE INTO application_settings (key, value, value_type, description) VALUES
    ('accent_color', 'cyan', 'string', 'Primary neural accent color (cyan, indigo, emerald)'),
    ('floating_always_on_top', 'true', 'boolean', 'Keep floating Quick Brain window above other apps'),
    ('global_shortcut', 'Alt+Space', 'string', 'Global macOS shortcut to toggle floating Quick Brain'),
    ('startup_behavior', 'normal', 'string', 'Window behavior on launch (normal, minimized)'),
    ('activity_retention_days', '30', 'number', 'Days to retain activity_events records'),
    ('animation_intensity', 'balanced', 'string', 'Neural visualization animation level (minimal, balanced, rich)'),
    ('reduced_motion', 'false', 'boolean', 'Respect reduced motion accessibility preference'),
    ('resource_poll_interval_sec', '15', 'number', 'Resource monitoring refresh interval in seconds'),
    ('default_context_budget', '4000', 'number', 'Default token budget for Task Intelligence');
