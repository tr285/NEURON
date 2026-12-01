export interface RuntimeBridge {
  toggleFloatingWindow: () => Promise<boolean | null>;
  setFloatingAlwaysOnTop: (alwaysOnTop: boolean) => Promise<void>;
  showMainWindow: () => Promise<void>;
  updateGlobalShortcut: (shortcut: string) => Promise<string | null>;
  pickFolder: () => Promise<string | null>;
  sendNotification: (title: string, body: string) => Promise<void>;
  readClipboard: () => Promise<string>;
  writeClipboard: (text: string) => Promise<void>;
}

export const browserRuntimeBridge: RuntimeBridge = {
  async toggleFloatingWindow() {
    console.info("[NEURON Browser Runtime] Floating Quick Brain window is only available in Tauri desktop mode.");
    return null;
  },
  async setFloatingAlwaysOnTop() {
    // No-op in browser runtime
  },
  async showMainWindow() {
    if (typeof window !== "undefined") {
      window.focus();
    }
  },
  async updateGlobalShortcut() {
    console.info("[NEURON Browser Runtime] Global OS shortcuts are only available in Tauri desktop mode.");
    return null;
  },
  async pickFolder() {
    console.info("[NEURON Browser Runtime] Native folder picker is only available in Tauri desktop mode.");
    return null;
  },
  async sendNotification(title: string, body: string) {
    if (typeof window !== "undefined" && "Notification" in window && Notification.permission === "granted") {
      new Notification(title, { body });
    }
  },
  async readClipboard() {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      return navigator.clipboard.readText();
    }
    return "";
  },
  async writeClipboard(text: string) {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      await navigator.clipboard.writeText(text);
    }
  },
};
