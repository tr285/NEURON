import assert from "node:assert/strict";
import {
  COLLAB_CHAIR_RADIUS,
  JOINT_CONSTRAINTS,
  SEATED_HIP_DROP_Y,
  WORKSTATION_CHAIR_OFFSET_Z,
  clampAngle,
  computeAnimationLodStride,
  computeFacialTargets,
  resolveRoleProfile,
  resolveTaskDrivenBehavior,
} from "./characterIntelligence.ts";

// 1. Role profile resolution
assert.equal(resolveRoleProfile({ name: "ORION", role: "Manager" }), "MANAGER");
assert.equal(resolveRoleProfile({ name: "NOVA", role: "Developer" }), "DEVELOPER");
assert.equal(resolveRoleProfile({ name: "SAGE", role: "Data Analyst" }), "DATA_ANALYST");
assert.equal(resolveRoleProfile({ name: "ATLAS", role: "Researcher" }), "RESEARCHER");
assert.equal(resolveRoleProfile({ name: "VAISHU", role: "UI Designer" }), "DESIGNER");
assert.equal(resolveRoleProfile({ name: "AEGIS", role: "Security Tester" }), "TESTER");

// 2. Chair alignment & joint constraints
assert.equal(WORKSTATION_CHAIR_OFFSET_Z, -0.78);
assert.equal(COLLAB_CHAIR_RADIUS, 1.95);
assert.ok(SEATED_HIP_DROP_Y < 0);
assert.equal(clampAngle(-5, JOINT_CONSTRAINTS.upLeg.minX, JOINT_CONSTRAINTS.upLeg.maxX), JOINT_CONSTRAINTS.upLeg.minX);
assert.equal(clampAngle(5, JOINT_CONSTRAINTS.leg.minX, JOINT_CONSTRAINTS.leg.maxX), JOINT_CONSTRAINTS.leg.maxX);

// 3. Task-driven scheduling & never marking completed from animation alone
const walkDec = resolveTaskDrivenBehavior({ name: "NOVA", role: "Developer", state: "Working" }, 3.0, false, 1.0);
assert.equal(walkDec.action, "walk");
assert.equal(walkDec.shouldSit, false);
assert.equal(walkDec.taskCompleted, false);

const runDec = resolveTaskDrivenBehavior({ name: "NOVA", role: "Developer", state: "Failed" }, 3.0, false, 1.0);
assert.equal(runDec.action, "run");

const workDec = resolveTaskDrivenBehavior({ name: "NOVA", role: "Developer", state: "Working" }, 0.05, false, 1.0);
assert.equal(workDec.action, "type");
assert.equal(workDec.expression, "concentrate");
assert.equal(workDec.shouldSit, true);
assert.equal(workDec.taskCompleted, false);

const failDec = resolveTaskDrivenBehavior({ name: "AEGIS", role: "Tester", state: "Failed" }, 0.05, false, 0.0);
assert.equal(failDec.expression, "confused");
assert.equal(failDec.taskCompleted, false);

const doneDec = resolveTaskDrivenBehavior({ name: "NOVA", role: "Developer", state: "Completed" }, 0.05, false, 0.0);
assert.equal(doneDec.action, "celebrate");
assert.equal(doneDec.expression, "smile");
assert.equal(doneDec.taskCompleted, true);

// 4. Facial intelligence (blinking, expressions, lip sync)
const speakFace = computeFacialTargets("speaking", 1.2, 0);
assert.ok(speakFace.jawOpen >= 0.04 && speakFace.jawOpen <= 0.45);
const blinkFace = computeFacialTargets("neutral", 3.72, 0);
assert.ok(blinkFace.eyeBlinkLeft > 0.5 && blinkFace.eyeBlinkRight > 0.5);

// 5. Animation LOD
assert.equal(computeAnimationLodStride(5, "ultra"), 1);
assert.equal(computeAnimationLodStride(14, "balanced"), 2);
assert.equal(computeAnimationLodStride(20, "low"), 4);

console.log("CHARACTER_INTELLIGENCE_TESTS_PASS: all assertions passed");
