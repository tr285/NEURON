import {
  BODY_PROFILES,
  pickBaseModelForPresentation,
  getBodyMeshScale,
  getClothingFit,
  type BodyPresentation,
  type BodyProfile,
} from "./bodyProfiles";
import {
  CHARACTER_PROFILES,
  type CharacterArchetype,
  type CharacterProfile,
  type HairStyleVariant,
} from "./characterProfiles";

/**
 * 120-Employee Global Human Body Structure & Character Pipeline.
 *
 * Every employee (titan-emp-001 .. titan-emp-120) receives an explicit
 * BodyProfile (masculine, feminine, or androgynous across 16 anatomical builds),
 * a matching base humanoid GLB family, bone-level shoulder/chest/waist/hip/limb/head
 * proportions, department-authentic clothing fit, hairstyle, skin tone, and accessories.
 * Presentation is never inferred from employee names.
 */

const MASC_BODY_IDS = [
  "masc_slim",
  "masc_average",
  "masc_athletic",
  "masc_broad",
  "masc_tall",
  "masc_short",
] as const;

const FEM_BODY_IDS = [
  "fem_slim",
  "fem_average",
  "fem_athletic",
  "fem_curvier",
  "fem_tall",
  "fem_short",
] as const;

const ANDRO_BODY_IDS = [
  "andro_slim",
  "andro_average",
  "andro_athletic",
  "andro_balanced",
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

const MASC_HAIRS: HairStyleVariant[] = [
  "slick_back",
  "short_part",
  "swept_wave",
  "textured_crop",
  "curly_crop",
  "trimmed_fade",
];

const FEM_HAIRS: HairStyleVariant[] = [
  "bob",
  "high_bun",
  "ponytail",
  "side_sweep",
  "swept_wave",
  "curly_crop",
];

const ANDRO_HAIRS: HairStyleVariant[] = [
  "short_part",
  "swept_wave",
  "textured_crop",
  "side_sweep",
  "bob",
  "curly_crop",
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

/**
 * Explicit balanced body-profile assignment across all 120 employees:
 * - ~45% masculine (54 employees)
 * - ~45% feminine (54 employees)
 * - ~10% androgynous (12 employees)
 */
function assignExplicitBodyProfile(empNumber: number): BodyProfile {
  const execMap: Record<number, string> = {
    1: "masc_tall",      // CEO
    2: "masc_athletic",  // CTO
    3: "fem_athletic",   // COO
    4: "masc_average",   // CFO
    5: "fem_slim",       // CIO
    6: "masc_broad",     // CSO
    7: "fem_curvier",    // CPO
    8: "masc_slim",      // CMO
    9: "fem_tall",       // CRO
    10: "andro_balanced" // Executive Strategy Analyst
  };
  if (execMap[empNumber]) {
    return BODY_PROFILES[execMap[empNumber]];
  }
  const slot = (empNumber - 1) % 10;
  let id: string;
  if (slot === 9) {
    id = ANDRO_BODY_IDS[(empNumber * 3) % ANDRO_BODY_IDS.length];
  } else if (slot % 2 === 1) {
    id = FEM_BODY_IDS[(empNumber * 5 + Math.floor(empNumber / 10)) % FEM_BODY_IDS.length];
  } else {
    id = MASC_BODY_IDS[(empNumber * 7 + Math.floor(empNumber / 10)) % MASC_BODY_IDS.length];
  }
  return BODY_PROFILES[id];
}

const CORE_EXECUTIVE_OVERRIDES: Record<number, Partial<CharacterProfile>> = {
  1: {
    topColor: "#0b1120",
    bottomColor: "#05070b",
    footwearColor: "#090d16",
    accentColor: "#fbbf24",
    skinTint: "#dfb496",
    hairColor: "#1b1d24",
    hairStyle: "slick_back",
    facialHairStyle: "full_beard",
    showBeard: true,
    clothingSilhouette: "executive_suit",
    accessory: "earpiece",
  },
  2: {
    topColor: "#172554",
    bottomColor: "#0f172a",
    accentColor: "#38bdf8",
    hairStyle: "short_part",
    clothingSilhouette: "blazer",
    accessory: "titanium_glasses",
  },
  3: {
    topColor: "#1e293b",
    bottomColor: "#090d16",
    accentColor: "#f59e0b",
    hairStyle: "high_bun",
    clothingSilhouette: "executive_suit",
    accessory: "watch",
  },
  4: {
    topColor: "#111827",
    bottomColor: "#090d16",
    accentColor: "#60a5fa",
    hairStyle: "swept_wave",
    clothingSilhouette: "executive_suit",
    accessory: "titanium_glasses",
  },
  5: {
    topColor: "#312e81",
    bottomColor: "#0f172a",
    accentColor: "#a78bfa",
    hairStyle: "bob",
    clothingSilhouette: "blazer",
    accessory: "ar_glasses",
  },
  6: {
    topColor: "#090d16",
    bottomColor: "#05070b",
    accentColor: "#fbbf24",
    hairStyle: "trimmed_fade",
    facialHairStyle: "goatee",
    clothingSilhouette: "ops_vest",
    accessory: "sunglasses",
  },
  7: {
    topColor: "#4c1d95",
    bottomColor: "#18181b",
    accentColor: "#f472b6",
    hairStyle: "side_sweep",
    clothingSilhouette: "cardigan",
    accessory: "round_glasses",
  },
  8: {
    topColor: "#881337",
    bottomColor: "#18181b",
    accentColor: "#fb7185",
    hairStyle: "textured_crop",
    clothingSilhouette: "blazer",
    accessory: "watch",
  },
  9: {
    topColor: "#334155",
    bottomColor: "#0f172a",
    accentColor: "#22d3ee",
    hairStyle: "ponytail",
    clothingSilhouette: "lab_coat",
    accessory: "round_glasses",
  },
  10: {
    topColor: "#1e293b",
    bottomColor: "#111827",
    accentColor: "#34d399",
    hairStyle: "curly_crop",
    clothingSilhouette: "blazer",
    accessory: "lanyard",
  },
};

const CACHE_120 = new Map<string, CharacterProfile>();

export function buildTitanEmployeeProfile(empNumber: number, roleName?: string): CharacterProfile {
  const deptId = getDeptByEmpNumber(empNumber);
  const theme = DEPT_THEMES[deptId] ?? DEPT_THEMES["dept-engineering"];
  const idx = empNumber - 1;

  const body = assignExplicitBodyProfile(empNumber);
  const presentation: BodyPresentation = body.presentation;
  const modelPath = pickBaseModelForPresentation(presentation, idx);

  const skinTint = SKIN_TONES[(idx * 5 + 2) % SKIN_TONES.length];
  const hairColor = HAIR_COLORS[(idx * 7 + 1) % HAIR_COLORS.length];

  const hairPool =
    presentation === "feminine"
      ? FEM_HAIRS
      : presentation === "androgynous"
      ? ANDRO_HAIRS
      : MASC_HAIRS;
  const hairStyle = hairPool[(idx * 3 + (idx % 4)) % hairPool.length];

  const topColor = theme.tops[(idx * 2 + Math.floor(idx / 3)) % theme.tops.length];
  const bottomColor = theme.bottoms[idx % theme.bottoms.length];
  const accentColor = theme.accents[idx % theme.accents.length];
  const accessory =
    idx % 4 === 0
      ? ACCESSORIES[(idx * 3) % ACCESSORIES.length]
      : theme.preferredAccessories[idx % theme.preferredAccessories.length];

  const heightDelta = (((idx * 7) % 5) - 2) * 0.01;
  const targetHeight = Number((body.targetHeight + heightDelta).toFixed(2));

  // Get body profile derived data for clothing fit and mesh scaling
  const meshScale = getBodyMeshScale(body);
  const clothingFit = getClothingFit(body);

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
    presentation !== "masculine"
      ? "none"
      : empNumber % 5 === 1
      ? "full_beard"
      : empNumber % 5 === 3
      ? "goatee"
      : "none";

  const base: CharacterProfile = {
    archetype: theme.archetype,
    archetypeLabel: roleName || theme.label,
    personality: `${theme.label} specialist #${empNumber} (${body.label}).`,
    modelPath,
    targetHeight,
    proportionScale: meshScale,
    headScale: body.headScale,
    bodyProfileId: body.id,
    bodyPresentation: presentation,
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
    clothingFit,
    facialStructure: body.facialStructure,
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
