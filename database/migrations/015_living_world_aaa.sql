-- Migration 015: AAA Living World quality tiers (Low/Medium/High/Cinematic) and per-agent pause control

CREATE TABLE IF NOT EXISTS world_simulation_settings_v2 (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    is_paused INTEGER NOT NULL DEFAULT 0 CHECK (is_paused IN (0, 1)),
    simulation_speed REAL NOT NULL DEFAULT 1.0,
    quality_preset TEXT NOT NULL DEFAULT 'medium' CHECK (quality_preset IN ('low', 'balanced', 'medium', 'high', 'cinematic')),
    effects_enabled INTEGER NOT NULL DEFAULT 1 CHECK (effects_enabled IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

INSERT OR IGNORE INTO world_simulation_settings_v2 (id, is_paused, simulation_speed, quality_preset, effects_enabled, updated_at)
SELECT id, is_paused, simulation_speed, quality_preset, effects_enabled, updated_at
FROM world_simulation_settings;

DROP TABLE IF EXISTS world_simulation_settings;
ALTER TABLE world_simulation_settings_v2 RENAME TO world_simulation_settings;

INSERT OR IGNORE INTO world_simulation_settings (id, is_paused, simulation_speed, quality_preset, effects_enabled)
VALUES (1, 0, 1.0, 'medium', 1);

ALTER TABLE world_agents ADD COLUMN is_paused INTEGER NOT NULL DEFAULT 0;
