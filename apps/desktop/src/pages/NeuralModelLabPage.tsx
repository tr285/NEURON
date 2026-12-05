import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  KeyRound,
  Layers,
  Lock,
  Plug,
  RefreshCw,
  Send,
  ShieldAlert,
  Trash2,
  Upload,
} from "lucide-react";
import {
  deleteProviderKey,
  fetchAvailableModels,
  fetchModelSettings,
  fetchOnlineProviders,
  inspectCnnPipeline,
  runFreeModelInference,
  saveProviderKey,
  testOnlineProvider,
  toggleOnlineProvider,
  updateModelSettings,
  type ModelLabSettings,
} from "../lib/api";
import type {
  CNNInspectResult,
  OnlineModelCapability,
  OnlineProviderInfo,
} from "../lib/types";

function MatrixHeatmap({ grid, title }: { grid: number[][]; title: string }) {
  const flat = grid.flat();
  const maxVal = Math.max(0.0001, ...flat.map((v) => Math.abs(v)));
  return (
    <div className="rounded-lg border border-zinc-800 bg-obsidian-950 p-3">
      <div className="mb-2 font-mono text-[11px] text-zinc-300">
        {title} ({grid.length}×{grid[0]?.length ?? 0})
      </div>
      <div
        className="grid gap-[1px]"
        style={{ gridTemplateColumns: `repeat(${grid[0]?.length ?? 1}, minmax(0, 1fr))` }}
      >
        {flat.map((val, idx) => {
          const intensity = Math.min(1, Math.abs(val) / maxVal);
          return (
            <div
              key={idx}
              className="aspect-square rounded-[1px]"
              style={{ backgroundColor: `rgba(34, 211, 238, ${0.08 + intensity * 0.92})` }}
              title={val.toFixed(3)}
            />
          );
        })}
      </div>
    </div>
  );
}

export function NeuralModelLabPage() {
  const [data, setData] = useState<CNNInspectResult | null>(null);
  const [selectedLayer, setSelectedLayer] = useState(0);
  const [error, setError] = useState<string | null>(null);

  // Cloud Inference & Direct App API Key Storage state
  const [selectedProviderName, setSelectedProviderName] = useState<string>("huggingface");
  const [providers, setProviders] = useState<OnlineProviderInfo[]>([]);
  const [allModels, setAllModels] = useState<OnlineModelCapability[]>([]);
  const [modelSettings, setModelSettings] = useState<ModelLabSettings | null>(null);
  const [apiKeyInput, setApiKeyInput] = useState("");
  const [providerMsg, setProviderMsg] = useState<string | null>(null);
  const [providerErr, setProviderErr] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{
    healthy: boolean;
    latency_ms?: number;
    reason?: string;
    discovered_models?: number;
  } | null>(null);
  const [busyProvider, setBusyProvider] = useState(false);
  const [promptInput, setPromptInput] = useState("Reply with one short sentence confirming NEURON free-model inference works.");
  const [inferResult, setInferResult] = useState<{
    model: string;
    text: string;
    latency_ms: number;
    cost_usd: number;
  } | null>(null);

  const loadProviders = useCallback(async () => {
    try {
      const [provs, mods, cfg] = await Promise.all([
        fetchOnlineProviders(),
        fetchAvailableModels(),
        fetchModelSettings(),
      ]);
      setProviders(provs);
      setAllModels(mods);
      setModelSettings(cfg);
      setProviderErr(null);
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : "Failed to load provider status");
    }
  }, []);

  useEffect(() => {
    void inspectCnnPipeline()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load CNN Lab"));
    void loadProviders();
  }, [loadProviders]);

  const activeProvider = providers.find((p) => p.name === selectedProviderName);
  const freeModels = allModels.filter(
    (m) => m.provider_name === selectedProviderName && m.is_free_tier
  );

  const handleSaveKey = async () => {
    if (!apiKeyInput.trim()) return;
    setBusyProvider(true);
    setProviderErr(null);
    setProviderMsg(null);
    try {
      await saveProviderKey(selectedProviderName, apiKeyInput.trim());
      setApiKeyInput("");
      setProviderMsg(`API key for '${selectedProviderName}' saved directly in NEURON local storage.`);
      await loadProviders();
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : "Failed to save API key");
    } finally {
      setBusyProvider(false);
    }
  };

  const handleRemoveKey = async () => {
    setBusyProvider(true);
    setProviderErr(null);
    setProviderMsg(null);
    setTestResult(null);
    try {
      await deleteProviderKey(selectedProviderName);
      setProviderMsg(`API key for '${selectedProviderName}' removed and provider disabled.`);
      await loadProviders();
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : "Failed to remove API key");
    } finally {
      setBusyProvider(false);
    }
  };

  const handleToggleProvider = async () => {
    if (!activeProvider) return;
    setBusyProvider(true);
    setProviderErr(null);
    try {
      await toggleOnlineProvider(selectedProviderName, !activeProvider.enabled);
      await loadProviders();
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : `Failed to toggle ${selectedProviderName}`);
    } finally {
      setBusyProvider(false);
    }
  };

  const handleToggleOffline = async () => {
    if (!modelSettings) return;
    setBusyProvider(true);
    setProviderErr(null);
    try {
      const updated = await updateModelSettings({ offline_mode: !modelSettings.offline_mode });
      setModelSettings(updated);
      setProviderMsg(
        updated.offline_mode
          ? "Offline Mode ON: all online cloud inference blocked."
          : "Online Opt-In Active: only verified ':free' models allowed."
      );
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : "Failed to update offline mode");
    } finally {
      setBusyProvider(false);
    }
  };

  const handleSelectModel = async (modelId: string) => {
    setBusyProvider(true);
    setProviderErr(null);
    try {
      const updated = await updateModelSettings({ selected_openrouter_model: modelId });
      setModelSettings(updated);
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : "Model selection rejected");
    } finally {
      setBusyProvider(false);
    }
  };

  const handleTestConnection = async () => {
    setBusyProvider(true);
    setProviderErr(null);
    setTestResult(null);
    try {
      const res = await testOnlineProvider(selectedProviderName);
      setTestResult(res);
      await loadProviders();
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : `${selectedProviderName} connection test failed`);
    } finally {
      setBusyProvider(false);
    }
  };

  const handleRunInference = async () => {
    setBusyProvider(true);
    setProviderErr(null);
    setInferResult(null);
    try {
      const res = await runFreeModelInference({
        prompt: promptInput,
        provider_name: selectedProviderName,
        model_id:
          selectedProviderName === "openrouter"
            ? modelSettings?.selected_openrouter_model
            : freeModels[0]?.model_id,
      });
      setInferResult(res);
    } catch (err) {
      setProviderErr(err instanceof Error ? err.message : "Free-model inference failed");
    } finally {
      setBusyProvider(false);
    }
  };

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = 16;
      canvas.height = 16;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      ctx.drawImage(img, 0, 0, 16, 16);
      const px = ctx.getImageData(0, 0, 16, 16).data;
      const matrix: number[][] = [];
      for (let r = 0; r < 16; r++) {
        const row: number[] = [];
        for (let c = 0; c < 16; c++) {
          const i = (r * 16 + c) * 4;
          const lum = (0.299 * px[i] + 0.587 * px[i + 1] + 0.114 * px[i + 2]) / 255;
          row.push(Number(lum.toFixed(3)));
        }
        matrix.push(row);
      }
      void inspectCnnPipeline(matrix, file.name).then(setData);
    };
    img.src = URL.createObjectURL(file);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-semibold tracking-tight text-zinc-100">
            <Layers className="h-5 w-5 text-cyan-400" />
            Neural Model Lab (2D CNN Pipeline)
          </h1>
          <p className="text-xs text-zinc-400">
            Inspect Input → Conv2D + ReLU → MaxPool2D → Flatten → Dense + Softmax
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-cyan-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-cyan-500">
          <Upload className="h-3.5 w-3.5" />
          Load Image (16×16)
          <input type="file" accept="image/*" onChange={handleImageUpload} className="hidden" />
        </label>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-200">
          {error}
        </div>
      )}

      {data && (
        <>
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-200">
            <strong>{data.mode === "demonstration" ? "Demonstration Mode" : `Image Input (${data.input_label})`}:</strong>{" "}
            {data.disclaimer}
          </div>

          {/* Layer Progression */}
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
            {data.layers.map((layer, idx) => (
              <button
                key={layer.name}
                type="button"
                onClick={() => setSelectedLayer(idx)}
                className={`rounded-xl border p-3 text-left transition-colors ${
                  selectedLayer === idx
                    ? "border-cyan-500/60 bg-obsidian-900"
                    : "border-zinc-800/80 bg-obsidian-900/50 hover:border-zinc-700"
                }`}
              >
                <div className="text-xs font-semibold text-zinc-100">{layer.name}</div>
                <div className="mt-1 font-mono text-[10px] text-cyan-300">
                  [{layer.shape.join(" × ")}]
                </div>
              </button>
            ))}
          </div>

          {/* Feature Maps */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MatrixHeatmap grid={data.input_grid} title="Input Grid" />
            {Object.entries(data.feature_maps).map(([name, fmap]) => (
              <MatrixHeatmap key={name} grid={fmap} title={`Conv2D+ReLU: ${name}`} />
            ))}
          </div>

          {/* Output Probabilities */}
          <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 space-y-2">
            <h2 className="text-xs font-semibold text-zinc-200">
              Output Probabilities (Softmax)
            </h2>
            <div className="space-y-2">
              {data.predictions.map((p) => (
                <div key={p.label} className="space-y-1">
                  <div className="flex justify-between font-mono text-[11px] text-zinc-300">
                    <span>{p.label}</span>
                    <span>{(p.probability * 100).toFixed(1)}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-800">
                    <div
                      className="h-full bg-cyan-500"
                      style={{ width: `${Math.round(p.probability * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}

      {/* Phase 12B: OpenRouter Free-Model Inference & Keychain Security */}
      <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/70 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-zinc-100">
              <KeyRound className="h-4 w-4 text-emerald-400" />
              Cloud AI Inference & Direct App API Keys (Free-Model-Only)
            </h2>
            <p className="text-[11px] text-zinc-400">
              Add API keys directly in NEURON (stored locally with owner-only permissions; no macOS Keychain prompts). Supports OpenRouter, NVIDIA NIM, Gemini, Groq, and Cloudflare.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={busyProvider || !modelSettings}
              onClick={() => void handleToggleOffline()}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium ${
                modelSettings?.offline_mode ?? true
                  ? "border border-amber-500/40 bg-amber-500/10 text-amber-200"
                  : "border border-emerald-500/40 bg-emerald-500/15 text-emerald-200"
              }`}
            >
              <Lock className="h-3.5 w-3.5" />
              {modelSettings?.offline_mode ?? true ? "Offline Mode: ON" : "Online Opt-In: ON"}
            </button>
            <button
              type="button"
              onClick={() => void loadProviders()}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-obsidian-950 px-2.5 py-1.5 text-xs text-zinc-300"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {providerErr && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
            {providerErr}
          </div>
        )}
        {providerMsg && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-200">
            {providerMsg}
          </div>
        )}

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {/* Credential & Connection */}
          <div className="space-y-3 rounded-lg border border-zinc-800 bg-obsidian-950 p-3.5">
            <div className="flex items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-zinc-200">Provider API Key</span>
                <select
                  value={selectedProviderName}
                  onChange={(e) => {
                    setSelectedProviderName(e.target.value);
                    setTestResult(null);
                    setProviderMsg(null);
                    setProviderErr(null);
                  }}
                  className="rounded border border-zinc-700 bg-obsidian-900 px-2 py-0.5 text-[11px] text-cyan-300"
                >
                  {(providers.length > 0
                    ? providers.map((p) => p.name)
                    : ["huggingface", "openrouter", "nvidia", "gemini", "groq", "cloudflare"]
                  ).map((name) => (
                    <option key={name} value={name}>
                      {name.toUpperCase()}
                    </option>
                  ))}
                </select>
              </div>
              <span
                className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                  activeProvider?.has_api_key
                    ? "bg-emerald-500/15 text-emerald-300"
                    : "bg-zinc-800 text-zinc-400"
                }`}
              >
                {activeProvider?.has_api_key ? "Configured" : "Not Configured"}
              </span>
            </div>

            <div className="flex gap-2">
              <input
                type="password"
                autoComplete="off"
                value={apiKeyInput}
                onChange={(e) => setApiKeyInput(e.target.value)}
                placeholder={`Paste ${selectedProviderName.toUpperCase()} API key directly`}
                className="flex-1 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-100 placeholder:text-zinc-500"
              />
              <button
                type="button"
                disabled={busyProvider || apiKeyInput.trim().length < 4}
                onClick={() => void handleSaveKey()}
                className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                Save Key
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={busyProvider || !activeProvider}
                onClick={() => void handleToggleProvider()}
                className="rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-200 hover:border-zinc-700"
              >
                {activeProvider?.enabled ? `Disable ${selectedProviderName}` : `Enable ${selectedProviderName}`}
              </button>
              <button
                type="button"
                disabled={busyProvider}
                onClick={() => void handleTestConnection()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                <Plug className="h-3.5 w-3.5" />
                Test Connection
              </button>
              {activeProvider?.has_api_key && (
                <button
                  type="button"
                  disabled={busyProvider}
                  onClick={() => void handleRemoveKey()}
                  className="inline-flex items-center gap-1 rounded-lg border border-rose-500/30 px-2.5 py-1.5 text-xs text-rose-300 hover:bg-rose-500/10"
                >
                  <Trash2 className="h-3 w-3" />
                  Remove Key
                </button>
              )}
            </div>

            {testResult && (
              <div className="flex items-start gap-2 rounded border border-zinc-800 bg-obsidian-900 p-2.5 text-[11px]">
                {testResult.healthy ? (
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 text-emerald-400" />
                ) : (
                  <ShieldAlert className="mt-0.5 h-3.5 w-3.5 text-rose-400" />
                )}
                <div className="text-zinc-300">
                  <div>
                    Status: <strong>{testResult.healthy ? "Connected" : "Failed"}</strong>
                    {testResult.latency_ms !== undefined ? ` (${testResult.latency_ms} ms)` : ""}
                  </div>
                  {testResult.discovered_models !== undefined && (
                    <div className="text-zinc-400">Free models discovered: {testResult.discovered_models}</div>
                  )}
                  {testResult.reason && <div className="text-rose-300">{testResult.reason}</div>}
                </div>
              </div>
            )}
          </div>

          {/* Free Model Selection & Prompt Test */}
          <div className="space-y-3 rounded-lg border border-zinc-800 bg-obsidian-950 p-3.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-zinc-200">
                Allowed Free Models ({freeModels.length})
              </span>
              <span className="font-mono text-[10px] text-emerald-300">allow_paid = false</span>
            </div>

            <select
              value={modelSettings?.selected_openrouter_model ?? "openrouter/free"}
              onChange={(e) => void handleSelectModel(e.target.value)}
              className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs text-zinc-100"
            >
              {freeModels.map((m) => (
                <option key={m.model_id} value={m.model_id}>
                  {m.display_name} ({m.model_id})
                </option>
              ))}
              {freeModels.length === 0 && <option value="openrouter/free">openrouter/free</option>}
            </select>

            <textarea
              rows={2}
              value={promptInput}
              onChange={(e) => setPromptInput(e.target.value)}
              className="w-full rounded-lg border border-zinc-800 bg-obsidian-900 p-2 text-xs text-zinc-100"
            />

            <button
              type="button"
              disabled={busyProvider || (modelSettings?.offline_mode ?? true)}
              onClick={() => void handleRunInference()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-cyan-500 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Run Free-Model Inference
            </button>

            {inferResult && (
              <div className="rounded border border-zinc-800 bg-obsidian-900 p-2.5 text-[11px] space-y-1">
                <div className="font-mono text-emerald-300">
                  {inferResult.model} • {inferResult.latency_ms} ms • ${inferResult.cost_usd.toFixed(2)}
                </div>
                <div className="text-zinc-200">{inferResult.text}</div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
