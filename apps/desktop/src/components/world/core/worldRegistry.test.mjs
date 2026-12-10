import assert from "node:assert/strict";
import { describe, it } from "node:test";
import esbuild from "../../../../node_modules/esbuild/lib/main.js";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/core/WorldRegistry.ts"],
  bundle: true,
  write: false,
  format: "cjs",
});
const m = { exports: {} };
new Function("exports", "module", out.outputFiles[0].text)(m.exports, m);
const { WorldRegistry } = m.exports;

function makeEmployee(id, name, department_id = "dept-engineering", floor_number = 9) {
  return {
    id,
    employee_code: `NX-${id.slice(-3)}`,
    name,
    role: "Engineer",
    department_id,
    department_name: "Engineering",
    manager_id: null,
    floor_number,
    workstation_id: `ws-${id.slice(-3)}`,
    personality: "p",
    skills: [],
    tools_allowlist: [],
    system_prompt: "p",
    memory_namespace: `ns/${department_id}/${id}`,
    character_asset: "",
    appearance: {},
    voice_profile: { voice_name: "Alex", speaking_rate_wpm: 168 },
    status: "idle",
    current_task_id: null,
    performance_score: 1.0,
    tasks_completed: 0,
    tasks_failed: 0,
    is_paused: 0,
    updated_at: "2024-01-01T00:00:00Z",
    skills_json: "[]",
    tools_allowlist_json: "[]",
    appearance_json: "{}",
    voice_profile_json: "{}",
  };
}

describe("WorldRegistry", () => {
  it("registers, filters, searches, updates, and reports stats", () => {
    const reg = new WorldRegistry();
    const emp1 = makeEmployee("emp-001", "John Doe", "dept-engineering", 9);
    const emp2 = makeEmployee("emp-002", "Jane Roe", "dept-security", 10);

    reg.setEmployees([emp1, emp2]);
    assert.equal(reg.getEmployee("emp-001")?.name, "John Doe");
    assert.equal(reg.getEmployeesByDepartment("dept-engineering").length, 1);
    assert.equal(reg.getEmployeesByDepartment("dept-security").length, 1);
    assert.equal(reg.getEmployeesByFloor(9).length, 1);
    assert.equal(reg.getEmployeesByFloor(10).length, 1);

    assert.equal(reg.searchEmployees("John").length, 1);
    assert.equal(reg.searchEmployees("Engineer").length, 2);
    assert.equal(reg.searchEmployees("NX-001").length, 1);
    assert.equal(reg.searchEmployees("NonExistent").length, 0);

    reg.removeEmployee("emp-001");
    assert.equal(reg.getEmployeesByDepartment("dept-engineering").length, 0);

    reg.addEmployee(emp1);
    assert.equal(reg.getEmployeesByDepartment("dept-engineering").length, 1);

    const stats = reg.getStats();
    assert.equal(stats.employeeCount, 2);
    assert.equal(stats.employeesByStatus.idle, 2);
  });
});
