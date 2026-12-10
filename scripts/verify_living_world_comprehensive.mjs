#!/usr/bin/env node
/**
 * NEURON Living World Comprehensive Verification Driver.
 */
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, rmSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, cur, i, arr) => {
    if (cur.startsWith("--")) acc.push([cur.slice(2), arr[i + 1] && !arr[i + 1].startsWith("--") ? arr[i + 1] : "true"]);
    return acc;
  }, [])
);
const TAG = args.tag ?? "run";
const URL_ = args.url ?? "http://127.0.0.1:1420/";
const SOAK_SECONDS = Number(args.soak ?? 0);
const PORT = Number(args.port ?? 9333);
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const OUT = join(ROOT, "docs", "living_world", TAG);
const PROFILE = `/tmp/neuron-cdp-profile-${TAG}`;
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
mkdirSync(OUT, { recursive: true });
rmSync(PROFILE, { recursive: true, force: true });

const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${PROFILE}`,
    "--window-size=1600,1000",
    "--enable-gpu",
    "--ignore-gpu-blocklist",
    "--use-angle=metal",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-timer-throttling",
    "--disable-renderer-backgrounding",
    "--enable-precise-memory-info",
    "about:blank",
  ],
  { stdio: "ignore" }
);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const report = {
  tag: TAG,
  url: URL_,
  startedAt: new Date().toISOString(),
  gl: null,
  consoleErrors: [],
  consoleWarnings: [],
  exceptions: [],
  failedRequests: [],
  steps: [],
  stats: {},
  screenshots: [],
  backendVerification: {},
  floorNavigation: {},
  employeePersistence: {},
};

async function waitForDevtools() {
  for (let i = 0; i < 80; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      if (r.ok) return;
    } catch {}
    await sleep(250);
  }
  throw new Error("Chrome DevTools endpoint did not come up");
}

let ws;
let msgId = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((resolveP, rejectP) => {
    const id = ++msgId;
    pending.set(id, { resolveP, rejectP, method });
    ws.send(JSON.stringify({ id, method, params }));
  });
}

function onMessage(ev) {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    const p = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) p.rejectP(new Error(`${p.method}: ${msg.error.message}`));
    else p.resolveP(msg.result);
    return;
  }
  if (msg.method === "Runtime.consoleAPICalled") {
    const text = msg.params.args.map((a) => a.value ?? a.description ?? "").join(" ");
    if (msg.params.type === "error") report.consoleErrors.push(text.slice(0, 600));
    if (msg.params.type === "warning") report.consoleWarnings.push(text.slice(0, 300));
  } else if (msg.method === "Runtime.exceptionThrown") {
    const d = msg.params.exceptionDetails;
    report.exceptions.push(`${d.text} ${d.exception?.description ?? ""}`.slice(0, 800));
  } else if (msg.method === "Network.loadingFailed") {
    report.failedRequests.push({ id: msg.params.requestId, error: msg.params.errorText, canceled: msg.params.canceled });
  } else if (msg.method === "Network.responseReceived") {
    const s = msg.params.response.status;
    if (s >= 400) report.failedRequests.push({ url: msg.params.response.url, status: s });
  }
}

async function evalJs(expression) {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(`eval failed: ${r.exceptionDetails.text} ${r.exceptionDetails.exception?.description ?? ""}`);
  return r.result.value;
}

async function shot(name) {
  const r = await send("Page.captureScreenshot", { format: "png" });
  const file = join(OUT, `${name}.png`);
  writeFileSync(file, Buffer.from(r.data, "base64"));
  report.screenshots.push(file);
  return file;
}

const clickByText = (text, selector = "button") =>
  evalJs(`(() => {
    const els = [...document.querySelectorAll(${JSON.stringify(selector)})];
    const el = els.find(e => (e.textContent || '').trim().toLowerCase().startsWith(${JSON.stringify(text.toLowerCase())}));
    if (!el) return false; el.click(); return true; })()`);

const clickByExactText = (text, selector = "button") =>
  evalJs(`(() => {
    const els = [...document.querySelectorAll(${JSON.stringify(selector)})];
    const el = els.find(e => (e.textContent || '').trim() === ${JSON.stringify(text)});
    if (!el) return false; el.click(); return true; })()`);

const setSelect = (value) =>
  evalJs(`(() => {
    const sel = [...document.querySelectorAll('select')].find(s => [...s.options].some(o => o.value === ${JSON.stringify(value)}));
    if (!sel) return false;
    const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set;
    setter.call(sel, ${JSON.stringify(value)});
    sel.dispatchEvent(new Event('change', { bubbles: true })); return true; })()`);

const readStats = () => evalJs("window.__NEURON_WORLD_STATS__ ?? null");
const readDebug = () => evalJs("window.__NEURON_WORLD_DEBUG__ ?? null");

async function sample(label, n = 5, gapMs = 2500) {
  const out = [];
  for (let i = 0; i < n; i++) {
    await sleep(gapMs);
    out.push(await readStats());
  }
  report.stats[label] = out;
  return out;
}

function step(name, ok, detail = "") {
  report.steps.push({ name, ok, detail });
  console.log(`${ok ? "OK  " : "FAIL"} ${name} ${detail}`);
}

async function verifyBackendTaskDispatch() {
  console.log("\n=== Backend Verification: Task Dispatch ===");
  const baseUrl = "http://127.0.0.1:8765";
  
  try {
    const empsRes = await fetch(`${baseUrl}/api/v1/company/employees?floor_number=9`);
    const emps = await empsRes.json();
    if (!emps.length) throw new Error("No employees found");
    const target = emps[0];
    const beforeCompleted = target.tasks_completed;
    
    const assignRes = await fetch(`${baseUrl}/api/v1/company/employees/${target.id}/assign`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        task: "Verify Living World floor navigation and employee persistence",
        title: "Verification Task",
        execute_async: false
      })
    });
    const proj = await assignRes.json();
    
    const afterRes = await fetch(`${baseUrl}/api/v1/company/employees/${target.id}`);
    const after = await afterRes.json();
    
    const taskOk = assignRes.ok && proj.status === "completed" && 
                   after.tasks_completed === beforeCompleted + 1 && 
                   after.status === "idle";
    
    const eventsRes = await fetch(`${baseUrl}/api/v1/events/recent`);
    const events = await eventsRes.json();
    const evTypes = events.map(e => e.event_type);
    const eventsOk = evTypes.includes("company_task_started") && evTypes.includes("company_task_completed");
    
    report.backendVerification.taskDispatch = {
      ok: taskOk && eventsOk,
      employeeId: target.id,
      employeeName: target.name,
      beforeCompleted,
      afterCompleted: after.tasks_completed,
      taskStatus: proj.status,
      employeeStatus: after.status,
      events: evTypes
    };
    step("backend task dispatch", taskOk && eventsOk, taskOk ? "" : "task failed");
    
    console.log("\n=== Backend Verification: Meeting Lifecycle ===");
    const meetRes = await fetch(`${baseUrl}/api/v1/company/meetings`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: "Verification Meeting",
        agenda: "Test meeting lifecycle",
        floor_number: 9,
        duration_seconds: 60
      })
    });
    const meeting = await meetRes.json();
    
    const activeRes = await fetch(`${baseUrl}/api/v1/company/meetings/active`);
    const active = await activeRes.json();
    
    const firstPid = meeting.participant_ids[0];
    const empDuringRes = await fetch(`${baseUrl}/api/v1/company/employees/${firstPid}`);
    const empDuring = await empDuringRes.json();
    
    const endRes = await fetch(`${baseUrl}/api/v1/company/meetings/${meeting.id}/end`, { method: "POST" });
    const endResult = await endRes.json();
    
    const empAfterRes = await fetch(`${baseUrl}/api/v1/company/employees/${firstPid}`);
    const empAfter = await empAfterRes.json();
    const activeAfterRes = await fetch(`${baseUrl}/api/v1/company/meetings/active`);
    const activeAfter = await activeAfterRes.json();
    
    const meetingOk = meetRes.ok && meeting.floor_number === 9 && 
                      active.some(m => m.id === meeting.id) &&
                      empDuring.status === "communicating" &&
                      endResult.ended === true &&
                      empAfter.status === "idle" &&
                      activeAfter.length === 0;
    
    report.backendVerification.meetingLifecycle = {
      ok: meetingOk,
      meetingId: meeting.id,
      floor: meeting.floor_number,
      participantCount: meeting.participant_ids.length,
      duringStatus: empDuring.status,
      afterStatus: empAfter.status,
      activeAfterCount: activeAfter.length
    };
    step("backend meeting lifecycle", meetingOk, meetingOk ? "" : "meeting failed");
    
  } catch (e) {
    report.backendVerification.error = String(e);
    step("backend verification", false, String(e));
  }
}

try {
  await waitForDevtools();
  const targets = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
  const page = targets.find((t) => t.type === "page");
  ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => {
    ws.onopen = res;
    ws.onerror = rej;
  });
  ws.onmessage = onMessage;

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Network.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1600, height: 1000, deviceScaleFactor: 2, mobile: false });
  await send("Page.navigate", { url: URL_ });
  await sleep(4000);

  report.gl = await evalJs(`(() => {
    const c = document.createElement('canvas');
    const gl = c.getContext('webgl2');
    if (!gl) return { supported: false };
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    return { supported: true, renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
             vendor: ext ? gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR), maxTex: gl.getParameter(gl.MAX_TEXTURE_SIZE) };
  })()`);
  report.userAgent = await evalJs("navigator.userAgent");
  console.log("WebGL:", JSON.stringify(report.gl));

  step("open Living World", await clickByText("Living World"));
  let have = false;
  for (let i = 0; i < 120 && !have; i++) {
    await sleep(500);
    have = Boolean(await readStats());
  }
  step("stats probe published", have, have ? "" : "window.__NEURON_WORLD_STATS__ never appeared in 60s");
  if (!have) {
    await shot("00_failed_to_load");
    throw new Error("World never produced render stats");
  }
  await sleep(15000);
  await shot("01_overview_default");
  await sample("default_overview", 5, 2500);

  const debugBefore = await readDebug();
  report.debug = debugBefore;
  console.log("Debug info:", JSON.stringify(debugBefore));

  for (const mode of ["third_person", "cinematic", "character_focus", "workstation", "top_down", "eye_level", "meeting", "neural_core"]) {
    step(`camera ${mode}`, await setSelect(mode));
    await sleep(4000);
    await shot(`02_cam_${mode}`);
  }
  await setSelect("overview");
  await sleep(2500);

  for (const q of ["low", "medium", "high", "cinematic"]) {
    const ok = await clickByText(q);
    step(`quality ${q}`, ok, ok ? "" : "button not present");
    if (ok) {
      await sleep(9000);
      await sample(`quality_${q}`, 4, 2500);
      await shot(`04_quality_${q}`);
    }
  }
  await clickByText("medium");
  await sleep(2000);

  const employeeNames = ["ORION", "ATLAS", "TUKARAM", "SHRUSHTI", "AEGIS", "SAGE", "NOVA", "ECHO"];
  for (const name of employeeNames) {
    const ok = await clickByExactText(name);
    step(`select employee ${name}`, ok, ok ? "" : "not found");
    if (ok) {
      await sleep(2000);
      const debug = await readDebug();
      console.log(`  After selecting ${name}:`, debug ? `cameraMode=${debug.cameraMode}, charCount=${debug.charCount}` : "no debug");
    }
  }

  await clickByText("11-Floor HQ");
  await sleep(2000);
  
  const floors = ["G", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"];
  for (const fl of floors) {
    const ok = await evalJs(`(() => {
      if (window.__NEURON_WORLD_DEBUG__ && window.__NEURON_WORLD_DEBUG__.setActiveFloor) {
        window.__NEURON_WORLD_DEBUG__.setActiveFloor(${fl === "G" ? 0 : parseInt(fl)});
        return true;
      }
      return false;
    })()`);
    step(`floor navigate ${fl}`, ok, ok ? "" : "no debug API");
    if (ok) {
      await sleep(3000);
      await shot(`05_floor_${fl}`);
      await sample(`floor_${fl}`, 3, 2000);
    }
  }

  console.log("\n=== Employee Identity Persistence Test ===");
  const empSelectOk = await clickByExactText("ORION");
  if (empSelectOk) {
    await sleep(2000);
    const debug1 = await readDebug();
    const empId1 = debug1?.selectedEmployeeId;
    
    await evalJs(`window.__NEURON_WORLD_DEBUG__?.setActiveFloor?.(5)`);
    await sleep(3000);
    
    const debug2 = await readDebug();
    const empId2 = debug2?.selectedEmployeeId;
    
    const persisted = empId1 && empId1 === empId2;
    report.employeePersistence = {
      ok: persisted,
      beforeFloor: debug1?.activeFloor,
      afterFloor: debug2?.activeFloor,
      beforeEmployeeId: empId1,
      afterEmployeeId: empId2
    };
    step("employee identity persistence", persisted, persisted ? "" : "employee selection lost");
  } else {
    report.employeePersistence = { ok: false, reason: "could not select employee" };
    step("employee identity persistence", false, "could not select employee");
  }

  step("enter visitor mode", await clickByText("Visitor Mode"));
  await sleep(3000);
  await shot("06_visitor_mode");
  await sample("visitor_mode", 3, 2000);
  
  for (const fl of [0, 5, 9, 10]) {
    const ok = await evalJs(`window.__NEURON_WORLD_DEBUG__?.setActiveFloor?.(${fl})`);
    step(`visitor floor ${fl}`, ok, ok ? "" : "no debug API");
    if (ok) {
      await sleep(3000);
      await shot(`07_visitor_floor_${fl}`);
    }
  }

  await clickByText("11-Floor HQ");
  await sleep(2000);

  await verifyBackendTaskDispatch();

  report.debug = await readDebug();

  if (SOAK_SECONDS > 0) {
    const t0 = Date.now();
    const series = [];
    while ((Date.now() - t0) / 1000 < SOAK_SECONDS) {
      await sleep(10000);
      const s = await readStats();
      series.push({ t: Math.round((Date.now() - t0) / 1000), fps: s?.fps, heap: s?.jsHeapMB, geoms: s?.geometries, tex: s?.textures, calls: s?.drawCalls });
    }
    report.soak = series;
  }
} catch (e) {
  report.fatal = String(e);
  console.error("FATAL", e);
} finally {
  report.finishedAt = new Date().toISOString();
  writeFileSync(join(OUT, "report.json"), JSON.stringify(report, null, 2));
  try { ws?.close(); } catch {}
  chrome.kill("SIGTERM");
  await sleep(500);
  console.log(`Report: ${join(OUT, "report.json")}`);
  process.exit(report.fatal ? 1 : 0);
}
