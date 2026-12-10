/**
 * Living World Core - Shared State, Registry, Events, Navigation, Permissions
 */

export {
  WorldStateProvider,
  useWorldState,
  type WorldState,
  type LivingWorldMode,
  type WorldAction,
} from "./WorldStateContext";

export {
  WorldRegistry,
  worldRegistry,
  type CompanyEmployee,
  type CompanyFloor,
  type CompanyDepartment,
  type CompanyProject,
  type CompanyTask,
} from "./WorldRegistry";

export {
  WorldEventBus,
  worldEventBus,
  WorldEvents,
  type WorldEventType,
  type ModeChangedEvent,
  type FloorChangedEvent,
  type EmployeeSelectedEvent,
  type CameraPresetChangedEvent,
  type VisitorToggledEvent,
  type ErrorEvent,
  emitModeChange,
  emitFloorChange,
  emitEmployeeSelect,
  emitError,
} from "./WorldEventBus";

export {
  WorldNavigation,
  worldNavigation,
  type NavigationState,
  type NavigationHistoryEntry,
  type NavigationOptions,
} from "./WorldNavigation";

export {
  checkAccess,
  getRequiredLevel,
  usePermissions,
  filterByPermission,
  withPermission,
  type PermissionLevel,
  type ResourceType,
  type PermissionContext,
  type AccessResult,
} from "./WorldPermissions";