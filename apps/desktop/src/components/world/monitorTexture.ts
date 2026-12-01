import * as THREE from "three";
import type { WorkstationSession } from "../../lib/types";

const textureCache = new Map<string, { key: string; texture: THREE.CanvasTexture }>();

/**
 * Generates and caches a crisp 512x256 CanvasTexture for a 3D workstation monitor
 * from real backend WorkstationSession data. Regenerates only when underlying data changes.
 */
export function getWorkstationMonitorTexture(
  agentName: string,
  accentColor: string,
  ws?: WorkstationSession
): THREE.CanvasTexture {
  const state = ws?.state ?? "Idle";
  const task = ws?.current_task ?? "Standing by";
  const op = ws?.active_operation ?? "Awaiting objective";
  const tool = ws?.tool_invoked ?? "none";
  const taskStatus = ws?.task_status ?? "Idle";
  const findingsCount = ws?.findings.length ?? 0;
  const err = ws?.error_message ?? "";
  const rp = (ws as unknown as { role_panel?: Record<string, unknown> } | undefined)?.role_panel;
  const rpSig = rp ? JSON.stringify(rp).slice(0, 120) : "";

  const cacheKey = `${agentName}|${state}|${task}|${op}|${tool}|${taskStatus}|${findingsCount}|${err}|${rpSig}`;
  const cached = textureCache.get(agentName);
  if (cached && cached.key === cacheKey) {
    return cached.texture;
  }

  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 256;
  const ctx = canvas.getContext("2d");

  if (ctx) {
    // Dark terminal background
    ctx.fillStyle = "#070d1a";
    ctx.fillRect(0, 0, 512, 256);

    // Top header bar
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(0, 0, 512, 42);
    ctx.fillStyle = accentColor;
    ctx.fillRect(0, 0, 6, 256);

    // Agent & Role title
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 18px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText(`${agentName} WORKSTATION`, 18, 27);

    // Status badge
    const badgeColor = err
      ? "#f43f5e"
      : taskStatus === "Completed"
      ? "#10b981"
      : state === "Working" || state === "Researching" || state === "Reviewing"
      ? "#22d3ee"
      : "#64748b";
    ctx.fillStyle = badgeColor;
    ctx.fillRect(360, 10, 136, 22);
    ctx.fillStyle = "#020617";
    ctx.font = "bold 12px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText(taskStatus.toUpperCase().slice(0, 16), 370, 25);

    // Task & Operation lines
    ctx.fillStyle = "#38bdf8";
    ctx.font = "bold 13px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText("TASK:", 18, 72);
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "14px ui-sans-serif, system-ui, sans-serif";
    ctx.fillText(task.slice(0, 48), 72, 72);

    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px ui-sans-serif, system-ui, sans-serif";
    ctx.fillText(op.slice(0, 62), 18, 102);
    if (op.length > 62) {
      ctx.fillText(op.slice(62, 124), 18, 120);
    }

    // Divider
    ctx.strokeStyle = "#1e293b";
    ctx.beginPath();
    ctx.moveTo(18, 138);
    ctx.lineTo(494, 138);
    ctx.stroke();

    // Tool & Evidence footer
    ctx.fillStyle = "#34d399";
    ctx.font = "12px ui-monospace, SFMono-Regular, Menlo, monospace";
    ctx.fillText(`CAPABILITY: ${tool || "standby"}`, 18, 164);

    ctx.fillStyle = "#cbd5e1";
    ctx.fillText(`FINDINGS: ${findingsCount}   STATE: ${state}`, 18, 190);

    if (rp?.kind === "developer") {
      const files = (rp.recent_files as Array<{ relative_path: string }> | undefined) ?? [];
      ctx.fillStyle = "#34d399";
      ctx.fillText(`CODE: ${files[0]?.relative_path?.slice(0, 34) ?? "workspace"} (${String(rp.symbol_count ?? 0)} syms)`, 18, 220);
    } else if (rp?.kind === "analyst") {
      ctx.fillStyle = "#f43f5e";
      ctx.fillText(`ANALYTICS: ${String(rp.project_count ?? 0)} projects · ${((rp.recent_reports as unknown[]) ?? []).length} reports`, 18, 220);
    } else if (rp?.kind === "recruiter") {
      const cands = (rp.simulated_candidates as unknown[] | undefined) ?? [];
      ctx.fillStyle = "#38bdf8";
      ctx.fillText(`PIPELINE [TEST]: ${cands.length} staged candidates`, 18, 220);
    } else if (rp?.kind === "operations") {
      ctx.fillStyle = "#60a5fa";
      ctx.fillText(`OPS: ${String(rp.employee_count ?? 11)} members · ${String(rp.pending_approvals ?? 0)} approvals`, 18, 220);
    } else if (rp?.kind === "executive") {
      const reps = (rp.executive_reports as unknown[] | undefined) ?? [];
      ctx.fillStyle = "#f59e0b";
      ctx.fillText(`EXEC: ${String(rp.project_count ?? 0)} projects · ${reps.length} YASH reports`, 18, 220);
    } else if (ws?.findings[0]) {
      ctx.fillStyle = "#a78bfa";
      ctx.fillText(`LATEST: ${ws.findings[0].title.slice(0, 46)}`, 18, 220);
    } else if (err) {
      ctx.fillStyle = "#fb7185";
      ctx.fillText(`ERROR: ${err.slice(0, 46)}`, 18, 220);
    } else {
      ctx.fillStyle = "#64748b";
      ctx.fillText("Click monitor to inspect full workstation output", 18, 220);
    }
  }

  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;

  if (cached) {
    cached.texture.dispose();
  }
  textureCache.set(agentName, { key: cacheKey, texture });
  return texture;
}
