import assert from "node:assert/strict";
import { describe, it } from "node:test";
import esbuild from "../../../../node_modules/esbuild/lib/main.js";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/core/WorldPermissions.ts"],
  bundle: true,
  write: false,
  format: "cjs",
  external: ["react"],
});
const m = { exports: {} };
const fakeRequire = (id) => {
  if (id === "react") {
    return {
      createContext: () => ({ Provider: () => null }),
      useContext: () => ({}),
      useReducer: () => [{}, () => {}],
      useEffect: () => {},
      useCallback: (fn) => fn,
      createElement: () => null,
    };
  }
  if (id === "react/jsx-runtime") {
    return { jsx: () => null, jsxs: () => null, Fragment: "Fragment" };
  }
  throw new Error(`Unexpected require: ${id}`);
};
new Function("exports", "module", "require", out.outputFiles[0].text)(m.exports, m, fakeRequire);
const { checkAccess } = m.exports;

function createContext(overrides = {}) {
  return {
    userScope: "default",
    userRole: "user",
    isAuthenticated: true,
    isAdmin: false,
    isOwner: false,
    userId: "user-001",
    employeeId: "emp-001",
    departmentId: "dept-engineering",
    floorNumber: 9,
    ...overrides,
  };
}

describe("WorldPermissions", () => {
  it("allows unauthenticated read only on public resources", () => {
    const ctx = createContext({ isAuthenticated: false });
    assert.equal(checkAccess(ctx, "employee", undefined, "read").allowed, true);
    assert.equal(checkAccess(ctx, "department", undefined, "read").allowed, true);
    assert.equal(checkAccess(ctx, "floor", undefined, "read").allowed, true);
    assert.equal(checkAccess(ctx, "employee", undefined, "write").allowed, false);
    assert.equal(checkAccess(ctx, "project", undefined, "write").allowed, false);
  });

  it("grants owner and admin full access", () => {
    const resources = [
      "employee",
      "department",
      "floor",
      "project",
      "task",
      "meeting",
      "memory",
      "analytics",
      "settings",
    ];
    for (const ctx of [
      createContext({ isOwner: true, isAdmin: false }),
      createContext({ isOwner: false, isAdmin: true }),
    ]) {
      for (const resource of resources) {
        for (const action of ["read", "write", "delete"]) {
          assert.equal(checkAccess(ctx, resource, undefined, action).allowed, true);
        }
      }
    }
  });
});
