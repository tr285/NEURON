"""Tests for SQLite initialization, WAL mode, migrations, and persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.core.config import PROJECT_ROOT
from database.connection import DatabaseManager
from database.migrator import MigrationError, MigrationRunner

EXPECTED_TABLES = {
    "projects",
    "files",
    "file_metadata",
    "code_symbols",
    "memories",
    "decisions",
    "knowledge_entities",
    "knowledge_relationships",
    "indexing_jobs",
    "activity_events",
    "reports",
    "application_settings",
    "file_imports",
    "indexing_errors",
    "memory_sources",
    "memory_versions",
    "memory_links",
    "memory_conflicts",
    "issue_records",
    "context_packages",
    "intelligence_cache",
    "intelligence_metrics",
    "monitoring_configs",
    "project_change_events",
    "project_insights",
    "project_health_snapshots",
    "maintenance_jobs",
    "maintenance_actions",
    "autonomous_action_audit",
    "notification_records",
    "world_locations",
    "world_agents",
    "world_tasks",
    "world_conversations",
    "world_messages",
    "world_events",
    "world_agent_relationships",
    "agent_capabilities",
    "agent_objectives",
    "agent_execution_plans",
    "agent_plan_tasks",
    "agent_shared_findings",
    "agent_conflicts",
    "agent_review_records",
    "agent_memory_entries",
    "agent_approval_requests",
    "mac_sources",
    "mac_activity_events",
    "digital_twin_entities",
    "digital_twin_relationships",
    "workstation_sessions",
    "agent_voice_events",
    "mac_command_history",
    "computer_control_sessions",
    "computer_action_audit",
    "world_simulation_settings",
    "org_employees",
    "org_activity_history",
    "org_recruitment_candidates",
    "org_meetings",
    "org_meeting_participants",
    "org_meeting_messages",
    "org_executive_reports",
    "online_providers",
    "coding_tasks",
    "coding_task_patches",
    "coding_task_logs",
    "coding_command_history",
    "project_milestones",
    "project_builds",
    "test_baselines",
    "release_candidates",
    "product_models",
    "product_metrics_sources",
    "product_metrics_snapshots",
    "product_recommendations",
    "product_experiments",
    "product_audit_log",
    "users",
    "user_sessions",
    "auth_tokens",
    "login_attempts",
    "owner_bootstrap_state",
    "admin_audit_log",
    "company_floors",
    "company_departments",
    "company_employees",
    "company_projects",
    "company_tasks",
    "company_channels",
    "company_messages",
    "company_learning_records",
    "company_instruction_proposals",
    "company_audit_log",
    "company_execution_traces",
    "employee_skills",
    "company_teams",
    "project_builder_workspaces",
    "company_execution_traces_extended",
    "skill_verification_jobs",
    "tool_execution_logs",
    "sandbox_execution_records",
    "employee_model_assignments",
    "company_inference_log",
}


def test_database_initialization_and_migrations(tmp_path: Path) -> None:
    db_path = tmp_path / "init.db"
    db_manager = DatabaseManager(db_path)
    runner = MigrationRunner(db_manager, PROJECT_ROOT / "database" / "migrations")

    applied = runner.apply_pending()
    assert applied == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20]

    status = runner.get_status()
    assert status.current_version == 20
    assert status.applied_versions == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20]
    assert status.pending_versions == []

    # Idempotent re-run applies nothing
    assert runner.apply_pending() == []

    assert db_manager.get_journal_mode().lower() == "wal"
    assert db_manager.check_integrity() is True

    counts = db_manager.get_table_counts()
    assert set(counts.keys()) == EXPECTED_TABLES
    assert counts["application_settings"] >= 5


def test_database_foreign_keys_and_persistence(tmp_path: Path) -> None:
    db_path = tmp_path / "persist.db"
    db_manager = DatabaseManager(db_path)
    runner = MigrationRunner(db_manager, PROJECT_ROOT / "database" / "migrations")
    runner.apply_pending()

    with db_manager.transaction() as conn:
        conn.execute(
            """
            INSERT INTO projects (id, name, slug, root_path)
            VALUES ('proj-1', 'Alpha', 'alpha', '/tmp/alpha');
            """
        )

    # Verify persistence from a fresh DatabaseManager instance
    fresh_manager = DatabaseManager(db_path)
    with fresh_manager.connection() as conn:
        row = conn.execute("SELECT name, slug FROM projects WHERE id = 'proj-1';").fetchone()
        assert row is not None
        assert row["name"] == "Alpha"
        assert row["slug"] == "alpha"

        # Verify FK constraint enforcement
        with pytest.raises(Exception):
            conn.execute(
                """
                INSERT INTO indexing_jobs (id, project_id, status)
                VALUES ('job-1', 'nonexistent-project', 'queued');
                """
            )


def test_migration_checksum_tamper_detection(tmp_path: Path) -> None:
    migrations_dir = tmp_path / "migrations"
    migrations_dir.mkdir()
    mig_file = migrations_dir / "001_test.sql"
    mig_file.write_text("CREATE TABLE sample (id TEXT PRIMARY KEY);", encoding="utf-8")

    db_manager = DatabaseManager(tmp_path / "tamper.db")
    runner = MigrationRunner(db_manager, migrations_dir)
    assert runner.apply_pending() == [1]

    # Modify migration after it was applied
    mig_file.write_text("CREATE TABLE sample (id TEXT PRIMARY KEY, extra TEXT);", encoding="utf-8")
    with pytest.raises(MigrationError, match="Checksum mismatch"):
        runner.apply_pending()
