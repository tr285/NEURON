#!/usr/bin/env node
/**
 * NEURON Living World CDP capture / audit driver.
 *
 * Launches its own disposable Chrome profile (never touches the user's browser),
 * opens the Vite dev server (or any URL), enters the Living World section and records:
 *   - WebGL renderer string (so software rendering is never mistaken for GPU numbers)
 *   - window.__NEURON_WORLD_STATS__ samples per quality level
 *   - console errors, uncaught exceptions, failed network requests
 *   - screenshots per camera mode / selected agent
 *
 * Usage:
 *   node scripts/world_cdp_capture.mjs --tag baseline [--url http://127.0.0.1:1420/] [--soak 0]
 *
 * Output: docs/living_world/<tag>/{report.json, *.png}
 * Requires Node >= 22 (global WebSocket) and Google Chrome installed.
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
};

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

async function waitForDevtools() {
  for (let i = 0; i < 80; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      if (r.ok) return;
    } catch {
      /* not ready */
    }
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

const setSelect = (value) =>
  evalJs(`(() => {
    const sel = [...document.querySelectorAll('select')].find(s => [...s.options].some(o => o.value === ${JSON.stringify(value)}));
    if (!sel) return false;
    const setter = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set;
    setter.call(sel, ${JSON.stringify(value)});
    sel.dispatchEvent(new Event('change', { bubbles: true })); return true; })()`);

const readStats = () => evalJs("window.__NEURON_WORLD_STATS__ ?? null");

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
  await sleep(15000); // let GLBs stream in / settle
  await shot("01_overview_default");
  await sample("default_overview", 5, 2500);

  report.agents = await evalJs(`(() => [...document.querySelectorAll('aside button .font-mono')].map(e => e.parentElement.textContent.trim()))()`);

  for (const mode of ["third_person", "cinematic", "character_focus", "workstation", "top_down", "eye_level", "meeting", "neural_core"]) {
    step(`camera ${mode}`, await setSelect(mode));
    await sleep(4000);
    await shot(`02_cam_${mode}`);
  }
  for (const name of ["ORION", "ATLAS", "TUKARAM", "SHRUSHTI"]) {
    step(`select ${name}`, await clickByText(name));
    for (const mode of ["full_body", "face_closeup", "desk"]) {
      await setSelect(mode);
      await sleep(3500);
      await shot(`03_${name.toLowerCase()}_${mode}`);
    }
  }
  await setSelect("overview");
  await sleep(2500);

  for (const q of ["LOW", "MEDIUM", "HIGH", "CINEMATIC"]) {
    const ok = await clickByText(q);
    if (!ok) {
      step(`quality ${q}`, false, "button not present");
      continue;
    }
    step(`quality ${q}`, true);
    await sleep(9000);
    await sample(`quality_${q.toLowerCase()}`, 4, 2500);
    await shot(`04_quality_${q.toLowerCase()}`);
  }
  await clickByText("MEDIUM");
  report.debug = await evalJs("window.__NEURON_WORLD_DEBUG__ ? { quality: window.__NEURON_WORLD_DEBUG__.quality, cameraMode: window.__NEURON_WORLD_DEBUG__.cameraMode, charCount: Object.keys(window.__NEURON_WORLD_DEBUG__.getCharacters()).length } : null");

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
  try {
    ws?.close();
  } catch {
    /* ignore */
  }
  chrome.kill("SIGTERM");
  await sleep(500);
  console.log(`Report: ${join(OUT, "report.json")}`);
  process.exit(report.fatal ? 1 : 0);
}
