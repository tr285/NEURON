import assert from "node:assert/strict";
import { describe, it } from "node:test";
import esbuild from "../../../../node_modules/esbuild/lib/main.js";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/core/WorldEventBus.ts"],
  bundle: true,
  write: false,
  format: "cjs",
});
const m = { exports: {} };
new Function("exports", "module", out.outputFiles[0].text)(m.exports, m);
const { WorldEventBus, WorldEvents } = m.exports;

describe("WorldEventBus", () => {
  it("subscribes, emits, and unsubscribes", () => {
    const bus = new WorldEventBus();
    const received = [];
    const sub = bus.on("test:event", (e) => received.push(e));
    bus.emit("test:event", { data: "test1" });
    assert.equal(received.length, 1);
    assert.equal(received[0].data, "test1");

    sub.unsubscribe();
    bus.emit("test:event", { data: "test2" });
    assert.equal(received.length, 1);
  });

  it("supports multiple subscribers independently", () => {
    const bus = new WorldEventBus();
    const e1 = [];
    const e2 = [];
    const sub1 = bus.on("test:event", (e) => e1.push(e));
    bus.on("test:event", (e) => e2.push(e));

    bus.emit("test:event", { data: "test" });
    assert.equal(e1.length, 1);
    assert.equal(e2.length, 1);

    sub1.unsubscribe();
    bus.emit("test:event", { data: "test2" });
    assert.equal(e1.length, 1);
    assert.equal(e2.length, 2);
  });

  it("supports emitAsync without throwing", async () => {
    const bus = new WorldEventBus();
    const received = [];
    bus.on("test:event", (e) => received.push(e));
    bus.emitAsync("test:event", { data: "async" });
    await new Promise((r) => setTimeout(r, 10));
    assert.equal(received.length, 1);
    assert.equal(received[0].data, "async");
  });

  it("clears single event and all listeners", () => {
    const bus = new WorldEventBus();
    const e1 = [];
    const e2 = [];
    bus.on("event1", (e) => e1.push(e));
    bus.on("event2", (e) => e2.push(e));
    bus.clear("event1");
    bus.emit("event1", { data: "1" });
    bus.emit("event2", { data: "2" });
    assert.equal(e1.length, 0);
    assert.equal(e2.length, 1);

    bus.clearAll();
    bus.emit("event2", { data: "3" });
    assert.equal(e2.length, 1);
  });

  it("tracks listenerCount and isolates handler errors", () => {
    const bus = new WorldEventBus();
    assert.equal(bus.listenerCount("test:event"), 0);
    const sub1 = bus.on("test:event", () => {
      throw new Error("Handler error");
    });
    const received = [];
    bus.on("test:event", (e) => received.push(e));
    assert.equal(bus.listenerCount("test:event"), 2);

    const origErr = console.error;
    console.error = () => {};
    try {
      bus.emit("test:event", { data: "ok" });
    } finally {
      console.error = origErr;
    }
    assert.equal(received.length, 1);

    sub1.unsubscribe();
    assert.equal(bus.listenerCount("test:event"), 1);
  });

  it("exposes predefined WorldEvents constants", () => {
    assert.equal(WorldEvents.MODE_CHANGED, "mode:changed");
    assert.equal(WorldEvents.FLOOR_CHANGED, "floor:changed");
    assert.equal(WorldEvents.EMPLOYEE_SELECTED, "employee:selected");
  });
});
