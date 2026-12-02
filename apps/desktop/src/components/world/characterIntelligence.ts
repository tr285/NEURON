import type { WorldAgent } from "../../lib/types";

export type EmployeeRoleProfile =
  | "MANAGER"
  | "DEVELOPER"
  | "DATA_ANALYST"
  | "RESEARCHER"
  | "DESIGNER"
  | "TESTER";

export type EmployeeAction =
  | "walk"
  | "run"
  | "turn"
  | "approach_desk"
  | "sit"
  | "stand"
  | "type"
  | "use_mouse"
  | "read"
  | "think"
  | "write_notes"
  | "inspect_screen"
  | "discuss"
  | "point"
  | "present"
  | "collaborate"
  | "stretch"
  | "celebrate"
  | "rest";

export type FacialExpression =
  | "neutral"
  | "smile"
  | "concentrate"
  | "confused"
  | "thinking"
  | "surprised"
  | "speaking";

export interface FacialTargets {
  eyeBlinkLeft: number;
  eyeBlinkRight: number;
  browInnerUp: number;
  browDownLeft: number;
  browDownRight: number;
  mouthSmileLeft: number;
  mouthSmileRight: number;
  jawOpen: number;
  mouthFunnel: number;
  headPitch: number;
  headYaw: number;
}

export interface TaskBehaviorDecision {
  action: EmployeeAction;
  expression: FacialExpression;
  roleProfile: EmployeeRoleProfile;
  shouldSit: boolean;
  /** True only when backend state explicitly confirms completion — never inferred from animation end. */
  taskCompleted: boolean;
}

export interface JointConstraint {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
  minZ: number;
  maxZ: number;
}

export const WORKSTATION_CHAIR_OFFSET_Z = -0.78;
export const COLLAB_CHAIR_RADIUS = 1.95;
export const SEATED_HIP_DROP_Y = -0.33;

export const JOINT_CONSTRAINTS: Record<string, JointConstraint> = {
  neck: { minX: -0.45, maxX: 0.45, minY: -0.75, maxY: 0.75, minZ: -0.25, maxZ: 0.25 },
  spine: { minX: -0.35, maxX: 0.45, minY: -0.45, maxY: 0.45, minZ: -0.25, maxZ: 0.25 },
  upperArm: { minX: -1.4, maxX: 1.6, minY: -0.9, maxY: 0.9, minZ: -1.3, maxZ: 1.3 },
  foreArm: { minX: 0.0, maxX: 2.25, minY: -0.6, maxY: 0.6, minZ: -0.4, maxZ: 0.4 },
  wrist: { minX: -0.5, maxX: 0.5, minY: -0.35, maxY: 0.35, minZ: -0.4, maxZ: 0.4 },
  upLeg: { minX: -1.65, maxX: 0.65, minY: -0.5, maxY: 0.5, minZ: -0.5, maxZ: 0.5 },
  leg: { minX: 0.0, maxX: 2.1, minY: -0.15, maxY: 0.15, minZ: -0.15, maxZ: 0.15 },
  foot: { minX: -0.55, maxX: 0.55, minY: -0.25, maxY: 0.25, minZ: -0.25, maxZ: 0.25 },
};

export function clampAngle(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

export function resolveRoleProfile(agent: Pick<WorldAgent, "name" | "role">): EmployeeRoleProfile {
  const combined = `${agent.name} ${agent.role}`.toLowerCase();
  if (combined.includes("manager") || combined.includes("director") || combined.includes("orion") || combined.includes("tukaram")) {
    return "MANAGER";
  }
  if (combined.includes("test") || combined.includes("qa") || combined.includes("security") || combined.includes("aegis") || combined.includes("shrushti")) {
    return "TESTER";
  }
  if (combined.includes("design") || combined.includes("ux") || combined.includes("ui") || combined.includes("vaishu")) {
    return "DESIGNER";
  }
  if (combined.includes("analyst") || combined.includes("data") || combined.includes("sage")) {
    return "DATA_ANALYST";
  }
  if (combined.includes("research") || combined.includes("atlas") || combined.includes("harshal")) {
    return "RESEARCHER";
  }
  return "DEVELOPER";
}

export function resolveTaskDrivenBehavior(
  agent: Pick<WorldAgent, "name" | "role" | "state">,
  distanceToTarget: number,
  isCollab: boolean,
  elapsedTime: number
): TaskBehaviorDecision {
  const roleProfile = resolveRoleProfile(agent);

  if (distanceToTarget > 2.4) {
    return {
      action: agent.state === "Failed" || agent.state === "Communicating" ? "run" : "walk",
      expression: "concentrate",
      roleProfile,
      shouldSit: false,
      taskCompleted: false,
    };
  }
  if (distanceToTarget > 0.16) {
    return {
      action: distanceToTarget < 0.75 ? "approach_desk" : "walk",
      expression: "neutral",
      roleProfile,
      shouldSit: false,
      taskCompleted: false,
    };
  }

  const cycle = Math.floor(elapsedTime / 7) % 4;

  switch (agent.state) {
    case "Working": {
      if (roleProfile === "MANAGER") {
        const actions: EmployeeAction[] = ["inspect_screen", "write_notes", "use_mouse", "think"];
        return { action: actions[cycle], expression: "concentrate", roleProfile, shouldSit: true, taskCompleted: false };
      }
      if (roleProfile === "DATA_ANALYST") {
        const actions: EmployeeAction[] = ["inspect_screen", "use_mouse", "think", "type"];
        return { action: actions[cycle], expression: "thinking", roleProfile, shouldSit: true, taskCompleted: false };
      }
      if (roleProfile === "DESIGNER") {
        const actions: EmployeeAction[] = ["use_mouse", "inspect_screen", "think", "write_notes"];
        return { action: actions[cycle], expression: "concentrate", roleProfile, shouldSit: true, taskCompleted: false };
      }
      if (roleProfile === "TESTER") {
        const actions: EmployeeAction[] = ["inspect_screen", "type", "use_mouse", "think"];
        return { action: actions[cycle], expression: "concentrate", roleProfile, shouldSit: true, taskCompleted: false };
      }
      const devActions: EmployeeAction[] = ["type", "type", "use_mouse", "inspect_screen"];
      return { action: devActions[cycle], expression: "concentrate", roleProfile, shouldSit: true, taskCompleted: false };
    }
    case "Researching": {
      const actions: EmployeeAction[] = ["read", "write_notes", "think", "inspect_screen"];
      return { action: actions[cycle], expression: "thinking", roleProfile, shouldSit: true, taskCompleted: false };
    }
    case "Reviewing": {
      const actions: EmployeeAction[] = ["inspect_screen", "read", "think", "use_mouse"];
      return { action: actions[cycle], expression: "concentrate", roleProfile, shouldSit: true, taskCompleted: false };
    }
    case "Communicating": {
      const talkActions: EmployeeAction[] = isCollab ? ["present", "discuss", "point", "discuss"] : ["discuss", "point", "discuss", "think"];
      return { action: talkActions[cycle], expression: "speaking", roleProfile, shouldSit: isCollab, taskCompleted: false };
    }
    case "Collaborating": {
      const collabActions: EmployeeAction[] = ["collaborate", "discuss", "point", "write_notes"];
      return { action: collabActions[cycle], expression: "smile", roleProfile, shouldSit: true, taskCompleted: false };
    }
    case "Waiting":
      return { action: "think", expression: "thinking", roleProfile, shouldSit: true, taskCompleted: false };
    case "Completed":
      return {
        action: cycle === 0 ? "celebrate" : "rest",
        expression: "smile",
        roleProfile,
        shouldSit: true,
        taskCompleted: true,
      };
    case "Failed":
      return {
        action: cycle % 2 === 0 ? "inspect_screen" : "think",
        expression: "confused",
        roleProfile,
        shouldSit: true,
        taskCompleted: false,
      };
    default: {
      const idleActions: EmployeeAction[] = ["rest", "rest", "stretch", "rest"];
      return { action: idleActions[cycle], expression: "neutral", roleProfile, shouldSit: true, taskCompleted: false };
    }
  }
}

export function computeFacialTargets(
  expression: FacialExpression,
  elapsedTime: number,
  seedOffset: number
): FacialTargets {
  // Natural periodic eye blink every ~3.8s
  const blinkPhase = (elapsedTime + seedOffset * 0.7) % 3.8;
  const blink = blinkPhase > 3.64 ? Math.sin(((blinkPhase - 3.64) / 0.16) * Math.PI) : 0;

  let browInnerUp = 0;
  let browDownLeft = 0;
  let browDownRight = 0;
  let mouthSmileLeft = 0.08;
  let mouthSmileRight = 0.08;
  let jawOpen = 0;
  let mouthFunnel = 0;
  let headPitch = Math.sin(elapsedTime * 0.9 + seedOffset) * 0.03;
  let headYaw = Math.sin(elapsedTime * 0.55 + seedOffset * 1.3) * 0.05;

  switch (expression) {
    case "smile":
      mouthSmileLeft = 0.58;
      mouthSmileRight = 0.58;
      browInnerUp = 0.12;
      break;
    case "concentrate":
      browDownLeft = 0.35;
      browDownRight = 0.35;
      mouthSmileLeft = 0.02;
      mouthSmileRight = 0.02;
      headPitch = 0.06 + Math.sin(elapsedTime * 1.1) * 0.02;
      break;
    case "confused":
      browInnerUp = 0.55;
      browDownLeft = 0.25;
      mouthFunnel = 0.18;
      mouthSmileLeft = 0;
      mouthSmileRight = 0;
      headYaw = Math.sin(elapsedTime * 2.1) * 0.09;
      break;
    case "thinking":
      browInnerUp = 0.28;
      headPitch = -0.05 + Math.sin(elapsedTime * 0.8) * 0.03;
      headYaw = 0.12 + Math.sin(elapsedTime * 0.6) * 0.05;
      break;
    case "surprised":
      browInnerUp = 0.75;
      jawOpen = 0.35;
      mouthFunnel = 0.25;
      break;
    case "speaking": {
      const syll = Math.max(0, Math.sin(elapsedTime * 10.5 + seedOffset) * 0.5 + Math.sin(elapsedTime * 6.2) * 0.35);
      jawOpen = clampAngle(syll * 0.42, 0.04, 0.45);
      mouthFunnel = clampAngle(Math.abs(Math.cos(elapsedTime * 7.5)) * 0.22, 0, 0.28);
      mouthSmileLeft = 0.24;
      mouthSmileRight = 0.24;
      browInnerUp = 0.15 + syll * 0.12;
      break;
    }
    default:
      break;
  }

  return {
    eyeBlinkLeft: clampAngle(blink, 0, 1),
    eyeBlinkRight: clampAngle(blink, 0, 1),
    browInnerUp,
    browDownLeft,
    browDownRight,
    mouthSmileLeft,
    mouthSmileRight,
    jawOpen,
    mouthFunnel,
    headPitch: clampAngle(headPitch, -0.35, 0.35),
    headYaw: clampAngle(headYaw, -0.5, 0.5),
  };
}

export function computeAnimationLodStride(
  distanceToCamera: number,
  quality: "low" | "balanced" | "ultra"
): number {
  if (quality === "low") {
    return distanceToCamera > 12 ? 4 : 2;
  }
  if (quality === "balanced") {
    if (distanceToCamera > 18) return 4;
    if (distanceToCamera > 10) return 2;
    return 1;
  }
  return distanceToCamera > 22 ? 2 : 1;
}
