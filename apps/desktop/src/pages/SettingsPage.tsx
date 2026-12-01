import { useEffect, useState } from "react";
import { AlertCircle, Check, RefreshCw, Save } from "lucide-react";
import { fetchSettings, updateSetting } from "../lib/api";
import { setFloatingAlwaysOnTop, updateGlobalShortcut } from "../lib/tauri";
import type { SettingItem } from "../lib/types";

export function SettingsPage() {
  const [settings, setSettings] = useState<SettingItem[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [savingKey, setSavingKey] = useState<string | null>(null);
  const [savedKey, setSavedKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const items = await fetchSettings();
      setSettings(items);
      const nextDrafts: Record<string, string> = {};
      for (const item of items) {
        nextDrafts[item.key] = item.value;
      }
      setDrafts(nextDrafts);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleSave = async (key: string) => {
    const value = drafts[key];
    if (value === undefined) return;
    setSavingKey(key);
    setError(null);
    try {
      if (key === "global_shortcut") {
        await updateGlobalShortcut(value);
      } else if (key === "floating_always_on_top") {
        await setFloatingAlwaysOnTop(value.toLowerCase() === "true");
      }
      const updated = await updateSetting(key, value);
      setSettings((prev) => prev.map((s) => (s.key === key ? updated : s)));
      setSavedKey(key);
      window.setTimeout(() => setSavedKey((curr) => (curr === key ? null : curr)), 1800);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update setting");
    } finally {
      setSavingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-100">
            Settings
          </h1>
          <p className="text-xs text-zinc-400">
            Persisted SQLite application settings (<code className="font-mono text-zinc-300">application_settings</code>)
          </p>
        </div>
        <button
          type="button"
          onClick={() => void load()}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-700 hover:bg-obsidian-800 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Reload
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {loading && settings.length === 0 ? (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-16 animate-pulse rounded-xl border border-zinc-800/80 bg-obsidian-900/60"
            />
          ))}
        </div>
      ) : settings.length === 0 ? (
        <div className="rounded-xl border border-zinc-800/80 bg-obsidian-900/60 p-6 text-xs text-zinc-400">
          No persisted settings found in SQLite.
        </div>
      ) : (
        <div className="divide-y divide-zinc-800/70 rounded-xl border border-zinc-800/80 bg-obsidian-900/70">
          {settings.map((item) => {
            const dirty = drafts[item.key] !== item.value;
            const isSaving = savingKey === item.key;
            const isSaved = savedKey === item.key;

            return (
              <div
                key={item.key}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-zinc-200">
                      {item.key}
                    </span>
                    <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
                      {item.value_type}
                    </span>
                  </div>
                  <p className="text-xs text-zinc-400">{item.description}</p>
                </div>

                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={drafts[item.key] ?? ""}
                    onChange={(e) =>
                      setDrafts((prev) => ({ ...prev, [item.key]: e.target.value }))
                    }
                    className="w-44 rounded-lg border border-zinc-800 bg-obsidian-950 px-3 py-1.5 font-mono text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    disabled={!dirty || isSaving}
                    onClick={() => void handleSave(item.key)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600/90 px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-zinc-800 disabled:text-zinc-500"
                  >
                    {isSaved ? (
                      <>
                        <Check className="h-3.5 w-3.5" />
                        Saved
                      </>
                    ) : (
                      <>
                        <Save className="h-3.5 w-3.5" />
                        {isSaving ? "Saving..." : "Save"}
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
