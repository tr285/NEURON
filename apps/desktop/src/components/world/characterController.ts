import type { WorldAgent } from "../../lib/types";
import { CHARACTER_PROFILES } from "./characterProfiles.ts";
import type { FacialExpression } from "./characterIntelligence";

export type CharacterFSMState =
  | "IDLE"
  | "THINKING"
  | "WALKING"
  | "RUNNING"
  | "WORKING"
  | "TALKING"
  | "LISTENING"
  | "INTERACTING"
  | "FOLLOWING"
  | "WAITING"
  | "SLEEPING"
  | "ALERT"
  | "ERROR";

export type CharacterAnimationName =
  | "idle"
  | "walk"
  | "run"
  | "turn"
  | "look_around"
  | "look_at"
  | "sit"
  | "stand_up"
  | "talk"
  | "listen"
  | "point"
  | "gesture"
  | "react"
  | "work"
  | "interact"
  | "follow"
  | "celebrate"
  | "think"
  | "alert_error";

export interface Vec3Tuple {
  x: number;
  y: number;
  z: number;
}

export interface ActionResult {
  ok: boolean;
  reason?: string;
  state: CharacterFSMState;
  animation: CharacterAnimationName;
}

export interface CharacterRuntimeRecord {
  id: string;
  name: string;
  role: string;
  personality: string;
  currentTask: string | null;
  state: CharacterFSMState;
  position: Vec3Tuple;
  rotation: number;
  movementSpeed: number;
  targetPosition: Vec3Tuple;
  currentAnimation: CharacterAnimationName;
  availableActions: string[];
  interactionCapabilities: string[];
  memoryContext: string[];
  agentStatus: string;
  isPaused: boolean;
}

const VALID_ANIMATIONS = new Set<CharacterAnimationName>([
  "idle",
  "walk",
  "run",
  "turn",
  "look_around",
  "look_at",
  "sit",
  "stand_up",
  "talk",
  "listen",
  "point",
  "gesture",
  "react",
  "work",
  "interact",
  "follow",
  "celebrate",
  "think",
  "alert_error",
]);

const ALLOWED_TRANSITIONS: Record<CharacterFSMState, Set<CharacterFSMState>> = {
  IDLE: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "FOLLOWING", "WAITING", "SLEEPING", "ALERT", "ERROR"]),
  THINKING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "FOLLOWING", "WAITING", "ALERT", "ERROR"]),
  WALKING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "FOLLOWING", "WAITING", "ALERT", "ERROR"]),
  RUNNING: new Set(["IDLE", "WALKING", "RUNNING", "WORKING", "TALKING", "INTERACTING", "FOLLOWING", "ALERT", "ERROR"]),
  WORKING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "WAITING", "ALERT", "ERROR"]),
  TALKING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "WAITING", "ALERT", "ERROR"]),
  LISTENING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "WAITING", "ALERT", "ERROR"]),
  INTERACTING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "WAITING", "ALERT", "ERROR"]),
  FOLLOWING: new Set(["IDLE", "WALKING", "RUNNING", "FOLLOWING", "TALKING", "STOP" as never, "ALERT", "ERROR"]),
  WAITING: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "LISTENING", "INTERACTING", "WAITING", "ALERT", "ERROR"]),
  SLEEPING: new Set(["IDLE", "WALKING", "THINKING", "ALERT", "SLEEPING"]),
  ALERT: new Set(["IDLE", "THINKING", "WALKING", "RUNNING", "WORKING", "TALKING", "ALERT", "ERROR"]),
  ERROR: new Set(["IDLE", "THINKING", "WALKING", "ALERT", "ERROR"]),
};

const WORLD_BOUNDS = { minX: -31, maxX: 31, minZ: -30, maxZ: 31 };

/**
 * Validated Finite-State Machine and 13-action behaviour controller for a Living World character.
 * Guarantees backend truth, prevents invalid transitions, blocks duplicate task dispatch,
 * and stops infinite movement loops.
 */
export class CharacterBehaviourController {
  public readonly record: CharacterRuntimeRecord;
  public lookTarget: Vec3Tuple | null = null;
  public followTargetId: string | null = null;
  public interactionTargetId: string | null = null;
  public speechBubble: string | null = null;
  public speechExpiresAt = 0;
  public expression: FacialExpression = "neutral";
  public shouldSit = true;
  private lastBackendSyncSig = "";
  private overrideUntil = 0;
  private stuckDistance = Infinity;
  private stuckElapsed = 0;

  constructor(agent: WorldAgent, initialPos: Vec3Tuple) {
    const profile = CHARACTER_PROFILES[agent.name] ?? CHARACTER_PROFILES.ORION;
    this.record = {
      id: agent.id,
      name: agent.name,
      role: agent.role,
      personality: profile.personality,
      currentTask: agent.objective || null,
      state: "IDLE",
      position: { ...initialPos },
      rotation: Math.PI,
      movementSpeed: 0,
      targetPosition: { ...initialPos },
      currentAnimation: "sit",
      availableActions: [...profile.availableActions],
      interactionCapabilities: [...profile.interactionCapabilities],
      memoryContext: [],
      agentStatus: agent.state,
      isPaused: Boolean(agent.is_paused),
    };
  }

  private transition(nextState: CharacterFSMState, animation: CharacterAnimationName): ActionResult {
    const allowed = ALLOWED_TRANSITIONS[this.record.state];
    if (!allowed || !allowed.has(nextState)) {
      return {
        ok: false,
        reason: `Invalid state transition ${this.record.state} -> ${nextState}`,
        state: this.record.state,
        animation: this.record.currentAnimation,
      };
    }
    this.record.state = nextState;
    this.record.currentAnimation = animation;
    return { ok: true, state: nextState, animation };
  }

  public move_to(position: Vec3Tuple, fast = false): ActionResult {
    if (!Number.isFinite(position.x) || !Number.isFinite(position.z)) {
      return { ok: false, reason: "Invalid non-finite target position", state: this.record.state, animation: this.record.currentAnimation };
    }
    if (this.record.isPaused || this.record.state === "SLEEPING") {
      return { ok: false, reason: "Character is paused or sleeping", state: this.record.state, animation: this.record.currentAnimation };
    }
    const tx = Math.max(WORLD_BOUNDS.minX, Math.min(WORLD_BOUNDS.maxX, position.x));
    const tz = Math.max(WORLD_BOUNDS.minZ, Math.min(WORLD_BOUNDS.maxZ, position.z));
    this.record.targetPosition = { x: tx, y: position.y ?? 0, z: tz };
    this.followTargetId = null;
    this.shouldSit = false;
    this.stuckDistance = Infinity;
    this.stuckElapsed = 0;
    this.overrideUntil = Date.now() + 8000;
    this.record.movementSpeed = fast ? 4.4 : 2.9;
    return this.transition(fast ? "RUNNING" : "WALKING", fast ? "run" : "walk");
  }

  public look_at(target: Vec3Tuple): ActionResult {
    if (!Number.isFinite(target.x) || !Number.isFinite(target.z)) {
      return { ok: false, reason: "Invalid look_at target", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.lookTarget = { ...target };
    this.record.currentAnimation = "look_at";
    this.overrideUntil = Date.now() + 4000;
    return { ok: true, state: this.record.state, animation: "look_at" };
  }

  public follow(targetId: string): ActionResult {
    if (!targetId || targetId === this.record.id) {
      return { ok: false, reason: "Invalid follow target", state: this.record.state, animation: this.record.currentAnimation };
    }
    if (this.record.isPaused) {
      return { ok: false, reason: "Character is paused", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.followTargetId = targetId;
    this.shouldSit = false;
    this.overrideUntil = Date.now() + 12000;
    this.record.movementSpeed = 3.0;
    return this.transition("FOLLOWING", "follow");
  }

  public stop(): ActionResult {
    this.followTargetId = null;
    this.interactionTargetId = null;
    this.record.targetPosition = { ...this.record.position };
    this.record.movementSpeed = 0;
    this.shouldSit = false;
    this.overrideUntil = 0;
    return this.transition("IDLE", "idle");
  }

  public walk(): ActionResult {
    if (this.record.isPaused) {
      return { ok: false, reason: "Character is paused", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.shouldSit = false;
    this.record.movementSpeed = 2.9;
    return this.transition("WALKING", "walk");
  }

  public run(): ActionResult {
    if (this.record.isPaused) {
      return { ok: false, reason: "Character is paused", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.shouldSit = false;
    this.record.movementSpeed = 4.4;
    return this.transition("RUNNING", "run");
  }

  public interact(target: string): ActionResult {
    if (!target.trim()) {
      return { ok: false, reason: "Interaction target required", state: this.record.state, animation: this.record.currentAnimation };
    }
    if (this.record.isPaused) {
      return { ok: false, reason: "Character is paused", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.interactionTargetId = target.trim();
    this.overrideUntil = Date.now() + 6000;
    this.expression = "concentrate";
    return this.transition("INTERACTING", "interact");
  }

  public speak(message: string): ActionResult {
    if (!message.trim()) {
      return { ok: false, reason: "Empty message", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.speechBubble = message.trim().slice(0, 120);
    this.speechExpiresAt = Date.now() + 5000;
    this.expression = "speaking";
    this.overrideUntil = Date.now() + 5000;
    return this.transition("TALKING", "talk");
  }

  public listen(): ActionResult {
    this.expression = "neutral";
    this.overrideUntil = Date.now() + 5000;
    return this.transition("LISTENING", "listen");
  }

  public perform_task(task: string): ActionResult {
    const clean = task.trim();
    if (!clean) {
      return { ok: false, reason: "Task description cannot be empty", state: this.record.state, animation: this.record.currentAnimation };
    }
    if (this.record.isPaused) {
      return { ok: false, reason: "Character is paused", state: this.record.state, animation: this.record.currentAnimation };
    }
    if (this.record.state === "WORKING" && this.record.currentTask === clean) {
      return { ok: false, reason: "Duplicate task execution blocked", state: this.record.state, animation: this.record.currentAnimation };
    }
    this.record.currentTask = clean;
    this.shouldSit = true;
    this.expression = "concentrate";
    return this.transition("WORKING", "work");
  }

  public change_animation(animation: CharacterAnimationName): ActionResult {
    if (!VALID_ANIMATIONS.has(animation)) {
      return { ok: false, reason: `Unknown animation '${animation}'`, state: this.record.state, animation: this.record.currentAnimation };
    }
    this.record.currentAnimation = animation;
    this.overrideUntil = Date.now() + 4000;
    return { ok: true, state: this.record.state, animation };
  }

  public report_status(): CharacterRuntimeRecord {
    return {
      ...this.record,
      position: { ...this.record.position },
      targetPosition: { ...this.record.targetPosition },
      memoryContext: [...this.record.memoryContext],
    };
  }

  public react(event: string): ActionResult {
    const lower = event.toLowerCase();
    this.overrideUntil = Date.now() + 4500;
    if (lower.includes("error") || lower.includes("fail") || lower.includes("block")) {
      this.expression = "confused";
      return this.transition("ERROR", "alert_error");
    }
    if (lower.includes("alert") || lower.includes("warn") || lower.includes("security")) {
      this.expression = "surprised";
      return this.transition("ALERT", "alert_error");
    }
    if (lower.includes("complete") || lower.includes("success") || lower.includes("celebrate")) {
      this.expression = "smile";
      return this.transition("IDLE", "celebrate");
    }
    this.expression = "surprised";
    return this.transition("INTERACTING", "react");
  }

  /**
   * Step movement watchdog so unreachable targets cannot loop indefinitely.
   */
  public stepMovementWatchdog(distToGoal: number, deltaSec: number): boolean {
    if (distToGoal <= 0.18) {
      this.stuckElapsed = 0;
      this.stuckDistance = Infinity;
      return false;
    }
    if (distToGoal >= this.stuckDistance - 0.01) {
      this.stuckElapsed += deltaSec;
      if (this.stuckElapsed > 4.5) {
        this.record.targetPosition = { ...this.record.position };
        this.record.movementSpeed = 0;
        this.stuckElapsed = 0;
        if (this.record.state === "WALKING" || this.record.state === "RUNNING") {
          this.transition("IDLE", this.shouldSit ? "sit" : "idle");
        }
        return true;
      }
    } else {
      this.stuckDistance = distToGoal;
      this.stuckElapsed = 0;
    }
    return false;
  }

  /**
   * Synchronizes visual FSM truthfully from real backend WorldAgent state.
   * Never fakes WORKING animations when the backend state is Idle or Completed.
   */
  public syncFromBackend(
    agent: WorldAgent,
    stationTarget: Vec3Tuple,
    distToTarget: number,
    isCollab: boolean,
    nowMs = Date.now()
  ): void {
    this.record.agentStatus = agent.state;
    this.record.isPaused = Boolean(agent.is_paused);
    this.record.currentTask = agent.objective || (agent.state === "Idle" ? null : agent.status_message);

    if (agent.status_message && !this.record.memoryContext.includes(agent.status_message)) {
      this.record.memoryContext = [agent.status_message, ...this.record.memoryContext].slice(0, 6);
    }

    const sig = `${agent.state}|${agent.current_location_id}|${agent.current_task_id ?? ""}|${agent.is_paused ?? 0}|${agent.status_message}`;
    if (sig !== this.lastBackendSyncSig) {
      this.lastBackendSyncSig = sig;
      this.overrideUntil = 0;
      this.followTargetId = null;
      this.record.targetPosition = { ...stationTarget };
      if (agent.state === "Completed") {
        this.overrideUntil = nowMs + 4000;
        this.record.currentAnimation = "celebrate";
      }
    }

    if (nowMs < this.overrideUntil) {
      if (this.speechExpiresAt > 0 && nowMs > this.speechExpiresAt) {
        this.speechBubble = null;
      }
      return;
    }

    if (this.record.isPaused) {
      this.record.state = "WAITING";
      this.record.movementSpeed = 0;
      this.expression = "neutral";
      return;
    }

    if (distToTarget > 0.22) {
      const fast = agent.state === "Failed" || agent.state === "Communicating";
      this.shouldSit = false;
      this.record.movementSpeed = fast ? 4.4 : 2.9;
      this.record.state = fast ? "RUNNING" : "WALKING";
      this.record.currentAnimation = fast ? "run" : "walk";
      this.expression = "concentrate";
      return;
    }

    this.record.movementSpeed = 0;

    switch (agent.state) {
      case "Working":
        this.shouldSit = true;
        this.record.state = "WORKING";
        this.record.currentAnimation = agent.role.toLowerCase().includes("design") || agent.role.toLowerCase().includes("analyst")
          ? "interact"
          : "work";
        this.expression = "concentrate";
        break;
      case "Researching":
        this.shouldSit = true;
        this.record.state = "WORKING";
        this.record.currentAnimation = "interact";
        this.expression = "thinking";
        break;
      case "Reviewing":
        this.shouldSit = true;
        this.record.state = "INTERACTING";
        this.record.currentAnimation = "think";
        this.expression = "concentrate";
        break;
      case "Thinking":
        this.shouldSit = true;
        this.record.state = "THINKING";
        this.record.currentAnimation = "think";
        this.expression = "thinking";
        break;
      case "Communicating":
        this.shouldSit = isCollab;
        this.record.state = "TALKING";
        this.record.currentAnimation = isCollab ? "gesture" : "talk";
        this.expression = "speaking";
        break;
      case "Collaborating":
        this.shouldSit = true;
        this.record.state = "TALKING";
        this.record.currentAnimation = "talk";
        this.expression = "smile";
        break;
      case "Waiting":
        this.shouldSit = true;
        this.record.state = "WAITING";
        this.record.currentAnimation = "listen";
        this.expression = "thinking";
        break;
      case "Completed":
        this.shouldSit = true;
        this.record.state = "IDLE";
        this.record.currentAnimation = "sit";
        this.expression = "smile";
        break;
      case "Failed":
        this.shouldSit = true;
        this.record.state = "ERROR";
        this.record.currentAnimation = "alert_error";
        this.expression = "confused";
        break;
      default:
        // Honest Idle: never claim WORKING
        this.shouldSit = true;
        this.record.state = "IDLE";
        this.record.currentAnimation = "sit";
        this.expression = "neutral";
        break;
    }
  }
}
