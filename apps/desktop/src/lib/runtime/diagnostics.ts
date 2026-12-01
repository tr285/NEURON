export interface DiagnosticEntry {
  id: string;
  level: "info" | "warn" | "error";
  message: string;
  timestamp: string;
}

const MAX_LOGS = 50;
const entries: DiagnosticEntry[] = [];
const listeners = new Set<() => void>();

export function recordDiagnostic(level: DiagnosticEntry["level"], message: string): void {
  entries.unshift({
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    level,
    message: message.slice(0, 400),
    timestamp: new Date().toISOString(),
  });
  if (entries.length > MAX_LOGS) {
    entries.length = MAX_LOGS;
  }
  listeners.forEach((cb) => cb());
}

export function getDiagnostics(): DiagnosticEntry[] {
  return [...entries];
}

export function subscribeDiagnostics(cb: () => void): () => void {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

let installed = false;
export function installGlobalDiagnostics(): void {
  if (installed || typeof window === "undefined") return;
  installed = true;

  window.addEventListener("error", (event) => {
    recordDiagnostic("error", `Window error: ${event.message || "Unknown error"}`);
  });

  window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason instanceof Error ? event.reason.message : String(event.reason);
    recordDiagnostic("error", `Unhandled rejection: ${reason}`);
  });
}
