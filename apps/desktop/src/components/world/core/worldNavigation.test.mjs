import assert from "node:assert/strict";
import { describe, it } from "node:test";
import esbuild from "../../../../node_modules/esbuild/lib/main.js";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/core/WorldNavigation.ts"],
  bundle: true,
  write: false,
  format: "cjs",
});
const m = { exports: {} };
new Function("exports", "module", out.outputFiles[0].text)(m.exports, m);
const { WorldNavigation } = m.exports;

describe("WorldNavigation", () => {
  it("starts in overview mode with empty history", () => {
    const nav = new WorldNavigation();
    assert.equal(nav.getCurrentMode(), "overview");
    assert.equal(nav.getPreviousMode(), null);
    assert.equal(nav.canGoBack(), false);
    assert.equal(nav.canGoForward(), false);
  });

  it("allows valid transitions from overview", () => {
    for (const target of ["floor", "department", "command-center", "visitor"]) {
      const nav = new WorldNavigation();
      assert.equal(nav.navigate(target), true);
      assert.equal(nav.getCurrentMode(), target);
      assert.equal(nav.getPreviousMode(), "overview");
    }
  });

  it("blocks invalid transitions", () => {
    const nav1 = new WorldNavigation();
    nav1.navigate("visitor");
    assert.equal(nav1.navigate("executive"), false);
    assert.equal(nav1.getCurrentMode(), "visitor");

    const nav2 = new WorldNavigation();
    nav2.navigate("floor");
    assert.equal(nav2.navigate("executive"), false);
    assert.equal(nav2.getCurrentMode(), "floor");

    const nav3 = new WorldNavigation();
    nav3.navigate("department");
    assert.equal(nav3.navigate("visitor"), false);
    assert.equal(nav3.getCurrentMode(), "department");
  });

  it("supports back, forward, replaceCurrent, and clearHistory", () => {
    const nav = new WorldNavigation();
    assert.equal(nav.goBack(), false);
    assert.equal(nav.goForward(), false);

    nav.navigate("floor");
    const lenAfterFloor = nav.getHistory().length;
    nav.navigate("floor");
    assert.equal(nav.getHistory().length, lenAfterFloor);

    nav.navigate("department");
    assert.equal(nav.goBack(), true);
    assert.equal(nav.getCurrentMode(), "floor");
    assert.equal(nav.getPreviousMode(), "department");

    assert.equal(nav.goForward(), true);
    assert.equal(nav.getCurrentMode(), "department");

    nav.clearHistory();
    assert.equal(nav.getCurrentMode(), "department");
    assert.equal(nav.getPreviousMode(), null);
    assert.equal(nav.canGoBack(), false);
  });
});
