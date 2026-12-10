/**
 * Event bus for Living World mode changes and cross-component communication.
 */

type EventCallback<T = unknown> = (payload: T) => void;

interface EventSubscription {
  unsubscribe: () => void;
}

export class WorldEventBus {
  private listeners: Map<string, Set<EventCallback>> = new Map();

  /**
   * Subscribe to an event.
   */
  on<T = unknown>(event: string, callback: EventCallback<T>): EventSubscription {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event)!.add(callback as EventCallback);

    return {
      unsubscribe: () => this.off(event, callback),
    };
  }

  /**
   * Unsubscribe from an event.
   */
  off<T = unknown>(event: string, callback: EventCallback<T>): void {
    this.listeners.get(event)?.delete(callback as EventCallback);
  }

  /**
   * Emit an event to all subscribers.
   */
  emit<T = unknown>(event: string, payload: T): void {
    this.listeners.get(event)?.forEach(cb => {
      try {
        cb(payload);
      } catch (err) {
        console.error(`Error in event handler for ${event}:`, err);
      }
    });
  }

  /**
   * Emit an event asynchronously (non-blocking).
   */
  emitAsync<T = unknown>(event: string, payload: T): void {
    setTimeout(() => this.emit(event, payload), 0);
  }

  /**
   * Clear all listeners for an event.
   */
  clear(event: string): void {
    this.listeners.delete(event);
  }

  /**
   * Clear all listeners.
   */
  clearAll(): void {
    this.listeners.clear();
  }

  /**
   * Get listener count for an event.
   */
  listenerCount(event: string): number {
    return this.listeners.get(event)?.size ?? 0;
  }
}

// Predefined event types for type safety
export const WorldEvents = {
  // Mode changes
  MODE_CHANGED: "mode:changed",
  MODE_ENTER: "mode:enter",
  MODE_EXIT: "mode:exit",

  // Floor navigation
  FLOOR_CHANGED: "floor:changed",
  FLOOR_ENTER: "floor:enter",
  FLOOR_EXIT: "floor:exit",

  // Department navigation
  DEPARTMENT_SELECTED: "department:selected",
  DEPARTMENT_ENTER: "department:enter",

  // Employee interaction
  EMPLOYEE_SELECTED: "employee:selected",
  EMPLOYEE_DESELECTED: "employee:deselected",
  EMPLOYEE_STATUS_CHANGED: "employee:status_changed",

  // Camera
  CAMERA_PRESET_CHANGED: "camera:preset_changed",
  CAMERA_TRANSITION_START: "camera:transition_start",
  CAMERA_TRANSITION_END: "camera:transition_end",

  // Visitor mode
  VISITOR_TOGGLED: "visitor:toggled",
  VISITOR_MOVED: "visitor:moved",
  VISITOR_INTERACTION: "visitor:interaction",

  // Data updates
  DATA_LOADED: "data:loaded",
  DATA_REFRESH: "data:refresh",
  DASHBOARD_UPDATED: "dashboard:updated",
  EMPLOYEES_UPDATED: "employees:updated",
  PROJECTS_UPDATED: "projects:updated",
  TASKS_UPDATED: "tasks:updated",

  // UI
  SIDE_PANEL_TOGGLED: "ui:side_panel_toggled",
  SETTINGS_OPENED: "ui:settings_opened",
  SETTINGS_CLOSED: "ui:settings_closed",
  ERROR_OCCURRED: "ui:error",

  // Cinematic tour
  TOUR_STARTED: "tour:started",
  TOUR_STOPPED: "tour:stopped",
  TOUR_STEP_CHANGED: "tour:step_changed",

  // WebSocket
  WS_CONNECTED: "ws:connected",
  WS_DISCONNECTED: "ws:disconnected",
  WS_EVENT: "ws:event",
} as const;

export type WorldEventType = typeof WorldEvents[keyof typeof WorldEvents];

// Typed event payloads
export interface ModeChangedEvent {
  previousMode: string | null;
  newMode: string;
}

export interface FloorChangedEvent {
  previousFloor: number;
  newFloor: number;
}

export interface EmployeeSelectedEvent {
  employeeId: string | null;
  previousEmployeeId: string | null;
}

export interface CameraPresetChangedEvent {
  preset: string;
}

export interface VisitorToggledEvent {
  active: boolean;
  firstPerson: boolean;
}

export interface ErrorEvent {
  message: string;
  source?: string;
}

// Singleton instance
export const worldEventBus = new WorldEventBus();

// Helper functions for common events
export function emitModeChange(previousMode: string | null, newMode: string): void {
  worldEventBus.emit(WorldEvents.MODE_CHANGED, { previousMode, newMode });
}

export function emitFloorChange(previousFloor: number, newFloor: number): void {
  worldEventBus.emit(WorldEvents.FLOOR_CHANGED, { previousFloor, newFloor });
}

export function emitEmployeeSelect(employeeId: string | null, previousEmployeeId: string | null): void {
  worldEventBus.emit(WorldEvents.EMPLOYEE_SELECTED, { employeeId, previousEmployeeId });
}

export function emitError(message: string, source?: string): void {
  worldEventBus.emit(WorldEvents.ERROR_OCCURRED, { message, source });
}