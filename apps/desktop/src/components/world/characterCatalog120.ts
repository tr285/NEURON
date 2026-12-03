import {
  CHARACTER_PROFILES,
  type CharacterArchetype,
  type CharacterProfile,
  type HairStyleVariant,
} from "./characterProfiles";

/**
 * 120-Employee Deterministic Character Asset & Appearance Pipeline.
 *
 * Asset-pipeline note:
 * Base humanoid skeletal rigs are drawn from 8 verified GLB meshes in
 * `/models/agents/` and `/models/employees/` (`readyplayer.me.glb`, `Michelle.glb`,
 * `tukaram.glb`, `yash.glb`, `vaishu.glb`, `shrushti.glb`, `harshal.glb`, `Soldier.glb`),
 * and each of the 120 TITAN X employees receives a unique combination of base rig,
 * height, non-uniform body proportions, skin tone, sculpted hairstyle, hair color,
 * department-authentic clothing palette, footwear, and accessories.
 */

const BASE_MODELS = [
  "/models/agents/readyplayer.me.glb",
  "/models/employees/tukaram.glb",
  "/models/employees/vaishu.glb",
  "/models/employees/yash.glb",
  "/models/employees/shrushti.glb",
  "/models/agents/Michelle.glb",
  "/models/employees/harshal.glb",
] as const;

const SKIN_TONES = [
  "#f1c9b0",
  "#e6b89c",
  "#dfb496",
  "#d5a07d",
  "#c88f6c",
  "#b77b56",
  "#a06441",
  "#875034",
  "#6e3d26",
  "#f4d2be",
  "#d8a686",
  "#be8563",
] as const;

const HAIR_COLORS = [
  "#14151a",
  "#1b1d24",
  "#2c1e16",
  "#3b2618",
  "#4a251d",
  "#5c3a21",
  "#7a5430",
  "#9a7b4f",
  "#4b5563",
  "#27272a",
] as const;

const HAIR_STYLES: HairStyleVariant[] = [
  "slick_back",
  "short_part",
  "swept_wave",
  "textured_crop",
  "bob",
  "high_bun",
  "ponytail",
  "curly_crop",
  "side_sweep",
  "trimmed_fade",
];

const ACCESSORIES: CharacterProfile["accessory"][] = [
  "earpiece",
  "titanium_glasses",
  "ar_glasses",
  "round_glasses",
  "sunglasses",
  "lanyard",
  "watch",
  "security_rig",
];

interface DeptVisualTheme {
  archetype: CharacterArchetype;
  label: string;
  tops: string[];
  bottoms: string[];
  accents: string[];
  preferredAccessories: CharacterProfile["accessory"][];
}

const DEPT_THEMES: Record<string, DeptVisualTheme> = {
  "dept-executive": {
    archetype: "executive",
    label: "Executive Leadership",
    tops: ["#0f172a", "#1e293b", "#172554", "#27272a", "#312e81"],
    bottoms: ["#090d16", "#111827", "#1e293b"],
    accents: ["#fbbf24", "#f59e0b", "#38bdf8"],
    preferredAccessories: ["earpiece", "watch", "titanium_glasses"],
  },
  "dept-engineering": {
    archetype: "developer",
    label: "Engineering",
    tops: ["#1e293b", "#1f2937", "#0f3d3e", "#1e3a5f", "#27272a"],
    bottoms: ["#111827", "#1e293b", "#0f172a"],
    accents: ["#34d399", "#22d3ee", "#38bdf8"],
    preferredAccessories: ["ar_glasses", "watch", "lanyard", "titanium_glasses"],
  },
  "dept-ai-research": {
    archetype: "research_agent",
    label: "AI Research & Development",
    tops: ["#e2e8f0", "#cbd5e1", "#1e293b", "#334155", "#475569"],
    bottoms: ["#1e293b", "#0f172a", "#27272a"],
    accents: ["#38bdf8", "#818cf8", "#22d3ee"],
    preferredAccessories: ["round_glasses", "titanium_glasses", "ar_glasses"],
  },
  "dept-data": {
    archetype: "analyst",
    label: "Data Engineering",
    tops: ["#1e1b4b", "#312e81", "#1e293b", "#334155", "#0f172a"],
    bottoms: ["#0f172a", "#111827", "#1e293b"],
    accents: ["#a78bfa", "#38bdf8", "#c084fc"],
    preferredAccessories: ["titanium_glasses", "watch", "lanyard"],
  },
  "dept-product-design": {
    archetype: "creative_agent",
    label: "Product & Design",
    tops: ["#4c1d95", "#581c87", "#831843", "#1e293b", "#3f3f46"],
    bottoms: ["#18181b", "#1e1b4b", "#0f172a"],
    accents: ["#f472b6", "#c084fc", "#fb7185"],
    preferredAccessories: ["round_glasses", "ar_glasses", "watch"],
  },
  "dept-security": {
    archetype: "security_monitor",
    label: "Cybersecurity",
    tops: ["#090d16", "#111827", "#18181b", "#1c1917", "#1e293b"],
    bottoms: ["#05070b", "#0f172a", "#18181b"],
    accents: ["#fbbf24", "#f59e0b", "#ef4444"],
    preferredAccessories: ["security_rig", "sunglasses", "earpiece"],
  },
  "dept-qa": {
    archetype: "coding_specialist",
    label: "Quality Assurance",
    tops: ["#134e4a", "#115e59", "#1e293b", "#334155", "#0f172a"],
    bottoms: ["#0f172a", "#111827", "#1f2937"],
    accents: ["#2dd4bf", "#34d399", "#38bdf8"],
    preferredAccessories: ["lanyard", "watch", "titanium_glasses"],
  },
  "dept-operations": {
    archetype: "operations",
    label: "Operations",
    tops: ["#1e3a8a", "#1e40af", "#1e293b", "#0f172a", "#334155"],
    bottoms: ["#0f172a", "#111827", "#1e293b"],
    accents: ["#60a5fa", "#38bdf8", "#fbbf24"],
    preferredAccessories: ["earpiece", "watch", "lanyard"],
  },
  "dept-marketing": {
    archetype: "creative_agent",
    label: "Marketing",
    tops: ["#881337", "#9f1239", "#312e81", "#1e293b", "#3b0764"],
    bottoms: ["#18181b", "#0f172a", "#1e293b"],
    accents: ["#fb7185", "#f472b6", "#fbbf24"],
    preferredAccessories: ["watch", "round_glasses", "lanyard"],
  },
  "dept-sales": {
    archetype: "executive",
    label: "Sales & Business",
    tops: ["#1e293b", "#7c2d12", "#0f172a", "#172554", "#27272a"],
    bottoms: ["#090d16", "#111827", "#1e293b"],
    accents: ["#f97316", "#fbbf24", "#38bdf8"],
    preferredAccessories: ["watch", "earpiece", "titanium_glasses"],
  },
  "dept-finance": {
    archetype: "analyst",
    label: "Finance & Administration",
    tops: ["#172554", "#1e3a8a", "#1e293b", "#334155", "#0f172a"],
    bottoms: ["#090d16", "#111827", "#1e293b"],
    accents: ["#3b82f6", "#60a5fa", "#cbd5e1"],
    preferredAccessories: ["titanium_glasses", "watch", "lanyard"],
  },
  "dept-hr-support": {
    archetype: "recruiter",
    label: "HR & Customer Support",
    tops: ["#164e63", "#155e75", "#1e293b", "#334155", "#312e81"],
    bottoms: ["#0f172a", "#111827", "#1e293b"],
    accents: ["#22d3ee", "#38bdf8", "#34d399"],
    preferredAccessories: ["earpiece", "lanyard", "round_glasses"],
  },
};

function parseEmpNumber(agentId: string): number | null {
  const m = /titan-emp-(\d{3})$/.exec(agentId);
  if (!m) return null;
  const n = Number(m[1]);
  return Number.isFinite(n) && n >= 1 && n <= 120 ? n : null;
}

function getDeptByEmpNumber(n: number): string {
  const deptIds = [
    "dept-executive",
    "dept-engineering",
    "dept-ai-research",
    "dept-data",
    "dept-product-design",
    "dept-security",
    "dept-qa",
    "dept-operations",
    "dept-marketing",
    "dept-sales",
    "dept-finance",
    "dept-hr-support",
  ];
  const idx = Math.floor((n - 1) / 10);
  return deptIds[idx] ?? "dept-engineering";
}

const CORE_EXECUTIVE_OVERRIDES: Record<number, Partial<CharacterProfile>> = {
  1: {
    // CEO — flagship executive presence
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.85,
    proportionScale: [1.04, 1.0, 1.03],
    topColor: "#0b1120",
    bottomColor: "#05070b",
    footwearColor: "#090d16",
    accentColor: "#fbbf24",
    skinTint: "#dfb496",
    hairColor: "#1b1d24",
    hairStyle: "slick_back",
    showBeard: true,
    accessory: "earpiece",
  },
  2: {
    // CTO
    modelPath: "/models/employees/tukaram.glb",
    targetHeight: 1.81,
    proportionScale: [1.01, 1.0, 1.0],
    topColor: "#172554",
    bottomColor: "#0f172a",
    accentColor: "#38bdf8",
    hairStyle: "short_part",
    accessory: "titanium_glasses",
  },
  3: {
    // COO
    modelPath: "/models/employees/vaishu.glb",
    targetHeight: 1.74,
    proportionScale: [0.95, 1.0, 0.95],
    topColor: "#1e293b",
    bottomColor: "#090d16",
    accentColor: "#f59e0b",
    hairStyle: "high_bun",
    accessory: "watch",
  },
  4: {
    // CFO
    modelPath: "/models/employees/yash.glb",
    targetHeight: 1.79,
    proportionScale: [1.0, 1.0, 0.99],
    topColor: "#111827",
    bottomColor: "#090d16",
    accentColor: "#60a5fa",
    hairStyle: "swept_wave",
    accessory: "titanium_glasses",
  },
  5: {
    // CIO
    modelPath: "/models/employees/shrushti.glb",
    targetHeight: 1.72,
    proportionScale: [0.94, 1.0, 0.94],
    topColor: "#312e81",
    bottomColor: "#0f172a",
    accentColor: "#a78bfa",
    hairStyle: "bob",
    accessory: "ar_glasses",
  },
  6: {
    // CSO
    modelPath: "/models/employees/harshal.glb",
    targetHeight: 1.84,
    proportionScale: [1.06, 1.0, 1.05],
    headScale: [1.04, 1.01, 1.02],
    clothingSilhouette: "ops_vest",
    topColor: "#090d16",
    bottomColor: "#05070b",
    accentColor: "#fbbf24",
    hairStyle: "trimmed_fade",
    facialHairStyle: "goatee",
    accessory: "sunglasses",
  },
  7: {
    // CPO
    modelPath: "/models/agents/Michelle.glb",
    targetHeight: 1.73,
    proportionScale: [0.95, 1.0, 0.94],
    topColor: "#4c1d95",
    bottomColor: "#18181b",
    accentColor: "#f472b6",
    hairStyle: "side_sweep",
    accessory: "round_glasses",
  },
  8: {
    // CMO
    modelPath: "/models/employees/harshal.glb",
    targetHeight: 1.80,
    proportionScale: [1.02, 1.0, 1.0],
    topColor: "#881337",
    bottomColor: "#18181b",
    accentColor: "#fb7185",
    hairStyle: "textured_crop",
    accessory: "watch",
  },
  9: {
    // CRO
    modelPath: "/models/agents/readyplayer.me.glb",
    targetHeight: 1.77,
    proportionScale: [0.98, 1.0, 0.97],
    topColor: "#334155",
    bottomColor: "#0f172a",
    accentColor: "#22d3ee",
    hairStyle: "ponytail",
    accessory: "round_glasses",
  },
  10: {
    // Executive Strategy Analyst
    modelPath: "/models/employees/tukaram.glb",
    targetHeight: 1.76,
    proportionScale: [0.97, 1.0, 0.96],
    topColor: "#1e293b",
    bottomColor: "#111827",
    accentColor: "#34d399",
    hairStyle: "curly_crop",
    accessory: "lanyard",
  },
};

const CACHE_120 = new Map<string, CharacterProfile>();

export function buildTitanEmployeeProfile(empNumber: number, roleName?: string): CharacterProfile {
  const deptId = getDeptByEmpNumber(empNumber);
  const theme = DEPT_THEMES[deptId] ?? DEPT_THEMES["dept-engineering"];
  const idx = empNumber - 1;

  // Prime-stepped permutations ensure no two of the 120 employees share identical visual config
  const modelPath = BASE_MODELS[(idx * 3 + Math.floor(idx / 10)) % BASE_MODELS.length];
  const skinTint = SKIN_TONES[(idx * 5 + 2) % SKIN_TONES.length];
  const hairColor = HAIR_COLORS[(idx * 7 + 1) % HAIR_COLORS.length];
  const hairStyle = HAIR_STYLES[(idx * 3 + (idx % 5)) % HAIR_STYLES.length];
  const topColor = theme.tops[(idx * 2 + Math.floor(idx / 3)) % theme.tops.length];
  const bottomColor = theme.bottoms[idx % theme.bottoms.length];
  const accentColor = theme.accents[idx % theme.accents.length];
  const accessory =
    idx % 4 === 0
      ? ACCESSORIES[(idx * 3) % ACCESSORIES.length]
      : theme.preferredAccessories[idx % theme.preferredAccessories.length];

  const heightJitter = ((idx * 17) % 23) * 0.01; // 1.65m .. 1.87m
  const targetHeight = Number((1.65 + heightJitter).toFixed(2));
  const widthScale = Number((0.92 + ((idx * 11) % 15) * 0.01).toFixed(2));
  const depthScale = Number((0.93 + ((idx * 7) % 13) * 0.01).toFixed(2));
  const headW = Number((0.94 + ((idx * 5) % 13) * 0.01).toFixed(2));
  const headH = Number((0.95 + ((idx * 3) % 11) * 0.01).toFixed(2));
  const headD = Number((0.95 + ((idx * 7) % 11) * 0.01).toFixed(2));

  const silhouetteByDept: Record<string, CharacterProfile["clothingSilhouette"]> = {
    "dept-executive": "executive_suit",
    "dept-ai-research": "lab_coat",
    "dept-security": "ops_vest",
    "dept-operations": "ops_vest",
    "dept-product-design": "cardigan",
    "dept-marketing": "blazer",
    "dept-sales": "executive_suit",
    "dept-finance": "blazer",
  };
  const clothingSilhouette = silhouetteByDept[deptId] ?? (idx % 2 === 0 ? "blazer" : "standard");
  const facialHairStyle: CharacterProfile["facialHairStyle"] =
    hairStyle === "bob" || hairStyle === "high_bun" || hairStyle === "ponytail"
      ? "none"
      : empNumber % 5 === 1
      ? "full_beard"
      : empNumber % 5 === 3
      ? "goatee"
      : "none";

  const base: CharacterProfile = {
    archetype: theme.archetype,
    archetypeLabel: roleName || theme.label,
    personality: `${theme.label} specialist #${empNumber} with dedicated department workstation and memory.`,
    modelPath,
    targetHeight,
    proportionScale: [widthScale, 1.0, depthScale],
    headScale: [headW, headH, headD],
    clothingSilhouette,
    facialHairStyle,
    topColor,
    bottomColor,
    footwearColor: idx % 2 === 0 ? "#090d16" : "#1f2937",
    accentColor,
    skinTint,
    hairColor,
    hairStyle,
    showBeard: facialHairStyle !== "none",
    showHeadwear: false,
    preserveNativeTextures: false,
    accessory,
    availableActions: [
      "move_to",
      "look_at",
      "stop",
      "walk",
      "run",
      "interact",
      "speak",
      "listen",
      "perform_task",
      "report_status",
    ],
    interactionCapabilities: ["inspect_workstation", "view_profile", "observe_agent"],
  };

  const override = CORE_EXECUTIVE_OVERRIDES[empNumber];
  return override ? { ...base, ...override } : base;
}

export function resolveCharacterProfile(
  agentId: string,
  agentName: string,
  roleName?: string
): CharacterProfile {
  const empNum = parseEmpNumber(agentId);
  if (empNum !== null) {
    const key = `${empNum}:${roleName ?? ""}`;
    let cached = CACHE_120.get(key);
    if (!cached) {
      cached = buildTitanEmployeeProfile(empNum, roleName);
      CACHE_120.set(key, cached);
    }
    return cached;
  }
  return CHARACTER_PROFILES[agentName] ?? CHARACTER_PROFILES.ORION;
}
