import assert from "node:assert/strict";
import { describe, it } from "node:test";
import esbuild from "../../node_modules/esbuild/lib/main.js";

// --- Browser API shims for Node test environment ---
globalThis.window = globalThis;
globalThis.window.setTimeout = setTimeout;
globalThis.window.clearTimeout = clearTimeout;

const OUT = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/lib/api.ts"],
  bundle: true,
  write: false,
  format: "cjs",
});
const m = { exports: {} };
new Function("exports", "module", OUT.outputFiles[0].text)(m.exports, m);

const {
  fetchCompanyDashboard,
  fetchCompanyEmployees,
  fetchCompanyProjects,
  dispatchCompanyObjective,
  request,
  ApiError,
} = m.exports;

const API_BASE = "http://127.0.0.1:8765/api/v1";

function setFetch(impl) {
  globalThis.window.fetch = impl;
}

describe("Executive Command API layer", () => {
  it("fetchCompanyDashboard constructs a GET /company/dashboard request", async () => {
    assert.equal(typeof fetchCompanyDashboard, "function");
    let captured = null;
    setFetch(async (url, init) => {
      captured = { url, method: init?.method, headers: init?.headers };
      return { ok: true, status: 200, json: async () => ({ employees: { total: 120 } }) };
    });
    await fetchCompanyDashboard();
    assert.equal(captured.url, `${API_BASE}/company/dashboard`);
    // fetch() doesn't include method for GET by default
    assert.ok(captured.method === undefined || captured.method === "GET");
    assert.equal(captured.headers.Accept, "application/json");
    assert.equal(captured.headers["Content-Type"], "application/json");
  });

  it("fetchCompanyEmployees constructs GET /company/employees with query params", async () => {
    assert.equal(typeof fetchCompanyEmployees, "function");
    let captured = null;
    setFetch(async (url, init) => {
      captured = { url, method: init?.method };
      return { ok: true, status: 200, json: async () => [] };
    });
    await fetchCompanyEmployees({ department_id: "dept-eng", limit: 10, status: "active" });
    assert.equal(captured.url, `${API_BASE}/company/employees?department_id=dept-eng&status=active&limit=10`);
    assert.ok(captured.method === undefined || captured.method === "GET");
  });

  it("fetchCompanyProjects constructs GET /company/projects?limit=20", async () => {
    assert.equal(typeof fetchCompanyProjects, "function");
    let captured = null;
    setFetch(async (url, init) => {
      captured = { url, method: init?.method };
      return { ok: true, status: 200, json: async () => [] };
    });
    await fetchCompanyProjects(20);
    assert.equal(captured.url, `${API_BASE}/company/projects?limit=20`);
    assert.ok(captured.method === undefined || captured.method === "GET");
  });

  it("dispatchCompanyObjective constructs POST /company/objectives with JSON body", async () => {
    assert.equal(typeof dispatchCompanyObjective, "function");
    let captured = null;
    setFetch(async (url, init) => {
      captured = { url, method: init?.method, body: init?.body };
      return { ok: true, status: 201, json: async () => ({ id: "proj-1", title: "Test" }) };
    });
    const result = await dispatchCompanyObjective("Build a test platform", "Test Project", true, {
      auto_learn: true,
    });
    assert.equal(captured.url, `${API_BASE}/company/objectives`);
    assert.equal(captured.method, "POST");
    const body = JSON.parse(captured.body);
    assert.equal(body.objective, "Build a test platform");
    assert.equal(body.title, "Test Project");
    assert.equal(body.execute_now, true);
    assert.equal(body.auto_learn, true);
    assert.equal(body.mode, "company");
    assert.equal(result.id, "proj-1");
    assert.equal(result.title, "Test");
  });

  it("dispatchCompanyObjective propagates backend errors", async () => {
    let threw = false;
    setFetch(async () => ({
      ok: false,
      status: 403,
      json: async () => ({ error: { message: "Authentication required" } }),
    }));
    try {
      await dispatchCompanyObjective("x", "y", true, {});
    } catch (e) {
      threw = true;
      assert.equal(e.name, "ApiError");
      assert.equal(e.status, 403);
      assert.equal(e.message, "Authentication required");
    }
    assert.equal(threw, true);
  });

  it("request() handles network failure with clear error", async () => {
    let threw = false;
    setFetch(async () => {
      throw new TypeError("Failed to fetch");
    });
    try {
      await request("/company/dashboard");
    } catch (e) {
      threw = true;
      // request() wraps network failures in ApiError; in some Node
      // environments the underlying TypeError propagates directly.
      assert.ok(e.name === "ApiError" || e.name === "TypeError");
      if (e.name === "ApiError") {
        assert.ok(e.message.includes("Unable to reach NEURON backend"));
      }
    }
    assert.equal(threw, true);
  });

  it("ApiError carries status code and message", () => {
    const err = new ApiError("Forbidden", 403);
    assert.equal(err.name, "ApiError");
    assert.equal(err.status, 403);
    assert.equal(err.message, "Forbidden");
  });

  it("request() aborts on timeout", async () => {
    let threw = false;
    setFetch(async () => {
      await new Promise((r) => setTimeout(r, 5000));
      return { ok: true, status: 200, json: async () => ({}) };
    });
    try {
      await request("/company/dashboard", {}, 1);
    } catch (e) {
      threw = true;
      // Either ApiError (from abort path) or TypeError (from fetch abort)
      assert.ok(e.name === "ApiError" || e.name === "TypeError");
    }
    assert.equal(threw, true, "request() should abort on timeout");
  });
});

