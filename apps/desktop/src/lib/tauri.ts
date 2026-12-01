import { getRuntimeBridge } from "./runtime/runtime";

export async function toggleFloatingWindow(): Promise<boolean | null> {
  return getRuntimeBridge().toggleFloatingWindow();
}

export async function setFloatingAlwaysOnTop(alwaysOnTop: boolean): Promise<void> {
  return getRuntimeBridge().setFloatingAlwaysOnTop(alwaysOnTop);
}

export async function showMainWindow(): Promise<void> {
  return getRuntimeBridge().showMainWindow();
}

export async function updateGlobalShortcut(shortcut: string): Promise<string | null> {
  return getRuntimeBridge().updateGlobalShortcut(shortcut);
}
