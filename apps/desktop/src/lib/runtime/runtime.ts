import { browserRuntimeBridge, type RuntimeBridge } from "./browser";
import { detectRuntimeMode, getRuntimeCapabilities } from "./capabilities";
import { tauriRuntimeBridge } from "./tauri";

export { detectRuntimeMode, getRuntimeCapabilities };
export type { RuntimeCapabilities, RuntimeMode } from "./capabilities";

export function getRuntimeBridge(): RuntimeBridge {
  return detectRuntimeMode() === "tauri" ? tauriRuntimeBridge : browserRuntimeBridge;
}
