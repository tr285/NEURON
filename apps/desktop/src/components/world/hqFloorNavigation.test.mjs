import assert from "node:assert/strict";
import { describe, it } from "node:test";
import esbuild from "../../../node_modules/esbuild/lib/main.js";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/hqFloorNavigation.ts"],
  bundle: true,
  write: false,
  format: "cjs",
  external: ["three"],
});
const m = { exports: {} };
const fakeRequire = (id) => {
  if (id === "three") return {};
  throw new Error(`Unexpected require: ${id}`);
};
new Function("exports", "module", "require", out.outputFiles[0].text)(m.exports, m, fakeRequire);
const {
  isWalkableOnFloor,
  resolveFloorCollision,
  computeMeetingSeat,
  computeHQFloorPath,
} = m.exports;

describe("hqFloorNavigation", () => {
  it("blocks open atrium void on upper floors while allowing skybridges on Floors 2, 5, 8", () => {
    assert.equal(isWalkableOnFloor(3, 0, 4.2), false, "Floor 3 atrium center must be blocked");
    assert.equal(isWalkableOnFloor(2, 0, 4.2), true, "Floor 2 skybridge must be walkable");
    assert.equal(isWalkableOnFloor(5, 0, -1.2), true, "Floor 5 skybridge must be walkable");
    assert.equal(isWalkableOnFloor(8, 0, 4.2), true, "Floor 8 skybridge must be walkable");
  });

  it("blocks central spire and ground-floor reflecting pool except stone bridges", () => {
    assert.equal(isWalkableOnFloor(0, 0, -9.8), false, "Central spire must be blocked");
    assert.equal(isWalkableOnFloor(0, 0, 3.8), false, "Reflecting pool water must be blocked");
    assert.equal(isWalkableOnFloor(0, 0, -0.6), true, "North stone bridge must be walkable");
    assert.equal(isWalkableOnFloor(0, 0, 8.2), true, "South stone bridge must be walkable");
  });

  it("slides cleanly along atrium railings and routes West->East around North Spine", () => {
    const res = resolveFloorCollision(4, -12.0, 4.0, -9.0, 4.5);
    assert.equal(res.collided, true);
    assert.equal(res.x, -12.0);
    assert.equal(res.z, 4.5);

    const path = computeHQFloorPath(4, -18.0, 6.0, 18.0, 6.0);
    assert.ok(path.length >= 3, "West-to-East path on Floor 4 must route around atrium void");
    for (const wp of path) {
      assert.equal(isWalkableOnFloor(4, wp.x, wp.z), true);
    }
  });

  it("computes inward-facing meeting seats for floor conference rooms and Floor 10 boardroom", () => {
    const f9Seat = computeMeetingSeat(9, 0, 6, "floor_conference");
    assert.ok(Math.abs(f9Seat.x - 25.5) < 3.0);
    assert.ok(Math.abs(f9Seat.z - -11.5) < 2.0);

    const execSeat = computeMeetingSeat(10, 2, 10, "exec_boardroom");
    assert.ok(Math.abs(execSeat.x) <= 5.0);
    assert.ok(Math.abs(execSeat.z - 12.2) <= 2.2);
  });
});
