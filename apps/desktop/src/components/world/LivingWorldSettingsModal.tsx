import { useState } from "react";
import { RotateCcw, Sliders, X } from "lucide-react";
import {
  DEFAULT_LIVING_WORLD_SETTINGS,
  type GraphicsQualityTier,
  type LightingPreset,
  type LivingWorldSettings,
} from "./worldSettings";

interface LivingWorldSettingsModalProps {
  open: boolean;
  current: LivingWorldSettings;
  previous: LivingWorldSettings;
  liveFps?: number;
  onApply: (next: LivingWorldSettings) => void;
  onClose: () => void;
}

export function LivingWorldSettingsModal({
  open,
  current,
  previous,
  liveFps,
  onApply,
  onClose,
}: LivingWorldSettingsModalProps) {
  const [draft, setDraft] = useState<LivingWorldSettings>(current);

  if (!open) return null;

  const setField = <K extends keyof LivingWorldSettings>(key: K, val: LivingWorldSettings[K]) => {
    setDraft((d) => ({ ...d, [key]: val }));
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-zinc-700 bg-obsidian-900 text-zinc-100 shadow-2xl">
        <div className="flex items-center justify-between border-b border-zinc-800 px-5 py-3.5">
          <div className="flex items-center gap-2.5">
            <Sliders className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-bold tracking-wide uppercase">
              Living World View Settings
            </h2>
            {typeof liveFps === "number" && (
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
                {liveFps.toFixed(0)} FPS
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-5 overflow-y-auto p-5 sm:grid-cols-2 text-xs">
          {/* Graphics & Rendering */}
          <div className="space-y-3 rounded-xl border border-zinc-800 bg-obsidian-950/70 p-3.5">
            <div className="font-semibold text-cyan-300 uppercase text-[11px]">Graphics & Rendering</div>
            <div>
              <label className="text-[11px] text-zinc-400">Graphics Quality</label>
              <div className="mt-1 grid grid-cols-5 gap-1">
                {(["low", "medium", "high", "ultra", "cinematic"] as GraphicsQualityTier[]).map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => setField("quality", q)}
                    className={`rounded py-1 text-[10px] uppercase font-semibold ${
                      draft.quality === q ? "bg-cyan-500 text-zinc-950" : "bg-zinc-900 text-zinc-400"
                    }`}
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <label className="flex items-center justify-between rounded bg-zinc-900/80 px-2.5 py-1.5">
                <span>Anti-Aliasing</span>
                <input
                  type="checkbox"
                  checked={draft.antiAliasing}
                  onChange={(e) => setField("antiAliasing", e.target.checked)}
                />
              </label>
              <label className="flex items-center justify-between rounded bg-zinc-900/80 px-2.5 py-1.5">
                <span>Ambient Occlusion</span>
                <input
                  type="checkbox"
                  checked={draft.ambientOcclusion}
                  onChange={(e) => setField("ambientOcclusion", e.target.checked)}
                />
              </label>
              <label className="flex items-center justify-between rounded bg-zinc-900/80 px-2.5 py-1.5">
                <span>Character LOD</span>
                <input
                  type="checkbox"
                  checked={draft.lodEnabled}
                  onChange={(e) => setField("lodEnabled", e.target.checked)}
                />
              </label>
              <label className="flex items-center justify-between rounded bg-zinc-900/80 px-2.5 py-1.5">
                <span>Adaptive Quality</span>
                <input
                  type="checkbox"
                  checked={draft.adaptiveQuality}
                  onChange={(e) => setField("adaptiveQuality", e.target.checked)}
                />
              </label>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="text-[10px] text-zinc-400">Shadow Quality</label>
                <select
                  value={draft.shadowQuality}
                  onChange={(e) => setField("shadowQuality", e.target.value as LivingWorldSettings["shadowQuality"])}
                  className="mt-1 w-full rounded bg-zinc-900 px-2 py-1 text-[11px]"
                >
                  <option value="off">Off</option>
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </div>
              <div>
                <label className="text-[10px] text-zinc-400">Reflection Quality</label>
                <select
                  value={draft.reflectionQuality}
                  onChange={(e) =>
                    setField("reflectionQuality", e.target.value as LivingWorldSettings["reflectionQuality"])
                  }
                  className="mt-1 w-full rounded bg-zinc-900 px-2 py-1 text-[11px]"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </div>
            </div>
            <div>
              <label className="flex justify-between text-[10px] text-zinc-400">
                <span>Draw Distance</span>
                <span className="font-mono">{draft.drawDistance}m</span>
              </label>
              <input
                type="range"
                min={50}
                max={220}
                step={10}
                value={draft.drawDistance}
                onChange={(e) => setField("drawDistance", Number(e.target.value))}
                className="w-full accent-cyan-400"
              />
            </div>
          </div>

          {/* Lighting & Environment */}
          <div className="space-y-3 rounded-xl border border-zinc-800 bg-obsidian-950/70 p-3.5">
            <div className="font-semibold text-amber-300 uppercase text-[11px]">Lighting & Environment</div>
            <div>
              <label className="text-[11px] text-zinc-400">Time of Day</label>
              <div className="mt-1 grid grid-cols-5 gap-1">
                {(["morning", "day", "evening", "night", "auto_cycle"] as LightingPreset[]).map((lp) => (
                  <button
                    key={lp}
                    type="button"
                    onClick={() => setField("lightingPreset", lp)}
                    className={`rounded py-1 text-[10px] capitalize font-semibold ${
                      draft.lightingPreset === lp ? "bg-amber-500 text-zinc-950" : "bg-zinc-900 text-zinc-400"
                    }`}
                  >
                    {lp === "auto_cycle" ? "Auto" : lp}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="flex justify-between text-[10px] text-zinc-400">
                <span>Indoor Brightness</span>
                <span className="font-mono">{draft.indoorBrightness.toFixed(2)}x</span>
              </label>
              <input
                type="range"
                min={0.5}
                max={1.6}
                step={0.05}
                value={draft.indoorBrightness}
                onChange={(e) => setField("indoorBrightness", Number(e.target.value))}
                className="w-full accent-amber-400"
              />
            </div>
            <div>
              <label className="flex justify-between text-[10px] text-zinc-400">
                <span>Crowd Density</span>
                <span className="font-mono">{Math.round(draft.crowdDensity * 100)}%</span>
              </label>
              <input
                type="range"
                min={0.3}
                max={1.0}
                step={0.1}
                value={draft.crowdDensity}
                onChange={(e) => setField("crowdDensity", Number(e.target.value))}
                className="w-full accent-cyan-400"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <label className="flex items-center justify-between rounded bg-zinc-900/80 px-2.5 py-1.5">
                <span>Env Animations</span>
                <input
                  type="checkbox"
                  checked={draft.environmentAnimations}
                  onChange={(e) => setField("environmentAnimations", e.target.checked)}
                />
              </label>
              <label className="flex items-center justify-between rounded bg-zinc-900/80 px-2.5 py-1.5">
                <span>Show Characters</span>
                <input
                  type="checkbox"
                  checked={draft.characterVisibility}
                  onChange={(e) => setField("characterVisibility", e.target.checked)}
                />
              </label>
            </div>
          </div>

          {/* Camera & Visitor */}
          <div className="space-y-3 rounded-xl border border-zinc-800 bg-obsidian-950/70 p-3.5 sm:col-span-2">
            <div className="font-semibold text-emerald-300 uppercase text-[11px]">
              Camera, Performance & Visitor Access
            </div>
            <div className="grid gap-4 sm:grid-cols-4">
              <div>
                <label className="flex justify-between text-[10px] text-zinc-400">
                  <span>Field of View</span>
                  <span className="font-mono">{draft.fov}°</span>
                </label>
                <input
                  type="range"
                  min={35}
                  max={75}
                  step={1}
                  value={draft.fov}
                  onChange={(e) => setField("fov", Number(e.target.value))}
                  className="w-full accent-emerald-400"
                />
              </div>
              <div>
                <label className="flex justify-between text-[10px] text-zinc-400">
                  <span>Camera Distance</span>
                  <span className="font-mono">{draft.cameraDistance.toFixed(2)}x</span>
                </label>
                <input
                  type="range"
                  min={0.6}
                  max={2.0}
                  step={0.05}
                  value={draft.cameraDistance}
                  onChange={(e) => setField("cameraDistance", Number(e.target.value))}
                  className="w-full accent-emerald-400"
                />
              </div>
              <div>
                <label className="flex justify-between text-[10px] text-zinc-400">
                  <span>Sensitivity</span>
                  <span className="font-mono">{draft.cameraSensitivity.toFixed(1)}x</span>
                </label>
                <input
                  type="range"
                  min={0.4}
                  max={2.4}
                  step={0.1}
                  value={draft.cameraSensitivity}
                  onChange={(e) => setField("cameraSensitivity", Number(e.target.value))}
                  className="w-full accent-emerald-400"
                />
              </div>
              <div>
                <label className="text-[10px] text-zinc-400">Visitor Max Floor</label>
                <select
                  value={draft.visitorAllowedMaxFloor}
                  onChange={(e) => setField("visitorAllowedMaxFloor", Number(e.target.value))}
                  className="mt-1 w-full rounded bg-zinc-900 px-2 py-1 text-[11px]"
                >
                  <option value={0}>Ground Lobby Only</option>
                  <option value={5}>Floors 0–5</option>
                  <option value={9}>Floors 0–9 (No Exec)</option>
                  <option value={10}>All 11 Floors (0–10)</option>
                </select>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-4 pt-1">
              <label className="flex items-center gap-2 text-[11px]">
                <input
                  type="checkbox"
                  checked={draft.showFps}
                  onChange={(e) => setField("showFps", e.target.checked)}
                />
                Show FPS & Memory HUD
              </label>
              <div className="flex items-center gap-2 text-[11px]">
                <span className="text-zinc-400">FPS Limit:</span>
                {([0, 30, 60] as const).map((lim) => (
                  <button
                    key={lim}
                    type="button"
                    onClick={() => setField("fpsLimit", lim)}
                    className={`rounded px-2 py-0.5 font-mono text-[10px] ${
                      draft.fpsLimit === lim ? "bg-emerald-500 text-zinc-950" : "bg-zinc-900 text-zinc-400"
                    }`}
                  >
                    {lim === 0 ? "Uncapped" : lim}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-zinc-800 px-5 py-3">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setDraft(DEFAULT_LIVING_WORLD_SETTINGS)}
              className="inline-flex items-center gap-1 rounded-lg border border-zinc-700 px-3 py-1.5 text-xs text-zinc-300 hover:bg-zinc-800"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset to Defaults
            </button>
            <button
              type="button"
              onClick={() => setDraft(previous)}
              className="rounded-lg border border-zinc-700 px-3 py-1.5 text-xs text-zinc-300 hover:bg-zinc-800"
            >
              Restore Previous
            </button>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-zinc-700 px-4 py-1.5 text-xs text-zinc-300 hover:bg-zinc-800"
            >
              Cancel
            </button>
            <button
              type="button"
              onClick={() => {
                onApply(draft);
                onClose();
              }}
              className="rounded-lg bg-cyan-500 px-4 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-cyan-400"
            >
              Apply & Save
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
