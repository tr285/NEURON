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
const models = new Set();
const hairs = new Set();
const silhouettes = new Set();

for (let i = 1; i <= 120; i++) {
  const id = `titan-emp-${String(i).padStart(3, "0")}`;
  const p = m.exports.resolveCharacterProfile(id, `Employee ${i}`, `Role ${i}`);
  assert.ok(!p.modelPath.includes("Soldier.glb"), `${id} should not use Soldier.glb`);
  assert.ok(p.headScale && p.headScale.length === 3, `${id} missing headScale`);
  assert.ok(p.clothingSilhouette, `${id} missing clothingSilhouette`);
  const sig = JSON.stringify([
    p.modelPath,
    p.hairStyle,
    p.skinTint,
    p.hairColor,
    p.clothingSilhouette,
    p.targetHeight,
    p.proportionScale,
    p.headScale,
  ]);
  assert.ok(!sigs.has(sig), `Duplicate visual signature detected for ${id}`);
  sigs.add(sig);
  models.add(p.modelPath);
  hairs.add(p.hairStyle);
  silhouettes.add(p.clothingSilhouette);
}

console.log(
  `CHARACTER_CATALOG_120_PASS: ${sigs.size} unique profiles | ${models.size} base GLBs | ${hairs.size} hairstyles | ${silhouettes.size} silhouettes`
);
