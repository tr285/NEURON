import type {
  ActivityEvent,
  AntigravityStatusResponse,
  CacheStats,
  CNNInspectResult,
  ContextPackage,
  DashboardSummary,
  FileDetails,
  FileSearchHit,
  GraphData,
  GraphNode,
  IndexedFile,
  IndexingError,
  IndexingJob,
  IntelligenceMetrics,
  LiveEvent,
  McpHandshakeTestResult,
  MemoryItem,
  MemoryVersion,
  NotificationRecord,
  OverviewResponse,
  ProjectDetail,
  ProjectHealth,
  ProjectInsight,
  ProjectSummary,
  SettingItem,
  TechnicalReport,
  WorldAgent,
  WorldMessage,
  WorldSettings,
  WorldStateResponse,
  WorldTask,
} from "./types";

import { getApiBase, getWsBase } from "@shared/runtimeConfig";

function getApiBaseUrl(): string {
  return getApiBase();
}

function getWsUrl(afterSeq = 0): string {
  const base = getWsBase();
  return base ? `${base}?after_seq=${afterSeq}` : `ws://127.0.0.1:8765/api/v1/events/ws?after_seq=${afterSeq}`;
}

export class ApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit, timeoutMs = 10000): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  const apiBase = getApiBaseUrl();

  try {
    const response = await fetch(`${apiBase}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        ...(init?.headers ?? {}),
      },
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const body = await response.json();
        if (body?.error?.message) {
          detail = body.error.message;
        } else if (body?.detail) {
          detail = String(body.detail);
        }
      } catch {
        // Ignore JSON parse errors on non-JSON error responses
      }
      throw new ApiError(detail, response.status);
    }

    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(`Backend request timed out (${apiBase})`);
    }
    throw new ApiError(
      `Unable to reach NEURON backend at ${apiBase}`
    );
  } finally {
    window.clearTimeout(timeout);
  }
}

export function fetchOverview(): Promise<OverviewResponse> {
  return request<OverviewResponse>("/overview");
}

export function fetchSettings(): Promise<SettingItem[]> {
  return request<SettingItem[]>("/settings");
}

export function updateSetting(key: string, value: string): Promise<SettingItem> {
  return request<SettingItem>(`/settings/${encodeURIComponent(key)}`, {
    method: "PUT",
    body: JSON.stringify({ value }),
  });
}

export function fetchProjects(): Promise<ProjectSummary[]> {
  return request<ProjectSummary[]>("/projects");
}

export function registerProject(
  root_path: string,
  name?: string,
  description?: string
): Promise<ProjectDetail> {
  return request<ProjectDetail>("/projects", {
    method: "POST",
    body: JSON.stringify({ root_path, name: name || null, description: description || "" }),
  });
}

export function deleteProject(projectId: string): Promise<void> {
  return request<void>(`/projects/${encodeURIComponent(projectId)}`, {
    method: "DELETE",
  });
}

export function pauseProject(projectId: string): Promise<ProjectDetail> {
  return request<ProjectDetail>(`/projects/${encodeURIComponent(projectId)}/pause`, {
    method: "POST",
  });
}

export function resumeProject(projectId: string): Promise<ProjectDetail> {
  return request<ProjectDetail>(`/projects/${encodeURIComponent(projectId)}/resume`, {
    method: "POST",
  });
}

export function triggerProjectIndex(
  projectId: string,
  force_reindex = false,
  sync = true
): Promise<IndexingJob> {
  return request<IndexingJob>(`/projects/${encodeURIComponent(projectId)}/index`, {
    method: "POST",
    body: JSON.stringify({ force_reindex, sync }),
  });
}

export function fetchProjectFiles(projectId: string): Promise<IndexedFile[]> {
  return request<IndexedFile[]>(`/projects/${encodeURIComponent(projectId)}/files`);
}

export function fetchProjectErrors(projectId: string): Promise<IndexingError[]> {
  return request<IndexingError[]>(`/projects/${encodeURIComponent(projectId)}/errors`);
}

export function fetchFileDetails(fileId: string): Promise<FileDetails> {
  return request<FileDetails>(`/files/${encodeURIComponent(fileId)}`);
}

export function searchFiles(q: string, projectId?: string): Promise<FileSearchHit[]> {
  const params = new URLSearchParams({ q });
  if (projectId) params.set("project_id", projectId);
  return request<FileSearchHit[]>(`/search/files?${params.toString()}`);
}

export function fetchMemories(params?: {
  project_id?: string;
  category?: string;
  lifecycle_status?: string;
}): Promise<MemoryItem[]> {
  const sp = new URLSearchParams();
  if (params?.project_id) sp.set("project_id", params.project_id);
  if (params?.category) sp.set("category", params.category);
  if (params?.lifecycle_status) sp.set("lifecycle_status", params.lifecycle_status);
  const qs = sp.toString();
  return request<MemoryItem[]>(`/memory${qs ? `?${qs}` : ""}`);
}

export function searchMemories(q: string, projectId?: string, category?: string): Promise<MemoryItem[]> {
  const sp = new URLSearchParams({ q });
  if (projectId) sp.set("project_id", projectId);
  if (category) sp.set("category", category);
  return request<MemoryItem[]>(`/search/memory?${sp.toString()}`);
}

export function createMemory(payload: {
  title: string;
  content: string;
  project_id?: string | null;
  category?: string;
  importance?: number;
}): Promise<MemoryItem> {
  return request<MemoryItem>("/memory", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateMemory(
  memoryId: string,
  payload: { title?: string; content?: string; lifecycle_status?: string; change_reason?: string }
): Promise<MemoryItem> {
  return request<MemoryItem>(`/memory/${encodeURIComponent(memoryId)}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function deleteMemory(memoryId: string): Promise<void> {
  return request<void>(`/memory/${encodeURIComponent(memoryId)}`, { method: "DELETE" });
}

export function fetchMemoryHistory(memoryId: string): Promise<MemoryVersion[]> {
  return request<MemoryVersion[]>(`/memory/${encodeURIComponent(memoryId)}/history`);
}

export function syncProjectGraph(projectId: string): Promise<{ nodes_synced: number; edges_synced: number }> {
  return request(`/projects/${encodeURIComponent(projectId)}/graph/sync`, { method: "POST" });
}

export function fetchGraph(params?: {
  project_id?: string;
  entity_type?: string;
  search?: string;
}): Promise<GraphData> {
  const sp = new URLSearchParams();
  if (params?.project_id) sp.set("project_id", params.project_id);
  if (params?.entity_type) sp.set("entity_type", params.entity_type);
  if (params?.search) sp.set("search", params.search);
  const qs = sp.toString();
  return request<GraphData>(`/graph${qs ? `?${qs}` : ""}`);
}

export function fetchNodeRelationships(nodeId: string, depth = 1): Promise<{ root: GraphNode } & GraphData> {
  return request(`/graph/nodes/${encodeURIComponent(nodeId)}/relationships?depth=${depth}`);
}

export function consolidateProjectMemory(projectId: string): Promise<{
  project_id: string;
  duplicates_found: number;
  outdated_marked: number;
  summary_memory_id: string;
}> {
  return request(`/projects/${encodeURIComponent(projectId)}/consolidate`, { method: "POST" });
}

export function fetchActivityEvents(projectId?: string): Promise<ActivityEvent[]> {
  const qs = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
  return request<ActivityEvent[]>(`/activity${qs}`);
}

export function prepareTaskContext(payload: {
  task: string;
  project_id?: string | null;
  context_budget?: number;
  use_cache?: boolean;
}): Promise<ContextPackage> {
  return request<ContextPackage>("/intelligence/context", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchIntelligenceMetrics(): Promise<IntelligenceMetrics> {
  return request<IntelligenceMetrics>("/intelligence/metrics");
}

export function fetchIntelligenceCache(): Promise<CacheStats> {
  return request<CacheStats>("/intelligence/cache");
}

export function invalidateIntelligenceCache(projectId?: string): Promise<{ invalidated_entries: number }> {
  return request("/intelligence/cache/invalidate", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId || null }),
  });
}

export function createTechnicalReport(payload: {
  project_id: string;
  report_type: string;
  format?: string;
}): Promise<TechnicalReport> {
  return request<TechnicalReport>("/intelligence/reports", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchReports(projectId?: string): Promise<TechnicalReport[]> {
  const qs = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
  return request<TechnicalReport[]>(`/reports${qs}`);
}

export function getReportExportUrl(reportId: string, fmt: "markdown" | "html" | "pdf"): string {
  return `${getApiBaseUrl()}/reports/${encodeURIComponent(reportId)}/export?fmt=${fmt}`;
}

export function fetchAntigravityStatus(): Promise<AntigravityStatusResponse> {
  return request<AntigravityStatusResponse>("/antigravity/status");
}

export function installAntigravityConfig(scope: "workspace" | "global"): Promise<{ installed: boolean; config_path: string }> {
  return request("/antigravity/install", {
    method: "POST",
    body: JSON.stringify({ scope }),
  });
}

export function uninstallAntigravityConfig(scope: "workspace" | "global"): Promise<{ removed: boolean; config_path: string }> {
  return request("/antigravity/uninstall", {
    method: "POST",
    body: JSON.stringify({ scope }),
  });
}

export function testAntigravityHandshake(): Promise<McpHandshakeTestResult> {
  return request<McpHandshakeTestResult>("/antigravity/test", { method: "POST" });
}

export interface AiProvidersStatusResponse {
  providers: Array<{
    name: string;
    provider_type: string;
    base_url: string;
    enabled: boolean;
    has_api_key?: boolean;
    allow_paid: boolean;
    status?: string;
  }>;
  free_models_count: number;
  free_only_enforced: boolean;
  local_model_required: boolean;
  antigravity_ai_enabled: boolean;
}

export interface AiUsageResponse {
  tasks_executed: number;
  tasks_by_provider: Record<string, number>;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  estimated_cost_usd: number;
  antigravity_ai_invoked: boolean;
  antigravity_credits_used: number;
  antigravity_endpoints_configured: number;
}

export function fetchAiProvidersStatus(): Promise<AiProvidersStatusResponse> {
  return request<AiProvidersStatusResponse>("/ai/providers/status");
}

export function fetchAiUsage(): Promise<AiUsageResponse> {
  return request<AiUsageResponse>("/ai/usage");
}

export function fetchDashboardSummary(): Promise<DashboardSummary> {
  return request<DashboardSummary>("/dashboard/summary");
}

export function fetchRecentLiveEvents(afterSeq = 0): Promise<LiveEvent[]> {
  return request<LiveEvent[]>(`/events/recent?after_seq=${afterSeq}`);
}

export function createEventsWebSocket(afterSeq = 0): WebSocket {
  return new WebSocket(getWsUrl(afterSeq));
}

export function runProjectMaintenance(projectId: string): Promise<{ id: string; status: string }> {
  return request(`/autonomous/projects/${encodeURIComponent(projectId)}/maintain?sync=true`, {
    method: "POST",
  });
}

export function fetchProjectHealth(projectId: string): Promise<ProjectHealth> {
  return request<ProjectHealth>(`/autonomous/projects/${encodeURIComponent(projectId)}/health`);
}

export function fetchProjectInsights(projectId: string): Promise<ProjectInsight[]> {
  return request<ProjectInsight[]>(`/autonomous/projects/${encodeURIComponent(projectId)}/insights`);
}

export function fetchNotifications(): Promise<NotificationRecord[]> {
  return request<NotificationRecord[]>("/notifications");
}

export function updateNotificationStatus(
  id: string,
  status: "unread" | "read" | "dismissed" | "snoozed"
): Promise<NotificationRecord> {
  return request<NotificationRecord>(`/notifications/${encodeURIComponent(id)}/status`, {
    method: "POST",
    body: JSON.stringify({ status }),
  });
}

export function fetchWorldState(): Promise<WorldStateResponse> {
  return request<WorldStateResponse>("/world/state");
}

export function assignWorldTask(objective: string, projectId?: string | null): Promise<WorldTask> {
  return request<WorldTask>("/world/tasks", {
    method: "POST",
    body: JSON.stringify({ objective, project_id: projectId || null, sync: true }),
  });
}

export function fetchWorldMessages(taskId?: string): Promise<WorldMessage[]> {
  const qs = taskId ? `?task_id=${encodeURIComponent(taskId)}` : "";
  return request<WorldMessage[]>(`/world/messages${qs}`);
}

export function pauseWorldSimulation(): Promise<WorldSettings> {
  return request<WorldSettings>("/world/simulation/pause", { method: "POST" });
}

export function resumeWorldSimulation(): Promise<WorldSettings> {
  return request<WorldSettings>("/world/simulation/resume", { method: "POST" });
}

export function resetWorldSimulation(): Promise<WorldStateResponse> {
  return request<WorldStateResponse>("/world/simulation/reset", { method: "POST" });
}

export function updateWorldSettings(payload: Partial<WorldSettings>): Promise<WorldSettings> {
  return request<WorldSettings>("/world/settings", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function pauseWorldAgent(agentId: string): Promise<WorldAgent> {
  return request<WorldAgent>(`/world/agents/${encodeURIComponent(agentId)}/pause`, { method: "POST" });
}

export function resumeWorldAgent(agentId: string): Promise<WorldAgent> {
  return request<WorldAgent>(`/world/agents/${encodeURIComponent(agentId)}/resume`, { method: "POST" });
}

export function commandWorldAgent(
  agentId: string,
  payload: {
    action: "move" | "return_home" | "interact" | "assign_task";
    location_id?: string | null;
    objective?: string | null;
    project_id?: string | null;
  }
): Promise<WorldAgent> {
  return request<WorldAgent>(`/world/agents/${encodeURIComponent(agentId)}/command`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function inspectCnnPipeline(matrix?: number[][], label = "demonstration_pattern"): Promise<CNNInspectResult> {
  return request<CNNInspectResult>("/world/cnn/inspect", {
    method: "POST",
    body: JSON.stringify({ matrix: matrix ?? null, label }),
  });
}

// --- Phase 9: Collective Intelligence & Human Director Mode ---

export function fetchCollectiveObjectives(projectId?: string) {
  const qs = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
  return request<{ objectives: import("./types").CollectiveObjective[] }>(`/collective/objectives${qs}`);
}

export function createCollectiveObjective(payload: {
  objective_text: string;
  project_id?: string | null;
  execution_mode?: "supervised" | "collaborative" | "autonomous_readonly";
  priority?: "low" | "normal" | "high" | "critical";
  permission_level?: number;
  selected_agents?: string[];
  auto_start?: boolean;
}) {
  return request<import("./types").CollectiveObjectiveDetail>("/collective/objectives", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchCollectiveObjectiveDetail(objectiveId: string) {
  return request<import("./types").CollectiveObjectiveDetail>(`/collective/objectives/${objectiveId}`);
}

export function pauseCollectiveObjective(objectiveId: string) {
  return request<import("./types").CollectiveObjectiveDetail>(`/collective/objectives/${objectiveId}/pause`, {
    method: "POST",
  });
}

export function resumeCollectiveObjective(objectiveId: string) {
  return request<import("./types").CollectiveObjectiveDetail>(`/collective/objectives/${objectiveId}/resume`, {
    method: "POST",
  });
}

export function cancelCollectiveObjective(objectiveId: string) {
  return request<import("./types").CollectiveObjectiveDetail>(`/collective/objectives/${objectiveId}/cancel`, {
    method: "POST",
  });
}

export function decideCollectiveApproval(approvalId: string, approved: boolean) {
  return request<import("./types").CollectiveObjectiveDetail>(`/collective/approvals/${approvalId}/decide`, {
    method: "POST",
    body: JSON.stringify({ approved, decided_by: "human_director", resume: true }),
  });
}

export function fetchCollectiveApprovals(objectiveId?: string) {
  const qs = objectiveId ? `?objective_id=${encodeURIComponent(objectiveId)}` : "";
  return request<{ approvals: import("./types").CollectiveApproval[] }>(`/collective/approvals${qs}`);
}

export function investigateCollectiveConflict(conflictId: string) {
  return request<import("./types").CollectiveObjectiveDetail>(`/collective/conflicts/${conflictId}/investigate`, {
    method: "POST",
  });
}

// --- Phase 9.1: Living Digital Laboratory, Mac Twin, Voice, & Computer Control ---

export function fetchLabWorkstations() {
  return request<{ workstations: import("./types").WorkstationSession[] }>("/lab/workstations");
}

export function syncLabDigitalTwin() {
  return request<{ entities: number; relationships: number }>("/lab/twin/sync", { method: "POST" });
}

export function fetchLabNeuralGraph(params?: {
  max_level?: number;
  entity_type?: string;
  search?: string;
  focus_entity_id?: string;
}) {
  const qs = new URLSearchParams();
  if (params?.max_level) qs.set("max_level", String(params.max_level));
  if (params?.entity_type) qs.set("entity_type", params.entity_type);
  if (params?.search) qs.set("search", params.search);
  if (params?.focus_entity_id) qs.set("focus_entity_id", params.focus_entity_id);
  const q = qs.toString() ? `?${qs.toString()}` : "";
  return request<{ nodes: import("./types").DigitalTwinNode[]; edges: import("./types").DigitalTwinEdge[]; max_level: number }>(`/lab/graph${q}`);
}

export function fetchLabEntityDetail(entityId: string) {
  return request<import("./types").DigitalTwinEntityDetail>(`/lab/graph/entities/${entityId}`);
}

export function fetchMacMonitoringStatus() {
  return request<{ state: string; sources: import("./types").MacSourceItem[]; events: Array<{ id: string; event_type: string; summary: string; created_at: string }> }>("/lab/monitoring");
}

export function setMacMonitoringState(state: "active" | "paused" | "stopped") {
  return request<{ state: string; sources: import("./types").MacSourceItem[]; events: Array<{ id: string; event_type: string; summary: string; created_at: string }> }>(`/lab/monitoring/${state}`, { method: "POST" });
}

export function registerMacSource(payload: { source_type: string; name: string; path_or_identifier: string }) {
  return request<import("./types").MacSourceItem>("/lab/sources", { method: "POST", body: JSON.stringify(payload) });
}

export function updateMacSourceStatus(sourceId: string, status: "authorized" | "paused" | "revoked") {
  return request<import("./types").MacSourceItem>(`/lab/sources/${sourceId}`, { method: "PUT", body: JSON.stringify({ status }) });
}

export function fetchMacMetadata() {
  return request<{ applications: Array<{ name: string; path: string }>; processes: Array<{ pid: number; cpu_percent: number; mem_percent: number; command: string }> }>("/lab/mac/metadata");
}

export function fetchVoiceSettings() {
  return request<import("./types").VoiceSettings>("/lab/voice/settings");
}

export function updateVoiceSettings(payload: { enabled?: boolean; rate_wpm?: number; mute_agent_id?: string; muted?: boolean }) {
  return request<import("./types").VoiceSettings>("/lab/voice/settings", { method: "PUT", body: JSON.stringify(payload) });
}

export function speakAgentVoice(payload: { agent_id: string; text: string; message_id?: string; play_audio?: boolean }) {
  return request<{ id: string; status: string; voice_name: string }>("/lab/voice/speak", { method: "POST", body: JSON.stringify(payload) });
}

export function fetchMacCommands() {
  return request<{ commands: import("./types").MacCommandItem[] }>("/lab/commands");
}

export function submitMacCommand(command: string, auto_execute = true) {
  return request<import("./types").MacCommandItem>("/lab/commands", { method: "POST", body: JSON.stringify({ command, auto_execute }) });
}

export function controlMacCommand(commandId: string, action: "next" | "skip" | "retry" | "pause" | "resume" | "cancel" | "approve" | "reject") {
  return request<import("./types").MacCommandItem>(`/lab/commands/${commandId}/control`, { method: "POST", body: JSON.stringify({ action }) });
}

export function fetchComputerControlStatus() {
  return request<import("./types").ComputerControlStatus>("/lab/computer-control");
}

export function toggleComputerControl(enabled: boolean) {
  return request<import("./types").ComputerControlStatus>("/lab/computer-control", { method: "PUT", body: JSON.stringify({ enabled }) });
}

export function executeComputerControlAction(payload: { action_type: string; target_app: string; target_control: string; user_approved: boolean }) {
  return request<import("./types").ComputerControlStatus>("/lab/computer-control/action", { method: "POST", body: JSON.stringify(payload) });
}

export function fetchOrionManagerReport(query = "Give me the current laboratory status report", speak = false) {
  return request<import("./types").OrionManagerReport>("/collective/manager/status-report", {
    method: "POST",
    body: JSON.stringify({ query, speak }),
  });
}

export function fetchOrganizationOverview(params?: { employee_type?: string; department?: string }) {
  const qs = new URLSearchParams();
  if (params?.employee_type) qs.set("employee_type", params.employee_type);
  if (params?.department) qs.set("department", params.department);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return request<import("./types").OrgOverviewResponse>(`/org/overview${suffix}`);
}

export function triggerEmployeeAction(employeeId: string, payload: { action: "work" | "idle" | "complete" | "review"; note?: string }) {
  return request<{ employee_id: string; name: string; world_state: string; summary: string }>(
    `/org/employees/${employeeId}/action`,
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export function requestYashManagerReport(prompt = "Yash, give me the organization status.", speak = false) {
  return request<import("./types").OrgExecutiveReport>("/org/reports/manager-status", {
    method: "POST",
    body: JSON.stringify({ prompt, speak }),
  });
}

export function createAndRunOrgMeeting(payload: {
  title: string;
  meeting_type: "operations" | "executive" | "technical" | "recruitment";
  called_by_id: string;
  participant_ids: string[];
  agenda: string;
}) {
  return request<import("./types").OrgMeeting>("/org/meetings", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchOrgMeetingDetail(meetingId: string) {
  return request<import("./types").OrgMeeting>(`/org/meetings/${meetingId}`);
}

// Phase 10: Cloud-Powered Autonomous Coding Engine
export function fetchOnlineProviders() {
  return request<import("./types").OnlineProviderInfo[]>("/models/providers");
}

export function fetchAvailableModels() {
  return request<import("./types").OnlineModelCapability[]>("/models/available");
}

export function saveProviderKey(providerName: string, apiKey: string, accountId?: string) {
  return request<import("./types").OnlineProviderInfo>(`/models/providers/${providerName}/key`, {
    method: "POST",
    body: JSON.stringify({ api_key: apiKey, account_id: accountId }),
  });
}

export function toggleOnlineProvider(providerName: string, enabled: boolean) {
  return request<import("./types").OnlineProviderInfo>(`/models/providers/${providerName}/toggle`, {
    method: "PUT",
    body: JSON.stringify({ enabled }),
  });
}

export function testOnlineProvider(providerName: string) {
  return request<{
    provider: string;
    healthy: boolean;
    latency_ms?: number;
    reason?: string;
    discovered_models?: number;
  }>("/models/providers/test", {
    method: "POST",
    body: JSON.stringify({ provider_name: providerName }),
  }, 30000);
}

export function deleteProviderKey(providerName: string) {
  return request<import("./types").OnlineProviderInfo>(`/models/providers/${providerName}/key`, {
    method: "DELETE",
  });
}

export interface ModelLabSettings {
  offline_mode: boolean;
  selected_openrouter_model: string;
  free_only_enforced: boolean;
  allow_paid: boolean;
}

export function fetchModelSettings() {
  return request<ModelLabSettings>("/models/settings");
}

export function updateModelSettings(payload: {
  offline_mode?: boolean;
  selected_openrouter_model?: string;
}) {
  return request<ModelLabSettings>("/models/settings", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function runFreeModelInference(payload: {
  prompt: string;
  provider_name?: string;
  model_id?: string;
  max_tokens?: number;
}) {
  return request<{
    provider: string;
    model: string;
    text: string;
    latency_ms: number;
    prompt_tokens: number;
    completion_tokens: number;
    is_free_tier: boolean;
    cost_usd: number;
  }>("/models/infer", {
    method: "POST",
    body: JSON.stringify(payload),
  }, 65000);
}

export function fetchCodingProjects() {
  return request<ProjectSummary[]>("/coding/projects");
}

export function indexCodingProject(projectId: string) {
  return request<{ repository_map: import("./types").RepositoryMapData }>("/coding/projects/index", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId }),
  });
}

export function fetchRepositoryMap(projectId: string) {
  return request<import("./types").RepositoryMapData>(`/coding/projects/${projectId}/map`);
}

export function fetchCodingTasks(projectId?: string) {
  const qs = projectId ? `?project_id=${encodeURIComponent(projectId)}` : "";
  return request<import("./types").CodingTaskRecord[]>(`/coding/tasks${qs}`);
}

export function createCodingTask(payload: {
  project_id: string;
  prompt: string;
  mode: "controlled" | "autonomous";
  preferred_provider?: string;
  preferred_model?: string;
  test_command?: string;
  auto_approve?: boolean;
}) {
  return request<import("./types").CodingTaskRecord>("/coding/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  }, 90000);
}

export function approveCodingTask(taskId: string) {
  return request<import("./types").CodingTaskRecord>(`/coding/tasks/${taskId}/approve`, {
    method: "POST",
    body: JSON.stringify({ user_approved: true }),
  }, 90000);
}

export function cancelCodingTask(taskId: string) {
  return request<import("./types").CodingTaskRecord>(`/coding/tasks/${taskId}/cancel`, {
    method: "POST",
  });
}

export function rollbackCodingTask(taskId: string) {
  return request<{ task_id: string; status: string; reverted_files: string[] }>(
    `/coding/tasks/${taskId}/rollback`,
    { method: "POST" }
  );
}

export function fetchCodingTaskLogs(taskId: string) {
  return request<import("./types").CodingTaskLog[]>(`/coding/tasks/${taskId}/logs`);
}

export function fetchCodingCommandHistory(taskId?: string) {
  const qs = taskId ? `?task_id=${encodeURIComponent(taskId)}` : "";
  return request<import("./types").CodingCommandHistoryItem[]>(`/coding/commands/history${qs}`);
}

export function fetchProjectArchitecture(projectId: string) {
  return request<import("./types").ProjectArchitectureReport>(`/coding/projects/${projectId}/architecture`);
}

export function searchProjectSemantic(projectId: string, q: string, searchType = "all") {
  return request<import("./types").ProjectSemanticSearchResult>(
    `/coding/projects/${projectId}/search?q=${encodeURIComponent(q)}&search_type=${encodeURIComponent(searchType)}`
  );
}

export function analyzeProjectImpact(projectId: string, targetFiles: string[]) {
  return request<import("./types").ProjectImpactReport>(`/coding/projects/${projectId}/impact`, {
    method: "POST",
    body: JSON.stringify({ target_files: targetFiles }),
  });
}

export function fetchProjectDependencyGraph(projectId: string) {
  return request<{ sync: { nodes_upserted: number; edges_upserted: number }; graph: GraphData }>(
    `/coding/projects/${projectId}/graph`
  );
}

export function fetchProjectPersistentMemory(projectId: string) {
  return request<import("./types").ProjectPersistentMemory>(`/coding/projects/${projectId}/memory`);
}

// Phase 13: Autonomous Project Engineering
export function fetchEngineeringProgress(projectId: string) {
  return request<{
    project_id: string;
    total: number;
    completed: number;
    blocked: number;
    completion_percent: number;
    milestones: Array<{ id: string; title: string; status: string; blocked_reason?: string }>;
  }>(`/engineering/${projectId}/progress`);
}

export function fetchEngineeringBuilds(projectId: string) {
  return request<Array<{ id: string; build_system: string; command: string; status: string; duration_ms: number }>>(
    `/engineering/${projectId}/builds`
  );
}

export function fetchEngineeringCoverage(projectId: string) {
  return request<{ total_public_functions: number; covered_functions: number; coverage_percent: number; untested_functions: Array<{ file: string; name: string }> }>(
    `/engineering/${projectId}/tests/coverage`
  );
}

export function fetchEngineeringPerformance(projectId: string) {
  return request<{ code_findings: Array<{ file: string; issue: string }>; db_query_findings: Array<{ file: string; issue: string }> }>(
    `/engineering/${projectId}/performance`
  );
}

export function fetchEngineeringSecurity(projectId: string) {
  return request<{ secure: boolean; files_scanned: number; confirmed_vulnerabilities: Array<{ file: string; category: string; detail: string }>; potential_risks: Array<{ file: string; category: string; detail: string }> }>(
    `/engineering/${projectId}/security`
  );
}

export function fetchEngineeringReleases(projectId: string) {
  return request<Array<{ id: string; version: string; status: string; approved: boolean; release_notes: string }>>(
    `/engineering/${projectId}/releases`
  );
}

// Phase 14: Product Intelligence & Evolution Engine
export function analyzeProductFull(projectId: string) {
  return request<{
    product_model: {
      purpose: string;
      users: string[];
      workflows: Array<{ name: string; steps: string[]; evidence_status: string }>;
      features: Array<{ name: string; type: string; files: string[]; evidence_status: string }>;
      confirmed_facts: string[];
      inferred_details: string[];
    };
    feature_discovery: {
      confirmed_issues: Array<{ type: string; title: string; evidence: string[] }>;
      inferred_opportunities: Array<{ type: string; title: string; evidence: string[] }>;
    };
    ux_intelligence: {
      inspected_files_count: number;
      findings: Array<{ file: string; category: string; detail: string }>;
      limitation: string;
    };
    architecture_evolution: {
      technical_debt_score: number;
      bottlenecks: Array<{ file: string; detail: string }>;
      refactoring_opportunities: Array<{ file: string; detail: string }>;
    };
  }>(`/product/${projectId}/analyze`, { method: "POST" });
}

export function fetchProductOverview(projectId: string) {
  return request<{
    product_model: {
      purpose: string;
      users: string[];
      features: Array<{ name: string; type: string; files: string[]; evidence_status: string }>;
      confirmed_facts: string[];
      inferred_details: string[];
    };
    metrics: {
      source_name: string | null;
      time_range: string | null;
      freshness: string;
      metrics: Record<string, unknown>;
      unavailable_metrics: string[];
    };
    recommendations: Array<{
      id: string;
      title: string;
      category: string;
      priority_score: number;
      status: string;
      evidence: string[];
      linked_milestone_id: string | null;
    }>;
    experiments: Array<{
      id: string;
      name: string;
      hypothesis: string;
      status: string;
      approved: boolean;
      statistically_significant: boolean;
      lift_percent: number | null;
    }>;
    roadmap: {
      milestones: Array<{ id: string; title: string; status: string }>;
    };
  }>(`/product/${projectId}/overview`);
}

export function actOnProductRecommendation(recId: string, action: "accept" | "reject" | "defer") {
  return request(`/product/recommendations/${recId}/action`, {
    method: "POST",
    body: JSON.stringify({ action }),
  });
}

export function promoteRecommendation(recId: string) {
  return request(`/product/recommendations/${recId}/promote`, { method: "POST" });
}

export function approveExperiment(experimentId: string) {
  return request(`/product/experiments/${experimentId}/approve`, {
    method: "POST",
    body: JSON.stringify({ user_approved: true }),
  });
}

// =========================================================================
// NEURON TITAN X — 120-Employee Virtual AI Company API
// =========================================================================

export interface CompanyFloor {
  floor_number: number;
  name: string;
  department_id: string | null;
  description: string;
  accent_color: string;
  layout?: { rooms: string[] };
  employee_count?: number;
  employees?: CompanyEmployee[];
}

export interface CompanyDepartment {
  id: string;
  name: string;
  floor_number: number;
  head_employee_id: string;
  description: string;
  accent_color: string;
  employee_count?: number;
  active_count?: number;
  failed_count?: number;
  completed_tasks?: number;
}

export interface CompanyEmployee {
  id: string;
  user_scope: string;
  employee_code: string;
  name: string;
  role: string;
  department_id: string;
  department_name: string;
  manager_id: string | null;
  floor_number: number;
  workstation_id: string;
  personality: string;
  system_prompt: string;
  memory_namespace: string;
  character_asset: string;
  status: string;
  current_task_id: string | null;
  performance_score: number;
  tasks_completed: number;
  tasks_failed: number;
  is_paused: number;
  updated_at: string;
  skills: string[];
  tools_allowlist: string[];
  appearance: Record<string, unknown>;
  voice_profile: { voice_name: string; speaking_rate_wpm: number; style?: string };
  direct_reports?: CompanyEmployee[];
}

export interface CompanyTask {
  id: string;
  project_id: string;
  assigned_employee_id: string;
  department_id: string;
  title: string;
  description: string;
  priority: number;
  status: string;
  dependencies_json: string;
  requires_approval: number;
  approved_by: string | null;
  result_summary?: string;
  deliverable_text?: string;
  assignee_name?: string;
  assignee_role?: string;
  validation_passed: number;
  error_message: string;
  created_at: string;
  completed_at: string | null;
}

export interface CompanyProject {
  id: string;
  title: string;
  objective: string;
  status: string;
  created_by: string;
  summary: string;
  created_at: string;
  completed_at: string | null;
  tasks?: CompanyTask[];
}

export interface ActiveCompanyMeeting {
  id: string;
  title: string;
  agenda: string;
  floor_number: number;
  department_id: string;
  department_name: string;
  room_type: "floor_conference" | "exec_boardroom";
  channel_id: string;
  participant_ids: string[];
  messages_count: number;
  transcript: Array<Record<string, unknown>>;
  started_at: string;
  expires_at: string;
}

export interface CompanyDashboard {
  user_scope: string;
  employees: {
    total: number;
    online: number;
    idle: number;
    active: number;
    blocked: number;
    failed: number;
  };
  projects_total: number;
  active_meetings?: ActiveCompanyMeeting[];
  tasks: {
    total: number;
    active_queue: number;
    pending_approvals: number;
    completed: number;
    failed: number;
  };
  messages_total: number;
  learning_records_total: number;
  floors: CompanyFloor[];
  departments: CompanyDepartment[];
  voice?: Record<string, unknown>;
}

export interface CompanyLearningRecord {
  id: string;
  scope: string;
  scope_id: string;
  source_type: string;
  title: string;
  lesson_content: string;
  stage: string;
  confidence_score: number;
  trusted: number;
  version: number;
  created_at: string;
}

export interface CompanyProposal {
  id: string;
  employee_id: string;
  proposed_instruction: string;
  rationale: string;
  status: string;
  reviewed_by: string | null;
  created_at: string;
}

export function fetchCompanyDashboard() {
  return request<CompanyDashboard>("/company/dashboard");
}

export function fetchCompanyFloors() {
  return request<CompanyFloor[]>("/company/floors");
}

export function fetchCompanyFloorDetail(floorNumber: number) {
  return request<CompanyFloor>(`/company/floors/${floorNumber}`);
}

export function fetchCompanyEmployees(params?: {
  department_id?: string;
  floor_number?: number;
  status?: string;
  search?: string;
  limit?: number;
}) {
  const sp = new URLSearchParams();
  if (params?.department_id) sp.set("department_id", params.department_id);
  if (params?.floor_number !== undefined) sp.set("floor_number", String(params.floor_number));
  if (params?.status) sp.set("status", params.status);
  if (params?.search) sp.set("search", params.search);
  if (params?.limit) sp.set("limit", String(params.limit));
  const qs = sp.toString() ? `?${sp.toString()}` : "";
  return request<CompanyEmployee[]>(`/company/employees${qs}`);
}

export function fetchCompanyEmployeeDetail(empId: string) {
  return request<CompanyEmployee>(`/company/employees/${empId}`);
}

export function pauseCompanyEmployee(empId: string) {
  return request<CompanyEmployee>(`/company/employees/${empId}/pause`, { method: "POST" });
}

export function resumeCompanyEmployee(empId: string) {
  return request<CompanyEmployee>(`/company/employees/${empId}/resume`, { method: "POST" });
}

export function dispatchCompanyObjective(
  objective: string,
  title?: string,
  executeNow = true,
  options?: {
    preferred_provider?: string;
    preferred_model?: string;
    mode?: "company" | "specialist";
    auto_learn?: boolean;
  }
) {
  return request<CompanyProject>("/company/objectives", {
    method: "POST",
    body: JSON.stringify({
      objective,
      title,
      execute_now: executeNow,
      preferred_provider: options?.preferred_provider || undefined,
      preferred_model: options?.preferred_model || undefined,
      mode: options?.mode ?? "company",
      auto_learn: options?.auto_learn ?? true,
    }),
  });
}

export function fetchCompanyProjects(limit = 20) {
  return request<CompanyProject[]>(`/company/projects?limit=${limit}`);
}

export function fetchCompanyProjectDetail(cprojId: string) {
  return request<CompanyProject>(`/company/projects/${cprojId}`);
}

export function approveCompanyTask(taskId: string) {
  return request<CompanyProject>(`/company/tasks/${taskId}/approve`, {
    method: "POST",
    body: JSON.stringify({ approved_by: "super_admin" }),
  });
}

export function cancelCompanyTask(taskId: string) {
  return request<CompanyTask>(`/company/tasks/${taskId}/cancel`, { method: "POST" });
}

export function fetchCompanyMessages(channelId?: string, limit = 60) {
  const qs = channelId ? `?channel_id=${encodeURIComponent(channelId)}&limit=${limit}` : `?limit=${limit}`;
  return request<Array<Record<string, unknown>>>(`/company/messages${qs}`);
}

export function holdCeoAllHands(title: string, agenda: string) {
  return request<ActiveCompanyMeeting>("/company/meetings/all-hands", {
    method: "POST",
    body: JSON.stringify({ title, agenda }),
  });
}

export function fetchActiveCompanyMeetings() {
  return request<ActiveCompanyMeeting[]>("/company/meetings/active");
}

export function conveneCompanyMeeting(payload: {
  title: string;
  agenda: string;
  department_id?: string | null;
  floor_number?: number | null;
  duration_seconds?: number;
}) {
  return request<ActiveCompanyMeeting>("/company/meetings", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function endCompanyMeeting(meetingId: string) {
  return request<{ ended: boolean; meeting_id: string; released_participants: number }>(
    `/company/meetings/${encodeURIComponent(meetingId)}/end`,
    { method: "POST" }
  );
}

export function assignCompanyEmployeeTask(
  empId: string,
  payload: {
    task: string;
    title?: string;
    project_id?: string | null;
    execute_async?: boolean;
    preferred_provider?: string | null;
    preferred_model?: string | null;
    auto_learn?: boolean;
  }
) {
  return request<CompanyProject>(`/company/employees/${encodeURIComponent(empId)}/assign`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchCompanyLearning(scope?: string) {
  const qs = scope ? `?scope=${encodeURIComponent(scope)}` : "";
  return request<CompanyLearningRecord[]>(`/company/learning${qs}`);
}

export function createCompanyLearning(payload: {
  scope: string;
  scope_id: string;
  source_type: string;
  title: string;
  lesson_content: string;
  trusted?: boolean;
}) {
  return request<CompanyLearningRecord>("/company/learning", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function deleteCompanyLearning(lessonId: string) {
  return request<{ deleted: boolean }>(`/company/learning/${lessonId}`, { method: "DELETE" });
}

export function fetchCompanyProposals(status?: string) {
  const qs = status ? `?status=${encodeURIComponent(status)}` : "";
  return request<CompanyProposal[]>(`/company/learning/proposals${qs}`);
}

export function reviewCompanyProposal(proposalId: string, approved: boolean) {
  return request<CompanyProposal>(`/company/learning/proposals/${proposalId}/review`, {
    method: "POST",
    body: JSON.stringify({ approved, reviewed_by: "super_admin" }),
  });
}

export function speakCompanyVoice(employeeId: string, text: string, priorityCategory = "agent_conversation") {
  return request<{ id: string; voice_name: string; speaking_rate_wpm: number; status: string }>(
    "/company/voice/speak",
    {
      method: "POST",
      body: JSON.stringify({ employee_id: employeeId, text, priority_category: priorityCategory }),
    }
  );
}

export function interruptCompanyVoice() {
  return request<{ interrupted: boolean }>("/company/voice/interrupt", { method: "POST" });
}

export function fetchCompanyAuditLogs(limit = 60) {
  return request<Array<Record<string, unknown>>>(`/company/audit-logs?limit=${limit}`);
}

export interface CompanyTrainingStatus {
  total_employees: number;
  frontier_upgraded_count: number;
  evaluated_employees_count: number;
  total_training_runs: number;
  avg_mastery_score: number;
  company_mastery_tier: string;
  tier_breakdown: Record<string, number>;
}

export function fetchCompanyTrainingStatus() {
  return request<CompanyTrainingStatus>("/company/training/status");
}

export function trainCompanyEmployee(
  empId: string,
  options?: { preferred_provider?: string; use_llm?: boolean; apply_playbook?: boolean }
) {
  return request<{
    employee_id: string;
    name: string;
    score: number;
    mastery_tier: string;
    provider_used: string;
    model_used: string;
  }>(`/company/training/employee/${empId}`, {
    method: "POST",
    body: JSON.stringify({
      preferred_provider: options?.preferred_provider || undefined,
      use_llm: options?.use_llm ?? true,
      apply_playbook: options?.apply_playbook ?? true,
    }),
  });
}

export function trainAllCompanyEmployees(options?: {
  preferred_provider?: string;
  use_llm?: boolean;
  apply_playbook?: boolean;
  limit?: number;
}) {
  return request<{
    trained_count: number;
    avg_score: number;
    mastery_tier: string;
    tier_breakdown: Record<string, number>;
  }>("/company/training/all", {
    method: "POST",
    body: JSON.stringify({
      preferred_provider: options?.preferred_provider || undefined,
      use_llm: options?.use_llm ?? false,
      apply_playbook: options?.apply_playbook ?? true,
      limit: options?.limit ?? 120,
    }),
  });
}

export function exportCompanySftDataset(minScore = 80) {
  return request<{
    exported_examples: number;
    min_score: number;
    format: string;
    path: string;
  }>(`/company/training/export-sft?min_score=${minScore}`, {
    method: "POST",
  });
}

export function fetchCompanyLivingWorldActivity() {
  return request<{
    departments: Record<string, {
      department_id: string;
      floor_number: number;
      active_employees: number;
      total_employees: number;
      activity_count: number;
      recent_activities: Array<{
        employee_id: string;
        employee_name: string;
        task_type: string;
        description: string;
        timestamp: string;
      }>;
      build_status: { status: string; last_run: string } | null;
      test_status: { status: string; last_run: string } | null;
      deploy_status: { status: string; last_run: string } | null;
      security_alerts: number;
      last_update: string;
    }>;
    global: {
      total_active: number;
      total_employees: number;
      timestamp: string;
    };
  }>("/company/living-world/activity");
}

export function fetchCompanyFloorActivity(floorNumber: number) {
  return request<{
    floor_number: number;
    departments: Record<string, {
      department_id: string;
      floor_number: number;
      active_employees: number;
      total_employees: number;
      activity_count: number;
      recent_activities: Array<{
        employee_id: string;
        employee_name: string;
        task_type: string;
        description: string;
        timestamp: string;
      }>;
      build_status: { status: string; last_run: string } | null;
      test_status: { status: string; last_run: string } | null;
      deploy_status: { status: string; last_run: string } | null;
      security_alerts: number;
      last_update: string;
    }>;
  }>(`/company/living-world/floor/${floorNumber}`);
}
