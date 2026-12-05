export type CharacterArchetype =
  | "main_assistant"
  | "research_agent"
  | "coding_specialist"
  | "creative_agent"
  | "knowledge_specialist"
  | "security_monitor"
  | "executive"
  | "operations"
  | "developer"
  | "analyst"
  | "recruiter";

export type HairStyleVariant =
  | "short_part"
  | "swept_wave"
  | "textured_crop"
  | "slick_back"
  | "bob"
  | "high_bun"
  | "ponytail"
  | "curly_crop"
  | "side_sweep"
  | "trimmed_fade"
  | "none";

export interface CharacterProfile {
  archetype: CharacterArchetype;
  archetypeLabel: string;
  personality: string;
  modelPath: string;
  targetHeight: number;
  /** Non-uniform [widthX, heightY, depthZ] variation for unique human silhouettes. 
   * Derived from BodyProfile.meshScale for anatomical accuracy. */
  proportionScale: [number, number, number];
  /** Subtle skull/jaw/cheekbone variation applied to Head bone. */
  headScale?: [number, number, number];
  bodyProfileId?: string;
  bodyPresentation?: "masculine" | "feminine" | "androgynous";
  clothingSilhouette?: "executive_suit" | "blazer" | "lab_coat" | "ops_vest" | "cardigan" | "standard";
  facialHairStyle?: "none" | "goatee" | "full_beard";
  topColor: string;
  bottomColor: string;
  footwearColor: string;
  accentColor: string;
  skinTint?: string;
  hairColor: string;
  hairStyle: HairStyleVariant;
  showBeard: boolean;
  showHeadwear: boolean;
  preserveNativeTextures?: boolean;
  accessory:
    | "earpiece"
    | "titanium_glasses"
    | "ar_glasses"
    | "round_glasses"
    | "sunglasses"
    | "lanyard"
    | "watch"
    | "security_rig";
  availableActions: string[];
  interactionCapabilities: string[];
  /** Clothing fit adjustments derived from BodyProfile for procedural garment adaptation. */
  clothingFit?: import("./bodyProfiles").ClothingFitAdjustment;
  /** Facial structure profile derived from BodyProfile. */
  facialStructure?: import("./bodyProfiles").FacialStructureProfile;
}

export const CHARACTER_PROFILES: Record<string, CharacterProfile> = {
  ORION: {
    archetype: "main_assistant",
    archetypeLabel: "Main AI Coordinator",
    personality: "Decisive, structured orchestrator focused on clarity and execution.",
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.82,
    proportionScale: [1.03, 1.0, 1.02],
    topColor: "#14243b",
    bottomColor: "#0e1726",
    footwearColor: "#111827",
    accentColor: "#22d3ee",
    skinTint: "#dfb496",
    hairColor: "#1b1d24",
    hairStyle: "slick_back",
    showBeard: false,
    showHeadwear: false,
    accessory: "earpiece",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["coordinate_team", "dispatch_task", "host_briefing", "inspect_core"],
  },
  ATLAS: {
    archetype: "research_agent",
    archetypeLabel: "Autonomous Research Agent",
    personality: "Inquisitive investigator who cites primary files and documentation.",
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.77,
    proportionScale: [0.97, 1.0, 0.96],
    topColor: "#cbd5e1",
    bottomColor: "#1e293b",
    footwearColor: "#1f2937",
    accentColor: "#38bdf8",
    skinTint: "#e2b89b",
    hairColor: "#3b2618",
    hairStyle: "short_part",
    showBeard: true,
    showHeadwear: false,
    accessory: "titanium_glasses",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["search_repository", "read_docs", "present_findings"],
  },
  NOVA: {
    archetype: "coding_specialist",
    archetypeLabel: "Technical Coding Specialist",
    personality: "Pragmatic systems engineer focused on AST analysis and clean builds.",
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.76,
    proportionScale: [0.99, 1.0, 0.98],
    topColor: "#1e242b",
    bottomColor: "#111827",
    footwearColor: "#0f172a",
    accentColor: "#34d399",
    skinTint: "#c88f6c",
    hairColor: "#14151a",
    hairStyle: "textured_crop",
    showBeard: false,
    showHeadwear: false,
    accessory: "ar_glasses",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["analyze_code", "inspect_workstation", "run_verification"],
  },
  ECHO: {
    archetype: "creative_agent",
    archetypeLabel: "Creative Synthesis Agent",
    personality: "Expressive synthesizer connecting architectural patterns and design.",
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.72,
    proportionScale: [0.94, 1.0, 0.94],
    topColor: "#3d2252",
    bottomColor: "#1b162b",
    footwearColor: "#14121d",
    accentColor: "#a78bfa",
    skinTint: "#ecc1a4",
    hairColor: "#4a251d",
    hairStyle: "bob",
    showBeard: false,
    showHeadwear: false,
    accessory: "round_glasses",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["synthesize_brief", "present_report", "collaborate"],
  },
  SAGE: {
    archetype: "knowledge_specialist",
    archetypeLabel: "Knowledge & Memory Specialist",
    personality: "Methodical archivist guarding provenance and long-term context.",
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.78,
    proportionScale: [1.01, 1.0, 1.0],
    topColor: "#4a2033",
    bottomColor: "#1f1924",
    footwearColor: "#17131a",
    accentColor: "#f472b6",
    skinTint: "#d7a98c",
    hairColor: "#474c57",
    hairStyle: "short_part",
    showBeard: true,
    showHeadwear: false,
    accessory: "round_glasses",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["query_memory", "audit_staleness", "archive_finding"],
  },
  AEGIS: {
    archetype: "security_monitor",
    archetypeLabel: "Security & Monitoring Agent",
    personality: "Vigilant guardian validating permissions, security rules, and evidence.",
    modelPath: "/models/agents/Soldier.glb",
    targetHeight: 1.83,
    proportionScale: [1.02, 1.0, 1.02],
    topColor: "#242b35",
    bottomColor: "#111827",
    footwearColor: "#0a0d14",
    accentColor: "#fbbf24",
    hairColor: "#111827",
    hairStyle: "none",
    showBeard: false,
    showHeadwear: true,
    accessory: "security_rig",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["audit_security", "verify_evidence", "raise_alert"],
  },
  TUKARAM: {
    archetype: "executive",
    archetypeLabel: "Founder & Executive Director",
    personality: "Hands-on technical founder driving architectural excellence and safety.",
    modelPath: "/models/employees/tukaram.glb",
    targetHeight: 1.79,
    proportionScale: [1.02, 1.0, 1.01],
    topColor: "#e2e8f0",
    bottomColor: "#1e293b",
    footwearColor: "#111827",
    accentColor: "#f59e0b",
    skinTint: "#a66b46",
    hairColor: "#17181c",
    hairStyle: "short_part",
    showBeard: true,
    showHeadwear: false,
    accessory: "lanyard",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["executive_review", "approve_action", "call_meeting"],
  },
  YASH: {
    archetype: "operations",
    archetypeLabel: "Operations Manager",
    personality: "Structured coordinator keeping sprint timelines and approvals on track.",
    modelPath: "/models/employees/yash.glb",
    targetHeight: 1.78,
    proportionScale: [0.99, 1.0, 0.99],
    topColor: "#3b4252",
    bottomColor: "#1b2230",
    footwearColor: "#111827",
    accentColor: "#60a5fa",
    skinTint: "#c68c64",
    hairColor: "#1a1b20",
    hairStyle: "swept_wave",
    showBeard: true,
    showHeadwear: false,
    accessory: "sunglasses",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["track_operations", "assign_workflow", "compile_report"],
  },
  VAISHU: {
    archetype: "developer",
    archetypeLabel: "Software Engineer",
    personality: "Detail-oriented full-stack engineer iterating on UI and test coverage.",
    modelPath: "/models/employees/vaishu.glb",
    targetHeight: 1.66,
    proportionScale: [0.96, 1.0, 0.96],
    topColor: "#f5efe6",
    bottomColor: "#1d4ed8",
    footwearColor: "#e7e5e4",
    accentColor: "#34d399",
    skinTint: "#b87a56",
    hairColor: "#18181b",
    hairStyle: "none",
    showBeard: false,
    showHeadwear: false,
    preserveNativeTextures: true,
    accessory: "earpiece",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["write_code", "run_tests", "pair_debug"],
  },
  SHRUSHTI: {
    archetype: "analyst",
    archetypeLabel: "Data & Business Analyst",
    personality: "Analytical thinker transforming project telemetry into clear insights.",
    modelPath: "/models/employees/shrushti.glb",
    targetHeight: 1.65,
    proportionScale: [1.01, 1.0, 0.99],
    topColor: "#e2e8f0",
    bottomColor: "#111827",
    footwearColor: "#1f2937",
    accentColor: "#f43f5e",
    skinTint: "#c68c64",
    hairColor: "#1f1a18",
    hairStyle: "none",
    showBeard: false,
    showHeadwear: false,
    preserveNativeTextures: true,
    accessory: "titanium_glasses",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["inspect_metrics", "generate_analytics", "present_charts"],
  },
  HARSHAL: {
    archetype: "recruiter",
    archetypeLabel: "Talent & Team Specialist",
    personality: "Organizes capability matching and onboarding readiness across the org.",
    modelPath: "/models/employees/harshal.glb",
    targetHeight: 1.76,
    proportionScale: [1.0, 1.0, 0.98],
    topColor: "#dbeafe",
    bottomColor: "#1e3a5f",
    footwearColor: "#374151",
    accentColor: "#38bdf8",
    skinTint: "#b97d56",
    hairColor: "#141519",
    hairStyle: "swept_wave",
    showBeard: false,
    showHeadwear: false,
    preserveNativeTextures: true,
    accessory: "watch",
    availableActions: [
      "move_to",
      "look_at",
      "follow",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "change_animation",
      "report_status",
      "react",
    ],
    interactionCapabilities: ["schedule_interview", "review_candidates", "collaborate"],
  },
};
