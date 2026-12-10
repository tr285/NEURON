export type CommandModuleId =
  | "orchestrator"
  | "coordination"
  | "workflows"
  | "departments"
  | "comms"
  | "health"
  | "governance"
  | "voice"
  | "memory"
  | "analytics";

export const COMMAND_SCREENS: Array<{
  id: CommandModuleId;
  title: string;
  subtitle: string;
  accent: string;
}> = [
  { id: "orchestrator", title: "SELF-THINKING ORCHESTRATOR", subtitle: "CEO DAG · Hugging Face & Multi-Provider", accent: "#48DDF5" },
  { id: "coordination", title: "AGENT COORDINATION", subtitle: "120-Employee Registry · Live Dispatch", accent: "#3987FF" },
  { id: "workflows", title: "WORKFLOW MONITORING", subtitle: "Active Pipelines & Approval Gates", accent: "#55D69E" },
  { id: "departments", title: "DEPARTMENT PERFORMANCE", subtitle: "12 Operational Divisions · Floors 0–10", accent: "#48DDF5" },
  { id: "comms", title: "LIVE COMMUNICATIONS", subtitle: "Controlled Channels & Executive Sync", accent: "#38bdf8" },
  { id: "health", title: "SYSTEM HEALTH", subtitle: "FastAPI · SQLite WAL v17 · WebSocket", accent: "#55D69E" },
  { id: "governance", title: "GOVERNANCE & SECURITY", subtitle: "Super Admin · RBAC · Audit Trail", accent: "#F2A65A" },
  { id: "voice", title: "PRIORITY VOICE SCHEDULER", subtitle: "25 Neural Voices · Interrupt Queue", accent: "#3987FF" },
  { id: "memory", title: "MEMORY & SELF-LEARNING", subtitle: "8-Stage Pipeline · Frontier Playbooks", accent: "#48DDF5" },
  { id: "analytics", title: "COMPANY ANALYTICS", subtitle: "Mastery Tiers · Throughput Metrics", accent: "#38bdf8" },
];
