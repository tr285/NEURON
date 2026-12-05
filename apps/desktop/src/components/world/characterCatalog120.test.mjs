import assert from "node:assert/strict";
import esbuild from "../../../node_modules/esbuild/lib/main.js";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/characterCatalog120.ts"],
  bundle: true,
  write: false,
  format: "cjs",
});
const m = { exports: {} };
new Function("exports", "module", out.outputFiles[0].text)(m.exports, m);

const sigs = new Set();
const bodyIds = new Set();
const presentations = { masculine: 0, feminine: 0, androgynous: 0 };
const heightRange = { min: Infinity, max: -Infinity };
const deptPresentations: Record<number, Set<string>> = {};

for (let i = 1; i <= 120; i++) {
  const id = `titan-emp-${String(i).padStart(3, "0")}`;
  const p = m.exports.resolveCharacterProfile(id, `Employee ${i}`, `Role ${i}`);
  assert.ok(!p.modelPath.includes("Soldier.glb"), `${id} should not use Soldier.glb`);
  assert.ok(p.bodyProfileId, `${id} missing bodyProfileId`);
  assert.ok(p.bodyPresentation, `${id} missing bodyPresentation`);
  assert.ok(p.headScale && p.headScale.length === 3, `${id} missing headScale`);
  assert.ok(p.clothingSilhouette, `${id} missing clothingSilhouette`);
  assert.ok(p.proportionScale && p.proportionScale.length === 3, `${id} missing proportionScale`);
  assert.ok(p.clothingFit, `${id} missing clothingFit`);
  assert.ok(p.facialStructure, `${id} missing facialStructure`);

  presentations[p.bodyPresentation] += 1;
  bodyIds.add(p.bodyProfileId);
  heightRange.min = Math.min(heightRange.min, p.targetHeight);
  heightRange.max = Math.max(heightRange.max, p.targetHeight);

  const dept = Math.floor((i - 1) / 10);
  if (!deptPresentations[dept]) deptPresentations[dept] = new Set();
  deptPresentations[dept].add(p.bodyPresentation);

  if (p.bodyPresentation === "feminine") {
    assert.ok(
      p.modelPath.includes("Michelle.glb") || p.modelPath.includes("vaishu.glb") || p.modelPath.includes("shrushti.glb"),
      `${id} feminine presentation must use feminine base GLB, got ${p.modelPath}`
    );
    assert.equal(p.facialHairStyle, "none", `${id} feminine presentation should not auto-assign facial hair`);
  }

  const sig = JSON.stringify([
    p.modelPath,
    p.bodyProfileId,
    p.hairStyle,
    p.skinTint,
    p.hairColor,
    p.clothingSilhouette,
    p.targetHeight,
    p.headScale,
    p.proportionScale,
  ]);
  assert.ok(!sigs.has(sig), `Duplicate visual signature detected for ${id}`);
  sigs.add(sig);
}

assert.ok(presentations.masculine >= 40, `Expected >=40 masculine profiles, got ${presentations.masculine}`);
assert.ok(presentations.feminine >= 40, `Expected >=40 feminine profiles, got ${presentations.feminine}`);
assert.ok(presentations.androgynous >= 10, `Expected >=10 androgynous profiles, got ${presentations.androgynous}`);
assert.ok(bodyIds.size >= 14, `Expected >=14 distinct body profiles used, got ${bodyIds.size}`);
assert.ok(heightRange.min <= 1.60, `Expected min height <= 1.60, got ${heightRange.min}`);
assert.ok(heightRange.max >= 1.85, `Expected max height >= 1.85, got ${heightRange.max}`);

// Each department should have at least 2 different presentations
for (const [dept, pres] of Object.entries(deptPresentations)) {
  assert.ok(pres.size >= 2, `Department ${dept} has only ${pres.size} presentations`);
}

console.log(
  `CHARACTER_CATALOG_120_PASS: ${sigs.size} unique | masc=${presentations.masculine}, fem=${presentations.feminine}, andro=${presentations.androgynous} | bodyProfiles=${bodyIds.size} | height=${heightRange.min.toFixed(2)}-${heightRange.max.toFixed(2)}m`
);
