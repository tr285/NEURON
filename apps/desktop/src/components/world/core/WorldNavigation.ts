/**
 * Navigation state machine for Living World.
 * Manages valid transitions between modes and navigation history.
 */

import type { LivingWorldMode } from "./WorldStateContext";

export interface NavigationState {
  currentMode: LivingWorldMode;
  previousMode: LivingWorldMode | null;
  history: NavigationHistoryEntry[];
  historyIndex: number;
  maxHistory: number;
}

export interface NavigationHistoryEntry {
  mode: LivingWorldMode;
  timestamp: number;
  metadata?: Record<string, unknown>;
}

export interface NavigationOptions {
  maxHistory?: number;
}

const DEFAULT_MAX_HISTORY = 20;

export class WorldNavigation {
  private state: NavigationState;
  private listeners: Set<(state: NavigationState) => void> = new Set();

  constructor(options: NavigationOptions = {}) {
    this.state = {
      currentMode: "overview",
      previousMode: null,
      history: [],
      historyIndex: -1,
      maxHistory: options.maxHistory ?? DEFAULT_MAX_HISTORY,
    };
  }

  // ============================================================================
  // State Access
  // ============================================================================

  getState(): Readonly<NavigationState> {
    return this.state;
  }

  getCurrentMode(): LivingWorldMode {
    return this.state.currentMode;
  }

  getPreviousMode(): LivingWorldMode | null {
    return this.state.previousMode;
  }

  getHistory(): ReadonlyArray<NavigationHistoryEntry> {
    return this.state.history;
  }

  canGoBack(): boolean {
    return this.state.historyIndex > 0;
  }

  canGoForward(): boolean {
    return this.state.historyIndex < this.state.history.length - 1;
  }

  // ============================================================================
  // Navigation
  // ============================================================================

  /**
   * Navigate to a new mode. Adds to history.
   */
  navigate(mode: LivingWorldMode, metadata?: Record<string, unknown>): boolean {
    // Validate transition
    if (!this.isValidTransition(this.state.currentMode, mode)) {
      console.warn(`Invalid navigation: ${this.state.currentMode} -> ${mode}`);
      return false;
    }

    // If navigating to same mode, just update metadata
    if (this.state.currentMode === mode) {
      if (metadata && this.state.history[this.state.historyIndex]) {
        this.state.history[this.state.historyIndex].metadata = {
          ...this.state.history[this.state.historyIndex].metadata,
          ...metadata,
        };
        this.notifyListeners();
      }
      return true;
    }

    // Truncate forward history if we're not at the end
    if (this.state.historyIndex < this.state.history.length - 1) {
      this.state.history = this.state.history.slice(0, this.state.historyIndex + 1);
    }

    // Add current mode to history before switching
    this.state.history.push({
      mode: this.state.currentMode,
      timestamp: Date.now(),
      metadata: {},
    });

    // Enforce max history
    if (this.state.history.length > this.state.maxHistory) {
      this.state.history.shift();
    } else {
      this.state.historyIndex++;
    }

    // Update state
    this.state.previousMode = this.state.currentMode;
    this.state.currentMode = mode;
    this.state.historyIndex = this.state.history.length - 1;

    // Add new entry
    this.state.history.push({
      mode,
      timestamp: Date.now(),
      metadata: metadata ?? {},
    });
    this.state.historyIndex = this.state.history.length - 1;

    this.notifyListeners();
    return true;
  }

  /**
   * Go back in history.
   */
  goBack(): boolean {
    if (!this.canGoBack()) return false;

    this.state.historyIndex--;
    const entry = this.state.history[this.state.historyIndex];
    this.state.previousMode = this.state.currentMode;
    this.state.currentMode = entry.mode;
    this.notifyListeners();
    return true;
  }

  /**
   * Go forward in history.
   */
  goForward(): boolean {
    if (!this.canGoForward()) return false;

    this.state.historyIndex++;
    const entry = this.state.history[this.state.historyIndex];
    this.state.previousMode = this.state.currentMode;
    this.state.currentMode = entry.mode;
    this.notifyListeners();
    return true;
  }

  /**
   * Replace current history entry (e.g., for modal overlays that don't count as navigation).
   */
  replaceCurrent(mode: LivingWorldMode, metadata?: Record<string, unknown>): void {
    if (this.state.historyIndex >= 0) {
      this.state.history[this.state.historyIndex] = {
        mode,
        timestamp: Date.now(),
        metadata: metadata ?? {},
      };
    }
    this.state.currentMode = mode;
    this.notifyListeners();
  }

  /**
   * Clear history.
   */
  clearHistory(): void {
    this.state.history = [];
    this.state.historyIndex = -1;
    this.state.previousMode = null;
    this.notifyListeners();
  }

  // ============================================================================
  // Transition Validation
  // ============================================================================

  private isValidTransition(from: LivingWorldMode, to: LivingWorldMode): boolean {
    // Allow same mode
    if (from === to) return true;

    // Define valid transitions
    const validTransitions: Record<LivingWorldMode, LivingWorldMode[]> = {
      overview: ["floor", "department", "command-center", "visitor"],
      floor: ["overview", "department", "employee", "visitor"],
      department: ["overview", "floor", "employee", "command-center"],
      employee: ["overview", "floor", "department", "command-center"],
      "command-center": ["overview", "executive", "department", "employee", "workflow", "monitoring"],
      executive: ["overview", "command-center", "floor"],
      visitor: ["overview", "floor", "department"],
      meeting: ["overview", "command-center", "department", "employee"],
      workflow: ["overview", "command-center", "employee", "monitoring"],
      monitoring: ["overview", "command-center", "workflow"],
    };

    return validTransitions[from]?.includes(to) ?? false;
  }

  // ============================================================================
  // Listeners
  // ============================================================================

  subscribe(listener: (state: NavigationState) => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private notifyListeners(): void {
    for (const listener of this.listeners) {
      try {
        listener(this.state);
      } catch (err) {
        console.error("Navigation listener error:", err);
      }
    }
  }
}

// Singleton instance
export const worldNavigation = new WorldNavigation();