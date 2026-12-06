import { useEffect } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, X } from "lucide-react";
import type { CompanyDashboard } from "../../lib/api";

export interface TourStop {
  percent: number;
  title: string;
  subtitle: string;
  scene: "hq" | "command" | "office";
  floor?: number;
  cutaway?: boolean;
  cameraPos: [number, number, number];
  cameraTarget: [number, number, number];
}

export const CINEMATIC_TOUR_STOPS: TourStop[] = [
  {
    percent: 0,
    title: "NEURON TITAN X — THE LIVING AI COMPANY",
    subtitle: "Eleven-floor futuristic corporate headquarters housing 120 autonomous AI employees across 12 operational departments.",
    scene: "hq",
    floor: 10,
    cutaway: false,
    cameraPos: [48, 30, 56],
    cameraTarget: [0, 22, 0],
  },
  {
    percent: 20,
    title: "THE 120-EMPLOYEE WORKFORCE",
    subtitle: "Cutaway view exposing the sunlit central atrium, panoramic glass elevators, and all 120 registered AI employees on their assigned floors.",
    scene: "hq",
    floor: 5,
    cutaway: true,
    cameraPos: [30, 24, 42],
    cameraTarget: [0, 20, 0],
  },
  {
    percent: 40,
    title: "OPERATIONAL DEPARTMENTS (FLOORS 1–9)",
    subtitle: "Engineering, AI Research, Data, Product Design, Security, QA, Operations, Marketing, Sales, Finance, and HR/Support working in concert.",
    scene: "hq",
    floor: 9,
    cutaway: true,
    cameraPos: [26, 40, 32],
    cameraTarget: [0, 36, 0],
  },
  {
    percent: 60,
    title: "NEURAL COMMAND CENTER",
    subtitle: "Dark circular operations room with blue holographic displays, real-time 12-department neural topology, and orchestration telemetry.",
    scene: "command",
    cameraPos: [0, 8.5, 17.5],
    cameraTarget: [0, 3.6, 0],
  },
  {
    percent: 80,
    title: "EXECUTIVE HEADQUARTERS (FLOOR 10)",
    subtitle: "Inside Floor 10: CEO Private Office, Executive Boardroom, live 3D characters, and Super Admin governance controls.",
    scene: "office",
    floor: 10,
    cameraPos: [0, 14, 24],
    cameraTarget: [0, 2, 0],
  },
  {
    percent: 100,
    title: "COMPLETE CONNECTED INTELLIGENCE INFRASTRUCTURE",
    subtitle: "Real FastAPI backend, SQLite memory, Hugging Face & multi-provider inference, and continuous self-learning unified in one living world.",
    scene: "hq",
    floor: 10,
    cutaway: false,
    cameraPos: [-46, 34, 54],
    cameraTarget: [0, 22, 0],
  },
];

interface CinematicTourOverlayProps {
  active: boolean;
  stepIndex: number;
  playing: boolean;
  reducedMotion: boolean;
  dashboard: CompanyDashboard | null;
  onSelectStep: (idx: number) => void;
  onTogglePlay: () => void;
  onExit: () => void;
}

export function CinematicTourOverlay({
  active,
  stepIndex,
  playing,
  reducedMotion,
  dashboard,
  onSelectStep,
  onTogglePlay,
  onExit,
}: CinematicTourOverlayProps) {
  useEffect(() => {
    if (!active || !playing || reducedMotion) return;
    const timer = window.setInterval(() => {
      onSelectStep((stepIndex + 1) % CINEMATIC_TOUR_STOPS.length);
    }, 6500);
    return () => window.clearInterval(timer);
  }, [active, playing, reducedMotion, stepIndex, onSelectStep]);

  if (!active) return null;
  const stop = CINEMATIC_TOUR_STOPS[stepIndex] ?? CINEMATIC_TOUR_STOPS[0];

  return (
    <div className="pointer-events-auto absolute bottom-20 left-1/2 z-30 w-[min(92vw,680px)] -translate-x-1/2 rounded-xl border border-cyan-400/35 bg-[#080B12]/90 p-4 shadow-2xl backdrop-blur-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 font-mono text-[10px] uppercase tracking-widest text-cyan-300">
            <span>GUIDED TOUR · {stop.percent}%</span>
            <span className="text-slate-500">·</span>
            <span>
              {dashboard
                ? `${dashboard.employees.total} Staff · ${dashboard.employees.active} Active · ${dashboard.tasks.completed} Completed`
                : "Connecting to backend..."}
            </span>
          </div>
          <h3 className="mt-1 font-['Space_Grotesk',sans-serif] text-sm font-semibold tracking-tight text-[#F4F7FB]">
            {stop.title}
          </h3>
          <p className="mt-1 text-xs text-[#8A97A8]">{stop.subtitle}</p>
        </div>
        <button
          type="button"
          onClick={onExit}
          className="rounded-lg border border-white/10 bg-[#101722] p-1.5 text-slate-300 hover:border-cyan-400/50 hover:text-white"
          title="Exit Guided Tour"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Progress Scrubber */}
      <div className="mt-3 flex items-center gap-2">
        <button
          type="button"
          onClick={() => onSelectStep((stepIndex - 1 + CINEMATIC_TOUR_STOPS.length) % CINEMATIC_TOUR_STOPS.length)}
          className="rounded border border-white/10 bg-[#101722] p-1 text-slate-300 hover:text-white"
          title="Previous Stop"
        >
          <ChevronLeft className="h-3.5 w-3.5" />
        </button>
        {!reducedMotion && (
          <button
            type="button"
            onClick={onTogglePlay}
            className="rounded border border-cyan-400/40 bg-cyan-500/15 p-1 text-cyan-200 hover:bg-cyan-500/25"
            title={playing ? "Pause Auto-Advance" : "Auto-Advance Tour"}
          >
            {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
          </button>
        )}
        <div className="flex flex-1 items-center gap-1.5">
          {CINEMATIC_TOUR_STOPS.map((s, idx) => (
            <button
              key={s.percent}
              type="button"
              onClick={() => onSelectStep(idx)}
              className={`h-1.5 flex-1 rounded-full transition ${
                idx === stepIndex
                  ? "bg-[#48DDF5]"
                  : idx < stepIndex
                  ? "bg-[#3987FF]/70"
                  : "bg-slate-700 hover:bg-slate-600"
              }`}
              title={`${s.percent}% — ${s.title}`}
            />
          ))}
        </div>
        <button
          type="button"
          onClick={() => onSelectStep((stepIndex + 1) % CINEMATIC_TOUR_STOPS.length)}
          className="rounded border border-white/10 bg-[#101722] p-1 text-slate-300 hover:text-white"
          title="Next Stop"
        >
          <ChevronRight className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}

export function WebGLFallbackView({ dashboard }: { dashboard: CompanyDashboard | null }) {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center bg-[#080B12] p-6 text-center text-[#F4F7FB]">
      <svg viewBox="0 0 360 220" className="h-48 w-80" aria-label="NEURON TITAN X 11-Floor Headquarters Schematic">
        <defs>
          <linearGradient id="hqGlass" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#48DDF5" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#3987FF" stopOpacity="0.12" />
          </linearGradient>
        </defs>
        <ellipse cx="180" cy="196" rx="140" ry="16" fill="#101722" stroke="#3987FF" strokeOpacity="0.4" />
        <rect x="92" y="34" width="176" height="162" rx="28" fill="url(#hqGlass)" stroke="#48DDF5" strokeWidth="1.5" />
        {Array.from({ length: 11 }).map((_, idx) => (
          <line
            key={idx}
            x1="98"
            x2="262"
            y1={184 - idx * 14}
            y2={184 - idx * 14}
            stroke="#F4F7FB"
            strokeOpacity={idx === 0 || idx === 10 ? 0.7 : 0.3}
            strokeWidth={idx === 10 ? 1.8 : 1}
          />
        ))}
        <circle cx="180" cy="24" r="8" fill="#48DDF5" fillOpacity="0.85" />
      </svg>
      <h2 className="mt-4 font-['Space_Grotesk',sans-serif] text-base font-semibold">
        NEURON TITAN X — 2D Fallback Mode (WebGL Unavailable)
      </h2>
      <p className="mt-1 max-w-md text-xs text-[#8A97A8]">
        Hardware WebGL acceleration is not available in this browser context. Backend company telemetry remains active:{" "}
        {dashboard
          ? `${dashboard.employees.total} employees · ${dashboard.departments.length} departments · ${dashboard.floors.length} floors.`
          : "connecting to backend..."}
      </p>
    </div>
  );
}
