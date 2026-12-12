/**
 * NEURON TITAN X — Runtime Configuration
 * Shared by Desktop (Tauri) and Web (Cloudflare Pages) builds.
 * Single source of truth for API/WebSocket base URLs.
 */

export type RuntimeMode = 'desktop' | 'server';

/**
 * Determines the current runtime mode.
 * - Tauri sets `window.__TAURI__` globally
 * - Vite env var `VITE_RUNTIME_MODE` can be set at build time
 * - Defaults to 'desktop' when running in Tauri, 'server' otherwise
 */
export function getRuntimeMode(): RuntimeMode {
  if (typeof window !== 'undefined') {
    // Check Tauri first (most reliable for desktop)
    if (window.__TAURI__) {
      return 'desktop';
    }
    // Check build-time env var
    if (import.meta.env.VITE_RUNTIME_MODE) {
      return import.meta.env.VITE_RUNTIME_MODE as RuntimeMode;
    }
    // Browser context without Tauri = hosted/server mode
    return 'server';
  }
  // SSR/Node context - check env
  if (typeof process !== 'undefined' && process.env?.VITE_RUNTIME_MODE) {
    return process.env.VITE_RUNTIME_MODE as RuntimeMode;
  }
  return 'server';
}

/**
 * Returns the base API URL for REST calls.
 * Priority: VITE_API_BASE_URL > Tauri default > Window origin
 */
export function getApiBase(): string {
  // 1. Explicit build-time override (highest priority)
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL.replace(/\/+$/, '');
  }

  const mode = getRuntimeMode();

  // 2. Tauri desktop mode - local sidecar
  if (mode === 'desktop' && typeof window !== 'undefined' && window.__TAURI__) {
    return 'http://127.0.0.1:8765/api/v1';
  }

  // 3. Hosted/server mode - same-origin (reverse proxy handles routing)
  if (typeof window !== 'undefined') {
    return window.location.origin;
  }

  // 4. SSR fallback
  return '';
}

/**
 * Returns the WebSocket base URL for real-time events.
 * Derived from API base: http→ws, https→wss
 */
export function getWsBase(): string {
  const apiBase = getApiBase();
  if (!apiBase) return '';

  // Convert HTTP(S) to WS(S)
  return apiBase
    .replace(/^http:/, 'ws:')
    .replace(/^https:/, 'wss:')
    .replace(/\/api\/v1\/?$/, '/api/v1/events/ws');
}

/**
 * Returns the base URL for the frontend (used for OAuth redirects, etc.)
 */
export function getFrontendBase(): string {
  if (typeof window !== 'undefined') {
    return window.location.origin;
  }
  return '';
}

/**
 * Checks if we're running in offline-first mode (desktop default)
 */
export function isOfflineMode(): boolean {
  return getRuntimeMode() === 'desktop';
}

/**
 * Gets the current runtime info for diagnostics
 */
export function getRuntimeInfo(): {
  mode: RuntimeMode;
  apiBase: string;
  wsBase: string;
  isTauri: boolean;
  userAgent: string;
} {
  return {
    mode: getRuntimeMode(),
    apiBase: getApiBase(),
    wsBase: getWsBase(),
    isTauri: typeof window !== 'undefined' && !!window.__TAURI__,
    userAgent: typeof navigator !== 'undefined' ? navigator.userAgent : 'server',
  };
}

// Type augmentation for Tauri global
declare global {
  interface Window {
    __TAURI__?: {
      invoke: (cmd: string, args?: any) => Promise<any>;
      convertFileSrc: (filePath: string) => string;
      // ... other Tauri APIs
    };
  }
}