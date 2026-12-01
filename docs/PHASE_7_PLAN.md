# NEURON — Phase 7 Implementation Plan: Autonomous Project Intelligence

## 1. Objectives
Enable NEURON to monitor authorized projects incrementally, analyze change impact, generate evidence-backed proactive insights, maintain memory/graph freshness, compute project health, and expose autonomous intelligence to Antigravity MCP and the macOS Control Center under strict 4-tier permissions.

## 2. Database Migration (`006_phase7_autonomous_intelligence.sql`)
- `monitoring_configs`: per-project monitoring state, debounce, interval, Git branch/commit tracking.
- `project_change_events`: detected file/Git changes with impact classification.
- `project_insights`: evidence-backed insights with severity (`informational`..`critical`) and status.
- `project_health_snapshots`: Git, dependency, issue, stale knowledge, and error health metrics.
- `maintenance_jobs` & `maintenance_actions`: persistent bounded-concurrency job queue with retry & cancellation.
- `autonomous_action_audit`: immutable audit log for all Level 1–4 permission checks.
- `notification_records`: deduplicated proactive notifications (`unread`, `read`, `dismissed`, `snoozed`).

## 3. Core Modules (`backend/autonomous/` & `backend/security/autonomous.py`)
- `AutonomousPermissionManager`: Enforces Levels 1–4 (never executes arbitrary scripts or modifies user source files).
- `ProjectMonitorEngine`: Debounced, deduplicated change + Git branch/commit detection.
- `ChangeImpactEngine`: Distinguishes `direct_dependency`, `indirect_relationship`, `possible_impact`, and `verified_impact`.
- `ProactiveInsightEngine`: Evidence-based detection of stale summaries, outdated memories, broken references, unresolved issues, and errors.
- `ProjectHealthEngine`: Read-only local Git, manifest, and index health snapshotter.
- `IntelligentScheduler`: Resource-aware single-worker scheduler with restart recovery, cancellation, and notification emission.
