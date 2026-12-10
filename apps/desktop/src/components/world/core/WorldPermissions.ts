/**
 * Authorization helpers for Living World.
 * Enforces access control for sensitive company data.
 */

import { createElement, type ComponentType } from "react";
import { useAuth } from "./AuthContext";

export type PermissionLevel = 
  | "public"        // Visitor mode, public areas
  | "employee"      // Standard employee access
  | "manager"       // Department manager access
  | "executive"     // Executive access (Floor 10)
  | "admin";        // Super admin access

export type ResourceType = 
  | "employee" 
  | "department" 
  | "floor" 
  | "project" 
  | "task" 
  | "meeting" 
  | "memory" 
  | "analytics" 
  | "settings";

export interface PermissionContext {
  userScope: string;
  userRole: "owner" | "admin" | "user" | string;
  isAuthenticated: boolean;
  isAdmin: boolean;
  isOwner: boolean;
  userId: string | null;
  employeeId: string | null;
  departmentId: string | null;
  floorNumber: number | null;
}

export interface AccessResult {
  allowed: boolean;
  reason?: string;
  requiredLevel?: PermissionLevel;
}

/**
 * Check if current user can access a resource.
 */
export function checkAccess(
  context: PermissionContext,
  resource: ResourceType,
  resourceId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (context.isOwner || context.isAdmin) {
    return { allowed: true };
  }
  if (!context.isAuthenticated) {
    return checkPublicAccess(resource, action);
  }
  switch (resource) {
    case "employee":
      return checkEmployeeAccess(context, resourceId, action);
    case "department":
      return checkDepartmentAccess(context, resourceId, action);
    case "floor":
      return checkFloorAccess(context, resourceId, action);
    case "project":
      return checkProjectAccess(context, resourceId, action);
    case "task":
      return checkTaskAccess(context, resourceId, action);
    case "meeting":
      return checkMeetingAccess(context, resourceId, action);
    case "memory":
      return checkMemoryAccess(context, resourceId, action);
    case "analytics":
      return checkAnalyticsAccess(context, action);
    case "settings":
      return checkSettingsAccess(context, action);
    default:
      return { allowed: false, reason: "Unknown resource type" };
  }
}

function checkPublicAccess(resource: ResourceType, action: "read" | "write" | "delete"): AccessResult {
  if (action === "read" && ["employee", "department", "floor"].includes(resource)) {
    return { allowed: true };
  }
  return { 
    allowed: false, 
    reason: "Authentication required",
    requiredLevel: "employee"
  };
}

function checkEmployeeAccess(
  context: PermissionContext,
  employeeId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read" && employeeId === context.employeeId) {
    return { allowed: true };
  }
  if (action === "read" && context.userRole === "manager") {
    return { allowed: true };
  }
  if (action === "read" && context.userRole === "executive") {
    return { allowed: true };
  }
  if (action !== "read") {
    return { 
      allowed: false, 
      reason: "Write access requires admin privileges",
      requiredLevel: "admin"
    };
  }
  return { 
    allowed: false, 
    reason: "Insufficient permissions to view this employee",
    requiredLevel: "manager"
  };
}

function checkDepartmentAccess(
  context: PermissionContext,
  departmentId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read" && departmentId === context.departmentId) {
    return { allowed: true };
  }
  if (action === "read" && context.userRole === "manager") {
    return { allowed: true };
  }
  if (action === "read" && context.userRole === "executive") {
    return { allowed: true };
  }
  return { 
    allowed: false, 
    reason: "Insufficient permissions to view this department",
    requiredLevel: "manager"
  };
}

function checkFloorAccess(
  context: PermissionContext,
  floorNumber?: number | string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  const floor = typeof floorNumber === "string" ? parseInt(floorNumber, 10) : floorNumber;

  if (action === "read" && floor !== undefined && floor <= 1) {
    return { allowed: true };
  }
  if (action === "read" && floor !== undefined && floor === context.floorNumber) {
    return { allowed: true };
  }
  if (action === "read" && context.userRole === "executive") {
    return { allowed: true };
  }
  if (floor === 10 && action === "read" && context.userRole !== "executive" && !context.isAdmin) {
    return { 
      allowed: false, 
      reason: "Executive floor access restricted",
      requiredLevel: "executive"
    };
  }
  return { 
    allowed: false, 
    reason: "Insufficient permissions to access this floor",
    requiredLevel: "employee"
  };
}

function checkProjectAccess(
  _context: PermissionContext,
  _projectId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read") {
    return { allowed: true };
  }
  return {
    allowed: false,
    reason: "Project modification requires ownership or admin",
    requiredLevel: "manager",
  };
}

function checkTaskAccess(
  _context: PermissionContext,
  _taskId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read") {
    return { allowed: true };
  }
  if (action === "write") {
    return { allowed: true };
  }
  return { 
    allowed: false, 
    reason: "Task deletion requires admin privileges",
    requiredLevel: "admin"
  };
}

function checkMeetingAccess(
  context: PermissionContext,
  _meetingId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read") {
    return { allowed: true };
  }
  return { 
    allowed: action === "write" && context.isAdmin,
    reason: "Meeting modification requires organizer or admin",
    requiredLevel: "manager"
  };
}

function checkMemoryAccess(
  _context: PermissionContext,
  _memoryId?: string,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read") {
    return { allowed: true };
  }
  return { 
    allowed: false, 
    reason: "Memory modification requires proper scoping",
    requiredLevel: "employee"
  };
}

function checkAnalyticsAccess(
  context: PermissionContext,
  action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (action === "read" && ["manager", "executive", "admin"].includes(context.userRole)) {
    return { allowed: true };
  }
  return { 
    allowed: false, 
    reason: "Analytics access requires manager level or above",
    requiredLevel: "manager"
  };
}

function checkSettingsAccess(
  context: PermissionContext,
  _action: "read" | "write" | "delete" = "read"
): AccessResult {
  if (context.isOwner || context.isAdmin) {
    return { allowed: true };
  }
  return { 
    allowed: false, 
    reason: "Settings access requires admin privileges",
    requiredLevel: "admin"
  };
}

/**
 * Get the minimum permission level required for a resource/action.
 */
export function getRequiredLevel(resource: ResourceType, action: "read" | "write" | "delete" = "read"): PermissionLevel {
  if (action === "read") {
    if (["employee", "department", "floor"].includes(resource)) return "public";
    if (["project", "task", "meeting", "memory"].includes(resource)) return "employee";
    if (["analytics"].includes(resource)) return "manager";
    if (["settings"].includes(resource)) return "admin";
  }
  return "admin";
}

/**
 * React hook for permission checking in components.
 * Uses authenticated user from AuthContext, not selectedEmployee.
 */
export function usePermissions() {
  const { user } = useAuth();
  
  const userRole = user?.role ?? "user";
  const isAdmin = userRole === "admin";
  const isOwner = userRole === "owner";
  
  const context: PermissionContext = {
    userScope: "default",
    userRole,
    isAuthenticated: !!user,
    isAdmin,
    isOwner,
    userId: user?.id ?? null,
    employeeId: null,
    departmentId: null,
    floorNumber: null,
  };

  return {
    checkAccess: (resource: ResourceType, resourceId?: string, action?: "read" | "write" | "delete") => 
      checkAccess(context, resource, resourceId, action),
    context,
  };
}

/**
 * Filter array based on permissions.
 */
export function filterByPermission<T extends { id: string }>(
  items: T[],
  context: PermissionContext,
  resource: ResourceType,
  action: "read" | "write" | "delete" = "read"
): T[] {
  return items.filter(item => checkAccess(context, resource, item.id, action).allowed);
}

/**
 * Higher-order component for permission-gated rendering.
 */
export function withPermission<P extends object>(
  WrappedComponent: ComponentType<P>,
  resource: ResourceType,
  resourceIdProp: keyof P | ((props: P) => string),
  action: "read" | "write" | "delete" = "read"
) {
  return function WithPermissionComponent(props: P) {
    const { checkAccess } = usePermissions();
    const resourceId = typeof resourceIdProp === "function" 
      ? resourceIdProp(props) 
      : props[resourceIdProp] as string;
    
    const { allowed } = checkAccess(resource, resourceId, action);
    
    if (!allowed) {
      return null;
    }
    
    return createElement(WrappedComponent, props);
  };
}