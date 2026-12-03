import assert from "node:assert/strict";
import { CharacterBehaviourController } from "./characterController.ts";
import { buildWorldNavGrid, findWorldPath } from "./worldNavigation.ts";

const mockAgent = {
  id: "agent-nova",
  name: "NOVA",
  role: "Developer",
  description: "AST analysis engineer",
  avatar_color: "#34d399",
  home_location_id: "development_district",
  current_location_id: "development_district",
  current_task_id: null,
  objective: "",
  state: "Idle",
  status_message: "Standing by",
  project_id: null,
  is_paused: 0,
  updated_at: "2026-12-02T00:00:00Z",
};

const ctrl = new CharacterBehaviourController(mockAgent, { x: 18, y: 0.305, z: -10.8 });

// 1. Metadata & initial IDLE state (never fake working when backend Idle)
const init = ctrl.report_status();
assert.equal(init.id, "agent-nova");
assert.equal(init.name, "NOVA");
assert.equal(init.state, "IDLE");
assert.equal(init.availableActions.length, 13);

// 2. All 13 action methods validated
assert.equal(ctrl.move_to({ x: 5, y: 0, z: 5 }).ok, true);
assert.equal(ctrl.record.state, "WALKING");

assert.equal(ctrl.move_to({ x: NaN, y: 0, z: 0 }).ok, false);
assert.equal(ctrl.look_at({ x: 0, y: 1.5, z: 0 }).ok, true);
assert.equal(ctrl.follow("agent-orion").ok, true);
assert.equal(ctrl.record.state, "FOLLOWING");
assert.equal(ctrl.follow("agent-nova").ok, false); // cannot follow self
assert.equal(ctrl.stop().ok, true);
assert.equal(ctrl.record.state, "IDLE");

assert.equal(ctrl.walk().ok, true);
assert.equal(ctrl.run().ok, true);
assert.equal(ctrl.interact("workstation_terminal").ok, true);
assert.equal(ctrl.speak("Status check complete").ok, true);
assert.equal(ctrl.listen().ok, true);
assert.equal(ctrl.perform_task("Analyze repository dependencies").ok, true);
// Duplicate identical task must be blocked while already WORKING on it
assert.equal(ctrl.perform_task("Analyze repository dependencies").ok, false);
assert.equal(ctrl.change_animation("celebrate").ok, true);
assert.equal(ctrl.react("security alert triggered").state, "ALERT");
assert.equal(ctrl.react("task failed due to error").state, "ERROR");

// 3. Invalid transition blocked: ERROR cannot transition straight to FOLLOWING or WORKING
assert.equal(ctrl.follow("agent-orion").ok, false);
assert.equal(ctrl.perform_task("something").ok, false);

// Recover from ERROR -> IDLE via stop(), then verify paused agent blocks movement
assert.equal(ctrl.stop().ok, true);
ctrl.record.isPaused = true;
assert.equal(ctrl.move_to({ x: 1, y: 0, z: 1 }).ok, false);
ctrl.record.isPaused = false;

// 4. Honest backend sync: Idle backend must NEVER show WORKING state
ctrl.syncFromBackend({ ...mockAgent, state: "Idle" }, { x: 18, y: 0.305, z: -10.8 }, 0.05, false, Date.now() + 99999);
assert.equal(ctrl.record.state, "IDLE");

// 5. A* pathfinding avoids Central Neural Core (0, 0) cylinder radius 4.1
const navGrid = buildWorldNavGrid([
  { district_type: "core", pos_x: 0, pos_z: 0 },
  { district_type: "research", pos_x: -10, pos_z: -6 },
  { district_type: "development", pos_x: 10, pos_z: -6 },
]);
const path = findWorldPath(navGrid, { x: -10, z: 0 }, { x: 10, z: 0 });
assert.ok(path.length >= 2, "Path around center core must detour around (0,0)");
for (const wp of path) {
  const distFromCenter = Math.hypot(wp.x, wp.z);
  assert.ok(distFromCenter >= 3.5, `Waypoint (${wp.x}, ${wp.z}) passes inside Neural Core!`);
}

console.log("CHARACTER_CONTROLLER_TESTS_PASS: all assertions passed");
