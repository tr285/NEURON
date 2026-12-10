export type NavSection =
  | "world"
  | "command"
  | "coding"
  | "product"
  | "organization"
  | "company"
  | "director"
  | "mac_twin"
  | "overview"
  | "brain"
  | "projects"
  | "explorer"
  | "memory"
  | "graph"
  | "intelligence"
  | "cnn"
  | "reports"
  | "antigravity"
  | "activity"
  | "account"
  | "admin"
  | "settings";

export interface OnlineModelCapability {
  model_id: string;
  provider_name: string;
  display_name: string;
  context_window: number;
  is_free_tier: boolean;
  supports_streaming: boolean;
  tier: string;
}

export interface OnlineProviderInfo {
  id: string;
  name: string;
  provider_type: string;
  base_url: string;
  enabled: boolean;
  allow_paid: boolean;
  health_status: string;
  avg_latency_ms: number;
  requests_count: number;
  error_count: number;
  quota_exhausted: boolean;
  has_api_key: boolean;
  models: OnlineModelCapability[];
  config: Record<string, unknown>;
}

export interface CodingTaskRecord {
  id: string;
  project_id: string | null;
  prompt: string;
  status: string;
  mode: string;
  complexity: string;
  selected_provider: string | null;
  selected_model: string | null;
  git_branch: string | null;
  git_checkpoint_sha: string | null;
  plan: {
    summary?: string;
    steps?: string[];
    previews?: Array<{ file_path: string; action: string; unified_diff: string }>;
  };
  verification: {
    verified?: boolean;
    summary?: { passed: number; failed: number; skipped: number; unverified: number };
    passed?: Array<{ name: string; category: string; status: string; details: string }>;
    failed?: Array<{ name: string; category: string; status: string; details: string }>;
    skipped?: Array<{ name: string; category: string; status: string; details: string }>;
    unverified?: Array<{ name: string; category: string; status: string; details: string }>;
    test_output?: string;
  };
  agent_states: Record<string, string>;
  result_summary: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface CodingTaskLog {
  id: string;
  task_id: string;
  agent_id: string;
  level: string;
  message: string;
  created_at: string;
}

export interface RepositoryMapData {
  project_id: string;
  root_path: string;
  languages: Record<string, number>;
  frameworks: string[];
  dependencies: string[];
  api_endpoints: Array<{ method: string; path: string; file: string }>;
  database_tables: Array<{ table: string; file: string }>;
  config_files: string[];
  total_files: number;
  excluded_sensitive_count: number;
}

export interface CodingCommandHistoryItem {
  id: string;
  task_id: string | null;
  command: string;
  exit_code: number | null;
  stdout: string;
  stderr: string;
  duration_ms: number;
  allowed: number;
  created_at: string;
}

export interface ProjectArchitectureReport {
  project_id: string;
  frontend_framework: string;
  backend_framework: string;
  database: string;
  api_architecture: string;
  authentication_design: string;
  state_management: string;
  testing_framework: string;
  build_system: string;
  deployment_config: string[];
  entry_points: string[];
  markdown: string;
}

export interface ProjectImpactReport {
  project_id: string;
  directly_affected_files: string[];
  indirectly_affected_files: string[];
  dependent_modules: string[];
  potential_breaking_changes: string[];
  required_regression_tests: string[];
  risk_level: string;
}

export interface ProjectSemanticSearchResult {
  project_id: string;
  query: string;
  search_type: string;
  files: Array<{ id: string; relative_path: string; language?: string }>;
  symbols: Array<{ name: string; symbol_type: string; relative_path: string; start_line: number }>;
  memories: Array<{ id: string; title: string; category: string; content: string }>;
}

export interface ProjectPersistentMemory {
  project_id: string;
  memories: Array<{ id: string; title: string; category: string; memory_type: string; content: string }>;
  decisions: Array<{ id: string; title: string; status: string; decision: string }>;
  issues: Array<{ id: string; title: string; category: string; verification_status: string }>;
}

export interface DatabaseHealth {
  connected: boolean;
  journal_mode: string;
  integrity_ok: boolean;
  schema_version: number;
  size_bytes: number;
}

export interface HealthResponse {
  status: "healthy" | "degraded";
  service: string;
  version: string;
  environment: string;
  offline_mode: boolean;
  timestamp: string;
  database: DatabaseHealth;
}

export interface SystemResourcesResponse {
  cpu_percent: number;
  process_cpu_percent: number;
  memory_used_mb: number;
  memory_total_mb: number;
  memory_percent: number;
  process_memory_mb: number;
  disk_free_gb: number;
  disk_total_gb: number;
  database_size_bytes: number;
  uptime_seconds: number;
  architecture: string;
  os_version: string;
}

export interface DatabaseOverviewResponse {
  journal_mode: string;
  integrity_ok: boolean;
  schema_version: number;
  applied_migrations: number[];
  pending_migrations: number[];
  database_size_bytes: number;
  table_counts: Record<string, number>;
}

export interface OverviewResponse {
  health: HealthResponse;
  resources: SystemResourcesResponse;
  database: DatabaseOverviewResponse;
}

export interface SettingItem {
  key: string;
  value: string;
  value_type: "string" | "number" | "boolean" | "json";
  description: string;
  updated_at: string;
}

export interface ProjectSummary {
  id: string;
  name: string;
  slug: string;
  root_path: string;
  description: string;
  status: "active" | "paused" | "archived";
  primary_language: string | null;
  last_indexed_at: string | null;
  created_at: string;
  updated_at: string;
  file_count: number;
  total_size_bytes: number;
  error_count: number;
  latest_job_status: string | null;
}

export interface ProjectDetail extends ProjectSummary {
  languages: Record<string, number>;
  symbol_count: number;
}

export interface IndexingJob {
  id: string;
  project_id: string;
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  total_files: number;
  processed_files: number;
  new_files: number;
  modified_files: number;
  unchanged_files: number;
  deleted_files: number;
  renamed_files: number;
  error_count: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface IndexedFile {
  id: string;
  project_id: string;
  relative_path: string;
  extension: string;
  language: string | null;
  size_bytes: number;
  last_modified_at: string | null;
  indexed_at: string | null;
  mime_type: string | null;
  encoding: string | null;
  classification: string;
  indexing_status: string;
  secret_detected: number;
  parse_error: string | null;
  summary: string;
}

export interface IndexingError {
  id: string;
  project_id: string;
  job_id: string | null;
  file_path: string;
  error_type: string;
  message: string;
  created_at: string;
}

export interface CodeSymbol {
  name: string;
  qualified_name: string;
  symbol_type: string;
  signature: string | null;
  start_line: number;
  end_line: number;
  docstring: string | null;
}

export interface FileImport {
  module_name: string;
  imported_names_json: string;
  line_number: number;
  is_relative: number;
}

export interface FileDetails extends IndexedFile {
  symbols: CodeSymbol[];
  imports: FileImport[];
  metadata: Record<string, string>;
}

export interface FileSearchHit {
  id: string;
  project_id: string;
  relative_path: string;
  language: string | null;
  summary: string;
  indexing_status: string;
}

export interface MemorySource {
  id: string;
  memory_id: string;
  source_type: string;
  source_id: string | null;
  source_path: string | null;
  line_number: number | null;
  evidence_excerpt: string;
}

export interface MemoryItem {
  id: string;
  project_id: string | null;
  title: string;
  content: string;
  memory_type: string;
  category: string;
  lifecycle_status: string;
  source: string;
  importance: number;
  tags: string[];
  is_pinned: number;
  version: number;
  source_count?: number;
  sources?: MemorySource[];
  relevance_score?: number;
  created_at: string;
  updated_at: string;
}

export interface MemoryVersion {
  id: string;
  memory_id: string;
  version: number;
  title: string;
  content: string;
  lifecycle_status: string;
  change_reason: string;
  created_at: string;
}

export interface GraphNode {
  id: string;
  project_id: string | null;
  name: string;
  entity_type: string;
  description: string;
  source_ref: string;
  properties: Record<string, unknown>;
}

export interface GraphEdge {
  id: string;
  source_entity_id: string;
  target_entity_id: string;
  relationship_type: string;
  source_evidence: string;
  confidence: number;
  verification_status: string;
  weight: number;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface ActivityEvent {
  id: string;
  project_id: string | null;
  event_type: string;
  actor: string;
  summary: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface ContextPackage {
  package_id: string;
  project_id: string | null;
  task: string;
  intent: {
    category: string;
    confidence: number;
    objective: string;
    technologies: string[];
    target_components: string[];
  };
  project_summary: string;
  relevant_files: Array<{ id: string; relative_path: string; language: string | null; summary: string; score: number }>;
  relevant_symbols: Array<{ name: string; type: string; file_path: string; start_line: number; end_line: number }>;
  relevant_memories: Array<{ id: string; title: string; category: string; content: string; lifecycle_status: string }>;
  decisions: Array<{ id: string; title: string; status: string; decision: string; reason: string }>;
  known_issues: Array<{ id: string; title: string; verification_status: string; description: string }>;
  verified_solutions: Array<{ id: string; title: string; solution: string; source_evidence: string }>;
  dependencies: string[];
  source_references: Array<{ type: string; path: string; start_line?: number; end_line?: number }>;
  missing_information: string[];
  estimated_token_count: number;
  context_budget: number;
  full_project_tokens: number;
  context_reduction_percent: number;
  retrieval_latency_ms: number;
  preparation_latency_ms: number;
  freshness_status: string;
  cache_hit: boolean;
  generated_at: string;
}

export interface IntelligenceMetrics {
  total_preparations: number;
  cache_hits: number;
  cache_misses: number;
  avg_retrieval_latency_ms: number;
  avg_preparation_latency_ms: number;
  avg_selected_tokens: number;
  avg_full_project_tokens: number;
}

export interface CacheStats {
  total_entries: number;
  valid_entries: number;
  total_hits: number;
}

export interface TechnicalReport {
  id: string;
  project_id: string | null;
  title: string;
  report_type: string;
  format: string;
  content: string;
  created_at: string;
  updated_at: string;
}

export interface AntigravityConfigStatus {
  scope: "workspace" | "global";
  config_path: string;
  exists: boolean;
  valid_json: boolean;
  neuron_installed: boolean;
  error: string | null;
}

export interface AntigravityStatusResponse {
  workspace_config: AntigravityConfigStatus;
  global_config: AntigravityConfigStatus;
  recent_tool_calls: Array<{
    id: string;
    summary: string;
    payload_json: string;
    created_at: string;
  }>;
}

export interface McpHandshakeTestResult {
  connected: boolean;
  server_name: string;
  protocol_version: string;
  tools_count: number;
  tools: string[];
  init_latency_ms: number;
  total_handshake_ms: number;
  sample_status_ok: boolean;
}

export interface LiveEvent {
  seq: number;
  event_id: string;
  event_type: string;
  timestamp: string;
  project_id: string | null;
  source_entity: string | null;
  target_entity: string | null;
  operation_status: string;
  duration_ms: number | null;
  metadata: Record<string, unknown>;
}

export interface DashboardSummary {
  counts: {
    projects: number;
    files: number;
    symbols: number;
    memories: number;
    entities: number;
    relationships: number;
    decisions: number;
    issues: number;
    reports: number;
    context_packages: number;
  };
  mcp: {
    workspace_installed: boolean;
    global_installed: boolean;
  };
  database: {
    journal_mode: string;
    integrity_ok: boolean;
    schema_version: number;
    size_bytes: number;
  };
  resources: {
    cpu_percent: number;
    process_cpu_percent: number;
    memory_used_mb: number;
    memory_total_mb: number;
    memory_percent: number;
    process_memory_mb: number;
    disk_free_gb: number;
  };
  offline_mode: boolean;
}

export interface ProjectInsight {
  id: string;
  project_id: string;
  category: string;
  severity: "informational" | "low" | "medium" | "high" | "critical";
  description: string;
  supporting_evidence: string;
  source_paths: string[];
  confidence: number;
  suggested_action: string;
  status: string;
  created_at: string;
}

export interface ProjectHealth {
  id: string;
  project_id: string;
  health_score: number;
  git_branch: string | null;
  git_dirty_count: number;
  unresolved_issues: number;
  stale_memories: number;
  open_insights: number;
  error_count: number;
  dependency_count: number;
  summary: string;
}

export interface NotificationRecord {
  id: string;
  project_id: string | null;
  category: string;
  severity: string;
  title: string;
  message: string;
  source_path: string | null;
  recommendation: string;
  status: "unread" | "read" | "dismissed" | "snoozed";
  created_at: string;
}

export interface WorldLocation {
  id: string;
  name: string;
  district_type: string;
  description: string;
  pos_x: number;
  pos_y: number;
  pos_z: number;
  accent_color: string;
}

export interface WorldAgent {
  id: string;
  name: string;
  role: string;
  description: string;
  avatar_color: string;
  home_location_id: string;
  current_location_id: string;
  current_task_id: string | null;
  objective: string;
  state: string;
  status_message: string;
  project_id: string | null;
  is_paused?: number;
  updated_at: string;
}

export interface WorldTask {
  id: string;
  project_id: string | null;
  objective: string;
  status: string;
  progress: number;
  result_summary: string;
  created_at: string;
}

export interface WorldMessage {
  id: string;
  conversation_id: string;
  task_id: string | null;
  sender_id: string;
  receiver_id: string | null;
  message_content: string;
  message_type: string;
  created_at: string;
}

export interface WorldSettings {
  is_paused: number;
  simulation_speed: number;
  quality_preset: "low" | "balanced" | "medium" | "high" | "cinematic";
  effects_enabled: number;
}

export interface WorldStateResponse {
  locations: WorldLocation[];
  agents: WorldAgent[];
  relationships: Array<{ id: string; source_agent_id: string; target_agent_id: string; relationship_type: string }>;
  recent_tasks: WorldTask[];
  settings: WorldSettings;
}

export interface CNNInspectResult {
  mode: "demonstration" | "user_matrix";
  disclaimer: string;
  input_label: string;
  input_shape: [number, number];
  input_grid: number[][];
  layers: Array<{ name: string; type: string; shape: number[] }>;
  feature_maps: Record<string, number[][]>;
  pooled_maps: Record<string, number[][]>;
  flattened_length: number;
  logits: number[];
  predictions: Array<{ label: string; probability: number }>;
}

// --- Phase 9: Collective Intelligence & Human Director Mode ---

export interface CollectiveObjective {
  id: string;
  project_id: string | null;
  objective_text: string;
  execution_mode: "supervised" | "collaborative" | "autonomous_readonly";
  priority: "low" | "normal" | "high" | "critical";
  permission_level: number;
  selected_agents: string[];
  status: string;
  progress: number;
  final_report: {
    summary?: string;
    verified_findings_count?: number;
    unverified_or_open_count?: number;
    conflicts_count?: number;
    review_decision?: string;
    verified_findings?: CollectiveFinding[];
    open_questions?: CollectiveFinding[];
  };
  metrics: {
    duration_ms?: number;
    tasks_executed?: number;
    model_requests?: number;
    tokens_used?: number;
    cache_hits?: number;
  };
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface CollectivePlanTask {
  id: string;
  plan_id: string;
  objective_id: string;
  title: string;
  description: string;
  assigned_agent_id: string;
  required_capability: string;
  priority: number;
  status: string;
  dependencies: string[];
  expected_result: string;
  required_permission_level: number;
  actual_result: Record<string, unknown>;
  error_details: string | null;
}

export interface CollectiveFinding {
  id: string;
  objective_id: string;
  task_id: string | null;
  agent_id: string;
  finding_type: string;
  verification_status: string;
  title: string;
  content: string;
  evidence_refs: Array<Record<string, unknown>>;
  confidence: number;
  is_disputed: number;
  created_at: string;
}

export interface CollectiveConflict {
  id: string;
  objective_id: string;
  description: string;
  status: string;
  resolution_summary: string;
  resolved_by_agent_id: string | null;
}

export interface CollectiveReview {
  id: string;
  objective_id: string;
  reviewer_agent_id: string;
  decision: string;
  comments: string;
  unsupported_claims: Array<Record<string, unknown>>;
  verified_evidence: Array<Record<string, unknown>>;
}

export interface CollectiveApproval {
  id: string;
  objective_id: string;
  task_id: string;
  agent_id: string;
  action_name: string;
  permission_level: number;
  risk_explanation: string;
  status: "pending" | "approved" | "rejected";
  decided_by: string | null;
  created_at: string;
}

export interface CollectiveObjectiveDetail {
  objective: CollectiveObjective;
  plan: { id: string; plan_summary: string; status: string } | null;
  tasks: CollectivePlanTask[];
  findings: CollectiveFinding[];
  conflicts: CollectiveConflict[];
  reviews: CollectiveReview[];
  approvals: CollectiveApproval[];
  messages: WorldMessage[];
}

// --- Phase 9.1: Living Digital Laboratory, Mac Twin, Voice, & Computer Control ---

export interface DigitalTwinNode {
  id: string;
  source_id: string | null;
  project_id: string | null;
  entity_type: string;
  label: string;
  identifier: string;
  parent_entity_id: string | null;
  level: number;
  metadata: Record<string, unknown>;
  last_observed_at: string;
}

export interface DigitalTwinEdge {
  id: string;
  source_entity_id: string;
  target_entity_id: string;
  relationship_type: string;
  provenance: string;
  weight: number;
}

export interface DigitalTwinEntityDetail {
  entity: DigitalTwinNode;
  parents: Array<{ relationship_type: string; provenance: string; id: string; label: string; entity_type: string }>;
  children: Array<{ relationship_type: string; provenance: string; id: string; label: string; entity_type: string }>;
  permitted_actions: string[];
}

export interface WorkstationSession {
  agent_id: string;
  agent_name: string;
  role: string;
  state: string;
  status_message: string;
  location_id: string;
  current_task: string;
  active_operation: string;
  tool_invoked: string;
  task_status: string;
  output: Record<string, unknown>;
  error_message: string | null;
  findings: Array<{ id: string; title: string; content: string; verification_status: string; evidence_refs: Array<Record<string, unknown>> }>;
  messages: WorldMessage[];
}

export interface MacSourceItem {
  id: string;
  source_type: string;
  name: string;
  path_or_identifier: string;
  status: "authorized" | "paused" | "revoked";
  exclude_patterns: string[];
  created_at: string;
}

export interface MacCommandStep {
  index: number;
  text: string;
  intent: string;
  tool: string;
  target: string;
  level: number;
  requires_approval: boolean;
  status: string;
  result: unknown;
}

export interface MacCommandItem {
  id: string;
  raw_command: string;
  parsed_intent: string;
  tool_name: string;
  permission_level: number;
  requires_approval: number;
  approval_status: string;
  execution_status: string;
  steps: MacCommandStep[];
  current_step_index: number;
  result: Record<string, unknown>;
  created_at: string;
}

export interface VoiceSettings {
  enabled: boolean;
  rate_wpm: number;
  muted_agents: string[];
  macos_say_available: boolean;
  agent_voices: Record<string, string>;
}

export interface ComputerControlStatus {
  session: {
    id: string;
    enabled: boolean;
    accessibility_granted: boolean;
    active_task: string;
    target_app: string;
    last_verified_state: string;
    guidance: string;
  };
  audit: Array<{
    id: string;
    action_type: string;
    target_app: string;
    target_control: string;
    status: string;
    verified_result: string;
    created_at: string;
  }>;
}

export interface OrionManagerReport {
  query: string;
  generated_at: string;
  latest_objective: CollectiveObjective | null;
  agents: WorldAgent[];
  workstations: WorkstationSession[];
  counts: {
    completed_tasks: number;
    active_tasks: number;
    blocked_tasks: number;
    pending_approvals: number;
    findings: number;
  };
  review_decision: string;
  recent_findings: CollectiveFinding[];
  spoken_summary: string;
  voice_playback?: { id: string; status: string; voice_name: string };
}

export interface OrgEmployee {
  id: string;
  world_agent_id: string | null;
  name: string;
  employee_type: "human" | "ai_agent";
  role: string;
  department: string;
  reports_to_id: string | null;
  reports_to_name: string | null;
  reference_image_path: string | null;
  character_asset_path: string;
  workstation_location_id: string;
  availability: string;
  current_activity: string;
  world_state?: string;
  world_status?: string;
  current_location_id?: string;
  appearance_spec: Record<string, string>;
}

export interface OrgExecutiveReport {
  id: string;
  report_type: string;
  prepared_by_id: string;
  prepared_by_name?: string;
  recipient_id: string;
  recipient_name?: string;
  prompt_text: string;
  report_text: string;
  metrics_json?: string;
  metrics?: Record<string, number>;
  spoken_via_tts: number | boolean;
  created_at: string;
}

export interface OrgCandidate {
  id: string;
  candidate_label: string;
  target_role: string;
  stage: string;
  interview_at: string | null;
  feedback_summary: string;
  is_simulated_test_data: number;
}

export interface OrgMeeting {
  id: string;
  title: string;
  meeting_type: string;
  called_by_id: string;
  called_by_name?: string;
  location_id: string;
  status: string;
  agenda: string;
  summary: string;
  created_at: string;
  participants?: Array<{
    employee_id: string;
    name: string;
    role: string;
    department: string;
    employee_type: string;
    seat_index: number;
    participant_state: string;
  }>;
  messages?: Array<{
    id: string;
    speaker_id: string;
    speaker_name: string;
    speaker_role: string;
    message_type: string;
    content: string;
    created_at: string;
  }>;
}

export interface OrgOverviewResponse {
  employees: OrgEmployee[];
  counts: { total: number; humans: number; ai_agents: number };
  recent_communications: Array<{
    id: string;
    sender_name: string | null;
    receiver_name: string | null;
    message_content: string;
    message_type: string;
    created_at: string;
  }>;
  executive_reports: OrgExecutiveReport[];
  recruitment_candidates: OrgCandidate[];
  meetings: OrgMeeting[];
}
