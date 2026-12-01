export type RuntimeMode = "tauri" | "browser";

export interface RuntimeCapabilities {
  mode: RuntimeMode;
  floatingWindow: boolean;
  globalShortcuts: boolean;
  nativeWindowControls: boolean;
  macKeychainViaBackend: boolean;
}

export function detectRuntimeMode(): RuntimeMode {
  if (typeof window !== "undefined" && "__TAURI_INTERNALS__" in window) {
    return "tauri";
  }
  return "browser";
}

export function getRuntimeCapabilities(): RuntimeCapabilities {
  const mode = detectRuntimeMode();
  const isTauri = mode === "tauri";
  return {
    mode,
    floatingWindow: isTauri,
    globalShortcuts: isTauri,
    nativeWindowControls: isTauri,
    macKeychainViaBackend: true,
  };
}
