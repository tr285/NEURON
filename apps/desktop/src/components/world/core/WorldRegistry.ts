/**
 * Client-side registry mirror for NEURON TITAN X company data.
 * Provides fast lookup and filtering without repeated API calls.
 */

import type { CompanyEmployee, CompanyFloor, CompanyDepartment, CompanyProject, CompanyTask } from "../../../lib/api";

export type { CompanyEmployee, CompanyFloor, CompanyDepartment, CompanyProject, CompanyTask };

export class WorldRegistry {
  private employees: Map<string, CompanyEmployee> = new Map();
  private floors: Map<number, CompanyFloor> = new Map();
  private departments: Map<string, CompanyDepartment> = new Map();
  private projects: Map<string, CompanyProject> = new Map();
  private tasks: Map<string, CompanyTask> = new Map();
  
  private employeesByDepartment: Map<string, Set<string>> = new Map();
  private employeesByFloor: Map<number, Set<string>> = new Map();
  private employeesByStatus: Map<string, Set<string>> = new Map();
  private tasksByProject: Map<string, Set<string>> = new Map();
  private tasksByEmployee: Map<string, Set<string>> = new Map();
  private tasksByStatus: Map<string, Set<string>> = new Map();

  // ============================================================================
  // Employee Methods
  // ============================================================================

  setEmployees(employees: CompanyEmployee[]): void {
    this.clearIndexes();
    this.employees.clear();
    
    for (const emp of employees) {
      this.employees.set(emp.id, emp);
      this.indexEmployee(emp);
    }
  }

  addEmployee(employee: CompanyEmployee): void {
    this.employees.set(employee.id, employee);
    this.indexEmployee(employee);
  }

  removeEmployee(employeeId: string): void {
    const emp = this.employees.get(employeeId);
    if (emp) {
      this.deindexEmployee(emp);
      this.employees.delete(employeeId);
    }
  }

  getEmployee(id: string): CompanyEmployee | undefined {
    return this.employees.get(id);
  }

  getAllEmployees(): CompanyEmployee[] {
    return Array.from(this.employees.values());
  }

  getEmployeesByDepartment(departmentId: string): CompanyEmployee[] {
    const ids = this.employeesByDepartment.get(departmentId);
    if (!ids) return [];
    return Array.from(ids).map(id => this.employees.get(id)!).filter(Boolean);
  }

  getEmployeesByFloor(floorNumber: number): CompanyEmployee[] {
    const ids = this.employeesByFloor.get(floorNumber);
    if (!ids) return [];
    return Array.from(ids).map(id => this.employees.get(id)!).filter(Boolean);
  }

  getEmployeesByStatus(status: string): CompanyEmployee[] {
    const ids = this.employeesByStatus.get(status);
    if (!ids) return [];
    return Array.from(ids).map(id => this.employees.get(id)!).filter(Boolean);
  }

  searchEmployees(query: string): CompanyEmployee[] {
    const lower = query.toLowerCase();
    return this.getAllEmployees().filter(emp => 
      emp.name.toLowerCase().includes(lower) ||
      emp.role.toLowerCase().includes(lower) ||
      emp.employee_code.toLowerCase().includes(lower) ||
      emp.department_name.toLowerCase().includes(lower)
    );
  }

  private indexEmployee(emp: CompanyEmployee): void {
    if (!this.employeesByDepartment.has(emp.department_id)) {
      this.employeesByDepartment.set(emp.department_id, new Set());
    }
    this.employeesByDepartment.get(emp.department_id)!.add(emp.id);

    if (!this.employeesByFloor.has(emp.floor_number)) {
      this.employeesByFloor.set(emp.floor_number, new Set());
    }
    this.employeesByFloor.get(emp.floor_number)!.add(emp.id);

    if (!this.employeesByStatus.has(emp.status)) {
      this.employeesByStatus.set(emp.status, new Set());
    }
    this.employeesByStatus.get(emp.status)!.add(emp.id);
  }

  private deindexEmployee(emp: CompanyEmployee): void {
    this.employeesByDepartment.get(emp.department_id)?.delete(emp.id);
    this.employeesByFloor.get(emp.floor_number)?.delete(emp.id);
    this.employeesByStatus.get(emp.status)?.delete(emp.id);
  }

  // ============================================================================
  // Floor Methods
  // ============================================================================

  setFloors(floors: CompanyFloor[]): void {
    this.floors.clear();
    for (const floor of floors) {
      this.floors.set(floor.floor_number, floor);
    }
  }

  getFloor(floorNumber: number): CompanyFloor | undefined {
    return this.floors.get(floorNumber);
  }

  getAllFloors(): CompanyFloor[] {
    return Array.from(this.floors.values()).sort((a, b) => b.floor_number - a.floor_number);
  }

  // ============================================================================
  // Department Methods
  // ============================================================================

  setDepartments(departments: CompanyDepartment[]): void {
    this.departments.clear();
    for (const dept of departments) {
      this.departments.set(dept.id, dept);
    }
  }

  getDepartment(id: string): CompanyDepartment | undefined {
    return this.departments.get(id);
  }

  getAllDepartments(): CompanyDepartment[] {
    return Array.from(this.departments.values());
  }

  getDepartmentByFloor(floorNumber: number): CompanyDepartment | undefined {
    return this.getAllDepartments().find(d => d.floor_number === floorNumber);
  }

  // ============================================================================
  // Project Methods
  // ============================================================================

  setProjects(projects: CompanyProject[]): void {
    this.projects.clear();
    this.tasksByProject.clear();
    
    for (const project of projects) {
      this.projects.set(project.id, project);
      if (project.tasks) {
        this.tasksByProject.set(project.id, new Set(project.tasks.map(t => t.id)));
      }
    }
  }

  addProject(project: CompanyProject): void {
    this.projects.set(project.id, project);
    if (project.tasks) {
      this.tasksByProject.set(project.id, new Set(project.tasks.map(t => t.id)));
    }
  }

  getProject(id: string): CompanyProject | undefined {
    return this.projects.get(id);
  }

  getAllProjects(): CompanyProject[] {
    return Array.from(this.projects.values());
  }

  // ============================================================================
  // Task Methods
  // ============================================================================

  setTasks(tasks: CompanyTask[]): void {
    this.tasks.clear();
    this.tasksByProject.clear();
    this.tasksByEmployee.clear();
    this.tasksByStatus.clear();
    
    for (const task of tasks) {
      this.tasks.set(task.id, task);
      this.indexTask(task);
    }
  }

  addTask(task: CompanyTask): void {
    this.tasks.set(task.id, task);
    this.indexTask(task);
  }

  updateTask(task: CompanyTask): void {
    const existing = this.tasks.get(task.id);
    if (existing) {
      this.deindexTask(existing);
    }
    this.tasks.set(task.id, task);
    this.indexTask(task);
  }

  getTask(id: string): CompanyTask | undefined {
    return this.tasks.get(id);
  }

  getAllTasks(): CompanyTask[] {
    return Array.from(this.tasks.values());
  }

  getTasksByProject(projectId: string): CompanyTask[] {
    const ids = this.tasksByProject.get(projectId);
    if (!ids) return [];
    return Array.from(ids).map(id => this.tasks.get(id)!).filter(Boolean);
  }

  getTasksByEmployee(employeeId: string): CompanyTask[] {
    const ids = this.tasksByEmployee.get(employeeId);
    if (!ids) return [];
    return Array.from(ids).map(id => this.tasks.get(id)!).filter(Boolean);
  }

  getTasksByStatus(status: string): CompanyTask[] {
    const ids = this.tasksByStatus.get(status);
    if (!ids) return [];
    return Array.from(ids).map(id => this.tasks.get(id)!).filter(Boolean);
  }

  private indexTask(task: CompanyTask): void {
    if (!this.tasksByProject.has(task.project_id)) {
      this.tasksByProject.set(task.project_id, new Set());
    }
    this.tasksByProject.get(task.project_id)!.add(task.id);

    if (!this.tasksByEmployee.has(task.assigned_employee_id)) {
      this.tasksByEmployee.set(task.assigned_employee_id, new Set());
    }
    this.tasksByEmployee.get(task.assigned_employee_id)!.add(task.id);

    if (!this.tasksByStatus.has(task.status)) {
      this.tasksByStatus.set(task.status, new Set());
    }
    this.tasksByStatus.get(task.status)!.add(task.id);
  }

  private deindexTask(task: CompanyTask): void {
    this.tasksByProject.get(task.project_id)?.delete(task.id);
    this.tasksByEmployee.get(task.assigned_employee_id)?.delete(task.id);
    this.tasksByStatus.get(task.status)?.delete(task.id);
  }

  // ============================================================================
  // Utility
  // ============================================================================

  private clearIndexes(): void {
    this.employeesByDepartment.clear();
    this.employeesByFloor.clear();
    this.employeesByStatus.clear();
    this.tasksByProject.clear();
    this.tasksByEmployee.clear();
    this.tasksByStatus.clear();
  }

  clear(): void {
    this.employees.clear();
    this.floors.clear();
    this.departments.clear();
    this.projects.clear();
    this.tasks.clear();
    this.clearIndexes();
  }

  // Stats
  getStats(): {
    employeeCount: number;
    floorCount: number;
    departmentCount: number;
    projectCount: number;
    taskCount: number;
    employeesByStatus: Record<string, number>;
  } {
    const employeesByStatus: Record<string, number> = {};
    for (const [status, ids] of this.employeesByStatus) {
      employeesByStatus[status] = ids.size;
    }

    return {
      employeeCount: this.employees.size,
      floorCount: this.floors.size,
      departmentCount: this.departments.size,
      projectCount: this.projects.size,
      taskCount: this.tasks.size,
      employeesByStatus,
    };
  }
}

// Singleton instance
export const worldRegistry = new WorldRegistry();