import type { RuntimeBridge } from "./browser";

async function invokeTauri<T>(cmd: string, args?: Record<string, unknown>): Promise<T> {
  const { invoke } = await import("@tauri-apps/api/core");
  return invoke<T>(cmd, args);
}

export const tauriRuntimeBridge: RuntimeBridge = {
  async toggleFloatingWindow() {
    return invokeTauri<boolean>("toggle_floating_window");
  },
  async setFloatingAlwaysOnTop(alwaysOnTop: boolean) {
    await invokeTauri("set_floating_always_on_top", { alwaysOnTop });
  },
  async showMainWindow() {
    await invokeTauri("show_main_window");
  },
  async updateGlobalShortcut(shortcut: string) {
    return invokeTauri<string>("update_global_shortcut", { shortcut });
  },
  async pickFolder() {
    return invokeTauri<string | null>("pick_folder");
  },
  async sendNotification(title: string, body: string) {
    await invokeTauri("send_native_notification", { title, body });
  },
  async readClipboard() {
    return invokeTauri<string>("read_clipboard");
  },
  async writeClipboard(text: string) {
    await invokeTauri("write_clipboard", { text });
  },
};
