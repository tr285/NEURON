import { getApiBase } from "@shared/runtimeConfig";

export function getApiBaseUrl(): string {
  return getApiBase();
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

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status = 0, code = "NETWORK_ERROR") {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  const apiBase = getApiBaseUrl();
  try {
    response = await fetch(`${apiBase}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(init?.headers ?? {}),
      },
    });
  } catch (err) {
    throw new ApiClientError(
      err instanceof Error ? err.message : `Unable to reach NEURON backend on ${apiBase}`
    );
  }

  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = `Request failed with status ${response.status}`;
    try {
      const body = (await response.json()) as {
        error?: { code?: string; message?: string };
      };
      if (body.error?.code) code = body.error.code;
      if (body.error?.message) message = body.error.message;
    } catch {
      // Ignore non-JSON error bodies
    }
    throw new ApiClientError(message, response.status, code);
  }

  return (await response.json()) as T;
}

export const neuronApi = {
  getOverview: () => requestJson<OverviewResponse>("/overview"),
  listSettings: () => requestJson<SettingItem[]>("/settings"),
  updateSetting: (key: string, value: string) =>
    requestJson<SettingItem>(`/settings/${encodeURIComponent(key)}`, {
      method: "PUT",
      body: JSON.stringify({ value }),
    }),
};
