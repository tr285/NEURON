"""NEURON MCP Server entrypoint for Google Antigravity (stdio transport)."""

from __future__ import annotations

import sys

from mcp.server.mcpserver import MCPServer

from backend.integrations.antigravity.context_adapter import (
    NeuronServiceContainer,
    configure_mcp_stderr_logging,
)
from backend.integrations.antigravity.tools import NeuronMCPToolbox
from backend.integrations.nvidia.mcp_server import register_nvidia_tools


def create_mcp_server(services: NeuronServiceContainer | None = None) -> MCPServer:
    """Create and configure the NEURON MCPServer with all 17 tools."""
    container = services or NeuronServiceContainer.create()
    toolbox = NeuronMCPToolbox(container)

    mcp = MCPServer(
        name="NEURON",
        title="NEURON Local Second Brain",
        version=container.settings.app_version,
        description="Local-first persistent memory, knowledge graph, and task context intelligence for Google Antigravity.",
        instructions="Use neuron_prepare_task_context before broad repository exploration to obtain compact, source-backed context.",
        log_level="WARNING",
    )

    mcp.tool(description="List all registered NEURON projects with metadata and file counts.")(
        toolbox.neuron_list_projects
    )
    mcp.tool(description="Return project architecture summary, tech stack, and indexing freshness.")(
        toolbox.neuron_get_project_overview
    )
    mcp.tool(description="Return project architecture, top dependencies, and recent decisions.")(
        toolbox.neuron_get_project_architecture
    )
    mcp.tool(description="Full-text search indexed project files via SQLite FTS5.")(
        toolbox.neuron_search_files
    )
    mcp.tool(description="Return indexed file metadata, extracted AST/Tree-sitter symbols, and imports.")(
        toolbox.neuron_get_file_summary
    )
    mcp.tool(description="Find files in a project defining or importing a given symbol or module.")(
        toolbox.neuron_get_related_files
    )
    mcp.tool(description="Search extracted classes, methods, functions, and interfaces.")(
        toolbox.neuron_get_code_symbols
    )
    mcp.tool(description="Search persistent project memories using hybrid FTS5 + keyword ranking.")(
        toolbox.neuron_search_memory
    )
    mcp.tool(description="Retrieve recorded Architecture Decision Records (ADRs) for a project.")(
        toolbox.neuron_get_recent_decisions
    )
    mcp.tool(description="Retrieve known errors and issues recorded for a project.")(
        toolbox.neuron_get_known_issues
    )
    mcp.tool(description="Retrieve only verified solutions with source evidence for a project.")(
        toolbox.neuron_get_verified_solutions
    )
    mcp.tool(description="Retrieve SQLite knowledge graph nodes and evidence-backed relationships.")(
        toolbox.neuron_get_knowledge_graph
    )
    mcp.tool(description="Prepare a compact, token-budgeted, source-referenced context package for a development task.")(
        toolbox.neuron_prepare_task_context
    )
    mcp.tool(description="Retrieve a previously generated context package by package_id.")(
        toolbox.neuron_get_context_package
    )
    mcp.tool(description="Generate a grounded technical report in NEURON's reports store.")(
        toolbox.neuron_generate_report
    )
    mcp.tool(description="Return actual indexing status, job history, and error count for a project.")(
        toolbox.neuron_get_indexing_status
    )
    mcp.tool(description="Return NEURON backend, SQLite database, and resource health.")(
        toolbox.neuron_get_system_status
    )
    mcp.tool(description="Retrieve evidence-based proactive insights for a project.")(
        toolbox.neuron_get_project_insights
    )
    mcp.tool(description="Compute and return read-only project health score and risk metrics.")(
        toolbox.neuron_get_project_health
    )
    mcp.tool(description="Return recent detected file and Git changes for a project.")(
        toolbox.neuron_get_recent_changes
    )
    mcp.tool(description="Analyze direct, indirect, and verified impact of a file change.")(
        toolbox.neuron_get_change_impact
    )
    mcp.tool(description="Return outdated or stale memories for a project.")(
        toolbox.neuron_get_stale_knowledge
    )
    mcp.tool(description="Return recommended actions derived from open project insights.")(
        toolbox.neuron_get_recommended_actions
    )
    mcp.tool(description="Run Level 1-2 knowledge maintenance (change check, consolidation, graph sync, insights, health).")(
        toolbox.neuron_run_knowledge_maintenance
    )
    mcp.tool(description="Return per-project monitoring configuration and status.")(
        toolbox.neuron_get_monitoring_status
    )
    mcp.tool(description="Return full Living Neural World state (10 districts, 6 agents, tasks, settings).")(
        toolbox.neuron_get_world_state
    )
    mcp.tool(description="List all 6 persistent NEURON world agents and their current states.")(
        toolbox.neuron_list_agents
    )
    mcp.tool(description="Return detailed profile and recent messages for a world agent.")(
        toolbox.neuron_get_agent_details
    )
    mcp.tool(description="List recent multi-agent world tasks and evidence.")(
        toolbox.neuron_get_agent_tasks
    )
    mcp.tool(description="Assign a real objective to NEURON's multi-agent society.")(
        toolbox.neuron_assign_agent_task
    )
    mcp.tool(description="Retrieve persistent agent-to-agent conversations and meeting messages.")(
        toolbox.neuron_get_agent_conversations
    )
    mcp.tool(description="Retrieve recent Living Neural World simulation events.")(
        toolbox.neuron_get_world_activity
    )
    mcp.tool(description="Retrieve Central Neural Core region activity pulses.")(
        toolbox.neuron_get_neural_activity
    )
    mcp.tool(description="Return simulation health, active agents, and task/message counts.")(
        toolbox.neuron_get_world_health
    )
    mcp.tool(description="Create and optionally start a multi-agent collective objective.")(
        toolbox.neuron_create_objective
    )
    mcp.tool(description="Return current status and progress of a collective objective.")(
        toolbox.neuron_get_objective_status
    )
    mcp.tool(description="Return the task dependency execution plan for an objective.")(
        toolbox.neuron_get_execution_plan
    )
    mcp.tool(description="List agent capability registry entries.")(
        toolbox.neuron_get_agent_capabilities
    )
    mcp.tool(description="Return provenance-backed findings from the shared workspace.")(
        toolbox.neuron_get_shared_workspace
    )
    mcp.tool(description="Return persistent individual memory entries for an agent.")(
        toolbox.neuron_get_agent_memory
    )
    mcp.tool(description="Return persistent agent-to-agent messages for an objective.")(
        toolbox.neuron_get_collaboration_history
    )
    mcp.tool(description="Return detected conflicts and evidence comparisons for an objective.")(
        toolbox.neuron_get_conflicts
    )
    mcp.tool(description="Return AEGIS independent review decisions for an objective.")(
        toolbox.neuron_get_review_results
    )
    mcp.tool(description="Return pending Level 3 approval requests.")(
        toolbox.neuron_get_pending_approvals
    )
    mcp.tool(description="Return consolidated verified final report for an objective.")(
        toolbox.neuron_get_collective_report
    )
    mcp.tool(description="Submit an independent NEURON autonomous coding task without invoking Antigravity AI.")(
        toolbox.neuron_submit_agent_task
    )
    mcp.tool(description="Get status, agent states, and recent logs for a NEURON coding task.")(
        toolbox.neuron_get_agent_task_status
    )
    mcp.tool(description="Review planned previews, applied patches, and verification results for a NEURON coding task.")(
        toolbox.neuron_review_task_changes
    )
    mcp.tool(description="Report NEURON cloud AI provider usage and verify zero Antigravity AI credit consumption.")(
        toolbox.neuron_get_provider_usage
    )
    register_nvidia_tools(mcp)

    return mcp


def main() -> None:
    configure_mcp_stderr_logging("INFO")
    server = create_mcp_server()
    try:
        server.run(transport="stdio")
    except KeyboardInterrupt:
        print("NEURON MCP server shutting down cleanly.", file=sys.stderr)


if __name__ == "__main__":
    main()
