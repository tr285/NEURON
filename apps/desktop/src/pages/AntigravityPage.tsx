import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Plug,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wrench,
} from "lucide-react";
import {
  fetchAntigravityStatus,
  installAntigravityConfig,
  testAntigravityHandshake,
  uninstallAntigravityConfig,
} from "../lib/api";
import type {
  AntigravityStatusResponse,
  McpHandshakeTestResult,
} from "../lib/types";

export function AntigravityPage() {
  const [status, setStatus] = useState<AntigravityStatusResponse | null>(null);
  const [handshake, setHandshake] = useState<McpHandshakeTestResult | null>(null);
  const [testing, setTesting] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await fetchAntigravityStatus();
      setStatus(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Antigravity status");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleTest = async () => {
    setTesting(true);
    setError(null);
    try {
      const res = await testAntigravityHandshake();
      setHandshake(res);
      await load();
    } catch (err) {
      setHandshake(null);
      setError(err instanceof Error ? err.message : "MCP handshake failed");
    } finally {
      setTesting(false);
    }
  };

  const handleInstall = async (scope: "workspace" | "global") => {
    setBusy(true);
    setError(null);
    try {
      await installAntigravityConfig(scope);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Install failed");
    } finally {
      setBusy(false);
    }
  };

  const handleUninstall = async (scope: "workspace" | "global") => {
    setBusy(true);
    setError(null);
    try {
      await uninstallAntigravityConfig(scope);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Uninstall failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Antigravity MCP Bridge
          </h1>
          <p className="text-xs text-zinc-400">
            Local stdio Model Context Protocol (MCP) server exposing NEURON intelligence to Google Antigravity
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={testing}
            onClick={() => void handleTest()}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            <Plug className="h-3.5 w-3.5" />
            {testing ? "Testing Handshake..." : "Test MCP Connection"}
          </button>
          <button
            type="button"
            onClick={() => void load()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {/* Handshake Status */}
      <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            {handshake?.connected ? (
              <CheckCircle2 className="h-5 w-5 text-emerald-400" />
            ) : (
              <Sparkles className="h-5 w-5 text-zinc-500" />
            )}
            <div>
              <div className="text-xs font-semibold text-zinc-100">
                {handshake?.connected
                  ? `Verified MCP Handshake (${handshake.server_name}, protocol ${handshake.protocol_version})`
                  : "Not Yet Verified — Click 'Test MCP Connection' to run a live stdio handshake"}
              </div>
              {handshake && (
                <div className="mt-0.5 font-mono text-[11px] text-zinc-400">
                  {handshake.tools_count} tools discovered • init {handshake.init_latency_ms} ms • total {handshake.total_handshake_ms} ms
                </div>
              )}
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded bg-zinc-800 px-2 py-1 text-[10px] text-zinc-300">
            <ShieldCheck className="h-3 w-3 text-indigo-400" />
            stdio local-only
          </span>
        </div>

        {handshake && (
          <div className="mt-3 flex flex-wrap gap-1.5 border-t border-zinc-800 pt-3">
            {handshake.tools.map((t) => (
              <span
                key={t}
                className="rounded border border-zinc-800 bg-obsidian-950 px-2 py-0.5 font-mono text-[10px] text-indigo-300"
              >
                {t}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* Config Installers */}
      {status && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {(["workspace_config", "global_config"] as const).map((key) => {
            const cfg = status[key];
            return (
              <div
                key={cfg.scope}
                className="space-y-3 rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold capitalize text-zinc-100">
                    {cfg.scope} Configuration
                  </span>
                  <span
                    className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                      cfg.neuron_installed
                        ? "bg-emerald-500/15 text-emerald-300"
                        : "bg-zinc-800 text-zinc-400"
                    }`}
                  >
                    {cfg.neuron_installed ? "Installed" : "Not Installed"}
                  </span>
                </div>
                <div className="truncate font-mono text-[11px] text-zinc-400">
                  {cfg.config_path}
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void handleInstall(cfg.scope)}
                    className="rounded-lg bg-zinc-800 px-3 py-1.5 text-xs font-medium text-zinc-100 hover:bg-zinc-700"
                  >
                    Install / Update
                  </button>
                  {cfg.neuron_installed && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => void handleUninstall(cfg.scope)}
                      className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 px-2.5 py-1.5 text-xs text-rose-400 hover:border-rose-500/40"
                    >
                      <Trash2 className="h-3 w-3" />
                      Remove
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Recent MCP Tool Calls */}
      <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4">
        <h2 className="flex items-center gap-2 text-xs font-semibold text-zinc-200">
          <Wrench className="h-3.5 w-3.5 text-indigo-400" />
          Recent MCP Tool Calls ({status?.recent_tool_calls.length ?? 0})
        </h2>
        <div className="mt-3 space-y-1.5">
          {status?.recent_tool_calls.length ? (
            status.recent_tool_calls.map((c) => (
              <div
                key={c.id}
                className="flex items-center justify-between rounded bg-obsidian-950 px-3 py-2 text-[11px]"
              >
                <span className="font-mono text-zinc-200">{c.summary}</span>
                <span className="font-mono text-zinc-500">
                  {new Date(c.created_at).toLocaleTimeString()}
                </span>
              </div>
            ))
          ) : (
            <div className="text-xs text-zinc-500">No MCP tool calls recorded yet.</div>
          )}
        </div>
      </div>
    </div>
  );
}
