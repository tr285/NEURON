import { useEffect, useState } from "react";
import { Save, CheckCircle2 } from "lucide-react";
import { neuronApi, type SettingItem } from "../api/client";

export function SettingsView() {
  const [settings, setSettings] = useState<SettingItem[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [savingKey, setSavingKey] = useState<string | null>(null);
  const [savedKey, setSavedKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const items = await neuronApi.listSettings();
        if (!active) return;
        setSettings(items);
        const initialDrafts: Record<string, string> = {};
        for (const item of items) {
          initialDrafts[item.key] = item.value;
        }
        setDrafts(initialDrafts);
        setError(null);
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load settings");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  async function handleSave(key: string) {
    const value = drafts[key];
    if (value === undefined || value.trim() === "") return;
    setSavingKey(key);
    setError(null);
    try {
      const updated = await neuronApi.updateSetting(key, value);
      setSettings((prev) => prev.map((s) => (s.key === key ? updated : s)));
      setSavedKey(key);
      setTimeout(() => setSavedKey((curr) => (curr === key ? null : curr)), 2000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update setting");
    } finally {
      setSavingKey(null);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Settings</h1>
        <p className="mt-0.5 text-xs text-zinc-400">
          Persisted in local SQLite <span className="font-mono-code">application_settings</span>
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-lg border border-rose-500/30 bg-rose-950/20 px-4 py-3 text-xs text-rose-200"
        >
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-zinc-800/80 bg-zinc-900/50 p-6">
          <p className="text-xs text-zinc-400">Loading settings from SQLite...</p>
        </div>
      ) : (
        <div className="divide-y divide-zinc-800/70 rounded-xl border border-zinc-800/80 bg-zinc-900/40">
          {settings.map((item) => {
            const isDirty = drafts[item.key] !== item.value;
            const inputId = `setting-${item.key}`;
            return (
              <div
                key={item.key}
                className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0 flex-1">
                  <label
                    htmlFor={inputId}
                    className="block font-mono-code text-xs font-medium text-zinc-200"
                  >
                    {item.key}
                  </label>
                  <p className="mt-0.5 text-xs text-zinc-400">{item.description}</p>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    id={inputId}
                    type="text"
                    value={drafts[item.key] ?? ""}
                    onChange={(e) =>
                      setDrafts((prev) => ({ ...prev, [item.key]: e.target.value }))
                    }
                    className="w-40 rounded-lg border border-zinc-800 bg-zinc-950 px-2.5 py-1.5 font-mono-code text-xs text-zinc-100 focus:border-indigo-500 focus:outline-none"
                  />
                  <button
                    type="button"
                    disabled={!isDirty || savingKey === item.key}
                    onClick={() => handleSave(item.key)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-800 px-2.5 py-1.5 text-xs font-medium text-zinc-200 transition hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    {savedKey === item.key ? (
                      <>
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
                        Saved
                      </>
                    ) : (
                      <>
                        <Save className="h-3.5 w-3.5" aria-hidden="true" />
                        Save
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
