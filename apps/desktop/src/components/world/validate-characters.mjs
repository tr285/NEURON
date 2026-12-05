#!/usr/bin/env node
/**
 * Character Validation Script
 * Run with: node apps/desktop/src/components/world/validate-characters.mjs
 * Verifies all 120 employees have distinct body profiles and visual signatures.
 */

import esbuild from "esbuild";

const out = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/characterCatalog120.ts"],
  bundle: true,
  write: false,
  format: "cjs",
  platform: "node",
});

const m = { exports: {} };
new Function("exports", "module", out.outputFiles[0].text)(m.exports, m);
const { resolveCharacterProfile } = m.exports;

const bodyOut = esbuild.buildSync({
  entryPoints: ["apps/desktop/src/components/world/bodyProfiles.ts"],
  bundle: true,
  write: false,
  format: "cjs",
  platform: "node",
});

const bodyModule = { exports: {} };
new Function("exports", "module", bodyOut.outputFiles[0].text)(bodyModule.exports, bodyModule);
const { BODY_PROFILES } = bodyModule.exports;

console.log("🔍 Validating 120 Employee Character Profiles...\n");

const signatures = new Map();
const bodyProfileUsage = new Map();
const presentationCounts = { masculine: 0, feminine: 0, androgynous: 0 };
const heightRange = { min: Infinity, max: -Infinity };
const deptPresentations = {};
const meshScales = new Set();
const clothingFits = new Set();
const facialStructures = new Set();
const duplicates = [];

for (let i = 1; i <= 120; i++) {
  const id = `titan-emp-${String(i).padStart(3, "0")}`;
  const profile = resolveCharacterProfile(id, `Employee ${i}`, `Role ${i}`);

  const bodyId = profile.bodyProfileId;
  bodyProfileUsage.set(bodyId, (bodyProfileUsage.get(bodyId) || 0) + 1);

  presentationCounts[profile.bodyPresentation]++;

  heightRange.min = Math.min(heightRange.min, profile.targetHeight);
  heightRange.max = Math.max(heightRange.max, profile.targetHeight);

  const dept = Math.floor((i - 1) / 10);
  if (!deptPresentations[dept]) deptPresentations[dept] = new Set();
  deptPresentations[dept].add(profile.bodyPresentation);

  meshScales.add(profile.proportionScale.join(","));

  if (profile.clothingFit) {
    const fit = profile.clothingFit;
    clothingFits.add([
      fit.torsoWidth.toFixed(2),
      fit.waistSuppression.toFixed(2),
      fit.hemLength.toFixed(3),
      fit.sleeveLength.toFixed(3),
      fit.collarHeight.toFixed(2),
    ].join(","));
  }

  if (profile.facialStructure) {
    const f = profile.facialStructure;
    facialStructures.add([
      f.jawWidth.toFixed(2),
      f.cheekProminence.toFixed(2),
      f.browProminence.toFixed(2),
      f.chinProjection.toFixed(2),
      f.faceRatio.toFixed(2),
    ].join(","));
  }

  const sig = JSON.stringify([
    profile.modelPath,
    profile.bodyProfileId,
    profile.hairStyle,
    profile.skinTint,
    profile.hairColor,
    profile.clothingSilhouette,
    profile.targetHeight,
    profile.headScale,
    profile.proportionScale,
  ]);

  if (signatures.has(sig)) {
    duplicates.push(`${id} duplicates ${signatures.get(sig)}`);
  } else {
    signatures.set(sig, id);
  }
}

console.log(`✅ Unique visual signatures: ${signatures.size}/120`);
console.log(`✅ Body profiles used: ${bodyProfileUsage.size}/16`);
console.log(`✅ Presentations: Masc=${presentationCounts.masculine}, Fem=${presentationCounts.feminine}, Andro=${presentationCounts.androgynous}`);
console.log(`✅ Height range: ${heightRange.min.toFixed(2)}m - ${heightRange.max.toFixed(2)}m`);
console.log(`✅ Unique mesh scales: ${meshScales.size}/16`);
console.log(`✅ Unique clothing fits: ${clothingFits.size}/16`);
console.log(`✅ Unique facial structures: ${facialStructures.size}/16`);

let deptIssues = 0;
for (const [dept, pres] of Object.entries(deptPresentations)) {
  if (pres.size < 2) {
    console.log(`⚠️  Department ${dept} has only ${pres.size} presentation(s): ${Array.from(pres).join(", ")}`);
    deptIssues++;
  }
}
if (deptIssues === 0) {
  console.log(`✅ All 12 departments have ≥2 body presentations`);
}

console.log("\n📊 Body Profile Distribution:");
for (const [bodyId, count] of [...bodyProfileUsage.entries()].sort((a, b) => b[1] - a[1])) {
  const body = BODY_PROFILES[bodyId];
  console.log(`  ${bodyId} (${body?.presentation || "?"}, ${body?.build || "?"}): ${count} employees`);
}

if (duplicates.length > 0) {
  console.log(`\n❌ DUPLICATES FOUND (${duplicates.length}):`);
  for (const dup of duplicates) console.log(`  ${dup}`);
  process.exit(1);
} else {
  console.log(`\n✅ NO DUPLICATES - All 120 employees have unique visual signatures!`);
}

const errors = [];
if (signatures.size !== 120) errors.push(`Expected 120 unique signatures, got ${signatures.size}`);
if (bodyProfileUsage.size < 14) errors.push(`Expected ≥14 body profiles, got ${bodyProfileUsage.size}`);
if (presentationCounts.masculine < 40 || presentationCounts.masculine > 60) errors.push(`Masc count ${presentationCounts.masculine} out of range`);
if (presentationCounts.feminine < 40 || presentationCounts.feminine > 60) errors.push(`Fem count ${presentationCounts.feminine} out of range`);
if (presentationCounts.androgynous < 10 || presentationCounts.androgynous > 14) errors.push(`Andro count ${presentationCounts.androgynous} out of range`);
if (heightRange.min > 1.60) errors.push(`Min height ${heightRange.min} > 1.60`);
if (heightRange.max < 1.85) errors.push(`Max height ${heightRange.max} < 1.85`);
if (meshScales.size < 14) errors.push(`Only ${meshScales.size} unique mesh scales`);
if (clothingFits.size < 14) errors.push(`Only ${clothingFits.size} unique clothing fits`);
if (facialStructures.size < 14) errors.push(`Only ${facialStructures.size} unique facial structures`);

if (errors.length > 0) {
  console.log(`\n❌ VALIDATION ERRORS:`);
  for (const err of errors) console.log(`  - ${err}`);
  process.exit(1);
}

console.log(`\n🎉 ALL VALIDATIONS PASSED - Character system is diverse and correct!`);