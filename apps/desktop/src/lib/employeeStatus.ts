/**
 * Canonical employee status mapping for NEURON TITAN X frontend.
 *
 * Mirrors backend/company/employee_status.py. Distinguishes task assignment
 * from actual execution so an employee never appears to be working simply
 * because a task was assigned.
 */
export type EmployeeStatus =
  | "available"
  | "assigned"
  | "analyzing"
  | "researching"
  | "planning"
  | "executing"
  | "verifying"
  | "reviewing"
  | "waiting"
  | "blocked"
  | "paused"
  | "failed"
  | "offline";

export const EXECUTION_STATUSES: Set<EmployeeStatus> = new Set([
  "executing",
  "verifying",
  "reviewing",
]);

export const STATUS_LABELS: Record<EmployeeStatus, string> = {
  available: "Available",
  assigned: "Assigned",
  analyzing: "Analyzing",
  researching: "Researching",
  planning: "Planning",
  executing: "Executing",
  verifying: "Verifying",
  reviewing: "Reviewing",
  waiting: "Waiting",
  blocked: "Blocked",
  paused: "Paused",
  failed: "Failed",
  offline: "Offline",
};

export const STATUS_ACCENTS: Record<EmployeeStatus, string> = {
  available: "#38bdf8",      // cyan
  assigned: "#a78bfa",       // violet
  analyzing: "#818cf8",      // indigo
  researching: "#818cf8",    // indigo
  planning: "#818cf8",       // indigo
  executing: "#34d399",      // emerald
  verifying: "#34d399",      // emerald
  reviewing: "#34d399",      // emerald
  waiting: "#fbbf24",        // amber
  blocked: "#fb7185",        // rose
  paused: "#64748b",         // slate
  failed: "#fb7185",         // rose
  offline: "#475569",        // muted slate
};

export function deriveEmployeeStatus(
  status: string | null | undefined,
  currentTaskId: string | null | undefined,
  isPaused: boolean | number | null | undefined,
): EmployeeStatus {
  const paused = isPaused === 1 || isPaused === true;
  if (paused) return "paused";

  const s = (status ?? "idle").toLowerCase();

  // Map legacy backend statuses to canonical values.
  const legacyMap: Record<string, EmployeeStatus> = {
    idle: "available",
    working: "executing",
    running: "executing",
    completed: "available",
    error: "failed",
  };
  if (s in legacyMap) return legacyMap[s];

  if (s === "offline") return "offline";
  if (EXECUTION_STATUSES.has(s as EmployeeStatus)) return s as EmployeeStatus;
  if (s === "waiting_approval") return "waiting";

  // Fallback: if there's a current task but status is idle/idle-like, the
  // employee is assigned but not yet executing.
  if (currentTaskId && (s === "idle" || s === "queued" || s === "assigned")) {
    return "assigned";
  }

  return "available";
}

export function isExecutingStatus(status: EmployeeStatus): boolean {
  return EXECUTION_STATUSES.has(status);
}

export function isBusyStatus(status: EmployeeStatus): boolean {
  return status !== "available" && status !== "offline";
}

export function isOfflineStatus(status: EmployeeStatus): boolean {
  return status === "offline";
}
