export type GraphicsQualityTier = "low" | "medium" | "high" | "ultra" | "cinematic";
export type LightingPreset = "day" | "morning" | "evening" | "night" | "auto_cycle";
export type CameraPresetMode =
  | "exterior_building"
  | "overview"
  | "third_person_visitor"
  | "first_person_visitor"
  | "character_focus"
  | "face_closeup"
  | "workstation"
  | "cinematic";

export interface LivingWorldSettings {
  // Graphics Quality
  quality: GraphicsQualityTier;
  // Rendering
  antiAliasing: boolean;
  shadowQuality: "off" | "low" | "medium" | "high";
  ambientOcclusion: boolean;
  reflectionQuality: "low" | "medium" | "high";
  textureQuality: "low" | "medium" | "high";
  lodEnabled: boolean;
  drawDistance: number; // 40..220
  environmentDetail: "minimal" | "standard" | "rich";
  // Lighting
  lightingPreset: LightingPreset;
  indoorBrightness: number; // 0.4..1.6
  exteriorLighting: number; // 0.4..1.6
  shadowIntensity: number; // 0.2..1.4
  // Camera
  cameraMode: CameraPresetMode;
  fov: number; // 35..75
  cameraSensitivity: number; // 0.3..2.5
  cameraDistance: number; // 0.6..2.0
  cameraSmoothing: number; // 0.05..0.3
  // Environment
  showExterior: boolean;
  interiorLightingEnabled: boolean;
  weatherEffects: boolean;
  environmentAnimations: boolean;
  crowdDensity: number; // 0.3..1.0
  characterVisibility: boolean;
  // Performance
  showFps: boolean;
  fpsLimit: 0 | 30 | 60;
  adaptiveQuality: boolean;
  // Visitor Permissions
  visitorAllowedMaxFloor: number; // 0..10
}

export const DEFAULT_LIVING_WORLD_SETTINGS: LivingWorldSettings = {
  quality: "high",
  antiAliasing: true,
  shadowQuality: "medium",
  ambientOcclusion: true,
  reflectionQuality: "medium",
  textureQuality: "high",
  lodEnabled: true,
  drawDistance: 140,
  environmentDetail: "rich",
  lightingPreset: "day",
  indoorBrightness: 1.0,
  exteriorLighting: 1.0,
  shadowIntensity: 0.9,
  cameraMode: "overview",
  fov: 46,
  cameraSensitivity: 1.0,
  cameraDistance: 1.0,
  cameraSmoothing: 0.12,
  showExterior: true,
  interiorLightingEnabled: true,
  weatherEffects: true,
  environmentAnimations: true,
  crowdDensity: 1.0,
  characterVisibility: true,
  showFps: true,
  fpsLimit: 60,
  adaptiveQuality: true,
  visitorAllowedMaxFloor: 10,
};

const STORAGE_KEY = "neuron.living_world_view_settings.v2";

export function loadLivingWorldSettings(): LivingWorldSettings {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_LIVING_WORLD_SETTINGS;
    const parsed = JSON.parse(raw) as Partial<LivingWorldSettings>;
    return { ...DEFAULT_LIVING_WORLD_SETTINGS, ...parsed };
  } catch {
    return DEFAULT_LIVING_WORLD_SETTINGS;
  }
}

export function saveLivingWorldSettings(settings: LivingWorldSettings): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  } catch {
    // ignore storage quota errors
  }
}

export function lightingPresetToPhase(preset: LightingPreset, elapsedSec = 0): number {
  if (preset === "night") return 0.14;
  if (preset === "morning") return 0.42;
  if (preset === "day") return 0.68;
  if (preset === "evening") return 0.86;
  // auto_cycle: smooth 120s day/night cycle
  return 0.5 + 0.4 * Math.sin((elapsedSec / 120) * Math.PI * 2);
}
