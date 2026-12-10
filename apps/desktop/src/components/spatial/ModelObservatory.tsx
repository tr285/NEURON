import { useEffect, useState } from "react";
import { RefreshCw, AlertCircle, CheckCircle, Cpu, Zap, Download } from "lucide-react";
import {
  neuronGlassStyle,
  NEURON_COLORS,
  neuronCardStyle,
} from "../../lib/neuronTheme";
import { fetchOnlineProviders, fetchAvailableModels } from "../../lib/api";
import type { OnlineProviderInfo, OnlineModelCapability } from "../../lib/types";

interface ModelObservatoryProps {
  onRunInference?: (provider: string, model: string) => void;
}

export function ModelObservatory({ onRunInference }: ModelObservatoryProps) {
  const [providers, setProviders] = useState<OnlineProviderInfo[]>([]);
  const [models, setModels] = useState<OnlineModelCapability[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      fetchOnlineProviders().catch(() => [] as OnlineProviderInfo[]),
      fetchAvailableModels().catch(() => [] as OnlineModelCapability[]),
    ])
      .then(([ps, ms]) => {
        if (!cancelled) {
          setProviders(ps);
          setModels(ms);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load model data");
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const freeModels = models.filter((m) => m.is_free_tier);
  const paidModels = models.filter((m) => !m.is_free_tier);
  const healthyProviders = providers.filter((p) => p.health_status === "healthy");
  const totalRequests = providers.reduce((sum, p) => sum + p.requests_count, 0);
  const totalErrors = providers.reduce((sum, p) => sum + p.error_count, 0);
  const quotaExhausted = providers.filter((p) => p.quota_exhausted);

  return (
    <section
      style={{
        ...neuronGlassStyle(),
        padding: 20,
        zIndex: 45,
        pointerEvents: "auto",
        fontFamily:
          "-apple-system, BlinkMacSystemFont, SF Pro Text, Inter, Segoe UI, sans-serif",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 16 }}>
        <div>
          <div style={{ fontSize: 13, fontWeight: 700, color: NEURON_COLORS.textPrimary, letterSpacing: -0.5 }}>
            Model Intelligence Observatory
          </div>
          <div style={{ fontSize: 10, color: NEURON_COLORS.textSecondary }}>
            Free-only policy enforced • Real provider data
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button
            type="button"
            onClick={() => {}}
            disabled={loading}
            style={{
              ...neuronCardStyle(),
              padding: "6px 10px",
              display: "flex",
              alignItems: "center",
              gap: 6,
              cursor: loading ? "not-allowed" : "pointer",
              fontSize: 11,
              fontWeight: 600,
              color: NEURON_COLORS.cyan,
              border: `1px solid ${NEURON_COLORS.borderGlass}`,
            }}
          >
            <RefreshCw size={12} strokeWidth={2} />
            Refresh
          </button>
        </div>
      </div>

      {/* Status banner */}
      <div
        style={{
          ...neuronCardStyle(),
          padding: 10,
          borderRadius: 8,
          marginBottom: 14,
          display: "flex",
          alignItems: "center",
          gap: 10,
        }}
      >
        {loading ? (
          <>
            <Cpu size={14} strokeWidth={2} style={{ animation: "spin 2s linear infinite" }} />
            <span style={{ fontSize: 11, color: NEURON_COLORS.textSecondary }}>Syncing provider catalog…</span>
          </>
        ) : error ? (
          <>
            <AlertCircle size={14} strokeWidth={2} color={NEURON_COLORS.rose} />
            <span style={{ fontSize: 11, color: NEURON_COLORS.rose }}>{error}</span>
          </>
        ) : (
          <>
            <CheckCircle size={14} strokeWidth={2} color={NEURON_COLORS.emerald} />
            <span style={{ fontSize: 11, color: NEURON_COLORS.textSecondary }}>
              {providers.length} provider(s) • {models.length} model(s) • {freeModels.length} free
            </span>
          </>
        )}
      </div>

      {/* Metrics row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 10, marginBottom: 18 }}>
        <MetricCard
          label="Providers"
          value={providers.length}
          accent={NEURON_COLORS.cyan}
          sub={healthyProviders.length + " healthy"}
        />
        <MetricCard
          label="Free Models"
          value={freeModels.length}
          accent={NEURON_COLORS.emerald}
          sub={paidModels.length + " paid (blocked)"}
        />
        <MetricCard
          label="Requests"
          value={totalRequests}
          accent={NEURON_COLORS.violet}
          sub={totalErrors + " errors"}
        />
        <MetricCard
          label="Quota Exhausted"
          value={quotaExhausted.length}
          accent={quotaExhausted.length ? NEURON_COLORS.rose : NEURON_COLORS.emerald}
          sub={quotaExhausted.length > 0 ? "provider(s) paused" : "none"}
        />
      </div>

      {/* Providers list */}
      <div style={{ marginBottom: 18 }}>
        <div style={{ fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 8 }}>
          Providers
        </div>
        {providers.length === 0 ? (
          <div style={{ fontSize: 11, color: NEURON_COLORS.textMuted, padding: "12px 0", textAlign: "center" }}>
            No providers configured. Add OpenRouter key in Neural Model Lab.
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {providers.map((p) => (
              <div
                key={p.name}
                style={{
                  ...neuronCardStyle(),
                  padding: 10,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 10,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 10, flex: 1, minWidth: 0 }}>
                  <div
                    style={{
                      width: 8,
                      height: 8,
                      borderRadius: "50%",
                      background: p.health_status === "healthy" ? NEURON_COLORS.emerald : NEURON_COLORS.rose,
                      boxShadow:
                        p.health_status === "healthy" ? `0 0 10px ${NEURON_COLORS.emerald}` : `0 0 10px ${NEURON_COLORS.rose}`,
                    }}
                  />
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 11.5, fontWeight: 600, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                      {p.name}
                    </div>
                    <div style={{ fontSize: 9.5, color: NEURON_COLORS.textMuted }}>
                      {p.provider_type} • {p.base_url}
                    </div>
                  </div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 10 }}>
                  <span
                    style={{
                      padding: "2px 6px",
                      borderRadius: 4,
                      background: p.enabled ? "rgba(52,217,153,0.12)" : "rgba(100,116,139,0.12)",
                      color: p.enabled ? NEURON_COLORS.emerald : NEURON_COLORS.textMuted,
                      fontWeight: 600,
                    }}
                  >
                    {p.enabled ? "Enabled" : "Disabled"}
                  </span>
                  <span style={{ color: NEURON_COLORS.textSecondary }}>{p.requests_count} req</span>
                  <span style={{ color: NEURON_COLORS.textSecondary }}>{p.error_count} err</span>
                  {p.allow_paid && (
                    <span style={{ color: NEURON_COLORS.rose }}>PAID MODES BLOCKED</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Free models list */}
      <div>
        <div style={{ fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 8 }}>
          Free Models ({freeModels.length})
        </div>
        {freeModels.length === 0 ? (
          <div style={{ fontSize: 11, color: NEURON_COLORS.textMuted, padding: "12px 0", textAlign: "center" }}>
            No free models discovered yet.
          </div>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(140px, 1fr))", gap: 8 }}>
            {freeModels.slice(0, 12).map((m) => (
              <div
                key={m.model_id}
                style={{
                  ...neuronCardStyle(),
                  padding: 10,
                  border: `1px solid ${NEURON_COLORS.borderGlass}`,
                  display: "flex",
                  flexDirection: "column",
                  gap: 6,
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <Download size={12} strokeWidth={2} color={NEURON_COLORS.cyan} />
                  <span style={{ fontSize: 10, fontWeight: 600, color: NEURON_COLORS.textPrimary, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {m.display_name || m.model_id}
                  </span>
                </div>
                <div style={{ fontSize: 9, color: NEURON_COLORS.textSecondary, marginBottom: 4 }}>
                  {m.context_window?.toLocaleString() ?? "?"} ctx
                </div>
                <div style={{ fontSize: 9.5, color: NEURON_COLORS.cyan, fontWeight: 600 }}>
                  $0.00 / 1K tokens
                </div>
                {onRunInference && (
                  <button
                    type="button"
                    onClick={() => onRunInference(m.provider_name, m.model_id)}
                    style={{
                      ...neuronCardStyle(),
                      padding: "6px 8px",
                      fontSize: 10,
                      fontWeight: 600,
                      color: NEURON_COLORS.cyan,
                      cursor: "pointer",
                      border: `1px solid ${NEURON_COLORS.borderGlass}`,
                    }}
                  >
                    <Zap size={10} strokeWidth={2} />
                    Test
                  </button>
                )}
              </div>
            ))}
            {freeModels.length > 12 && (
              <div style={{ fontSize: 10, color: NEURON_COLORS.textMuted, textAlign: "center", padding: 8 }}>
                +{freeModels.length - 12} more free models
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}

interface MetricCardProps {
  label: string;
  value: number | string;
  accent: string;
  sub: string;
}

function MetricCard({ label, value, accent, sub }: MetricCardProps) {
  return (
    <div style={{ ...neuronCardStyle(), padding: 12, borderRadius: 8 }}>
      <div style={{ fontSize: 10, fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.08, color: NEURON_COLORS.textMuted, marginBottom: 4 }}>
        {label}
      </div>
      <div style={{ fontSize: 20, fontWeight: 700, color: NEURON_COLORS.textPrimary }}>{value}</div>
      <div style={{ fontSize: 9, color: accent, fontWeight: 600, marginTop: 2 }}>{sub}</div>
    </div>
  );
}

