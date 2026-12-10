"""Cybersecurity Tools for Autonomous Security Employees."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from backend.tools.registry import BaseTool, ToolResult, tool_registry


class SecurityScanTool(BaseTool):
    """Run security scans (SAST, dependency scanning, secret detection)."""

    name = "security_scan"
    description = "Run security scans: SAST (bandit, semgrep), dependency audit, secret detection"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "scan_type": {"type": "string", "enum": ["sast", "deps", "secrets", "all"], "default": "all", "description": "Type of scan"},
            "working_dir": {"type": "string", "default": ".", "description": "Working directory"},
            "severity_threshold": {"type": "string", "enum": ["low", "medium", "high", "critical"], "default": "medium"},
            "timeout_seconds": {"type": "integer", "default": 180},
        },
        "required": ["project_id"],
    }
    required_permissions = ["security_scan"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        scan_type = kwargs.get("scan_type", "all")
        working_dir = kwargs.get("working_dir", ".")
        severity = kwargs.get("severity_threshold", "medium")
        timeout = kwargs.get("timeout_seconds", 180)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        results = {}
        all_findings = []

        if scan_type in ("sast", "all"):
            sast_result = self._run_sast(working_dir, timeout)
            results["sast"] = sast_result
            all_findings.extend(sast_result.get("findings", []))

        if scan_type in ("deps", "all"):
            deps_result = self._run_dependency_audit(working_dir, timeout)
            results["dependencies"] = deps_result
            all_findings.extend(deps_result.get("findings", []))

        if scan_type in ("secrets", "all"):
            secrets_result = self._run_secret_detection(working_dir, timeout)
            results["secrets"] = secrets_result
            all_findings.extend(secrets_result.get("findings", []))

        # Filter by severity
        severity_order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        threshold = severity_order.get(severity, 1)
        filtered = [f for f in all_findings if severity_order.get(f.get("severity", "low"), 0) >= threshold]

        return ToolResult(
            tool_id=self.name,
            tool_name=self.name,
            success=True,
            output={
                "scans": results,
                "total_findings": len(all_findings),
                "filtered_findings": filtered,
                "summary": {
                    "critical": len([f for f in all_findings if f.get("severity") == "critical"]),
                    "high": len([f for f in all_findings if f.get("severity") == "high"]),
                    "medium": len([f for f in all_findings if f.get("severity") == "medium"]),
                    "low": len([f for f in all_findings if f.get("severity") == "low"]),
                },
            },
            metadata={"project_id": project_id, "scan_type": scan_type},
        )

    def _run_sast(self, working_dir: str, timeout: int) -> dict[str, Any]:
        """Run SAST scans with bandit and semgrep."""
        findings = []

        # Bandit (Python)
        bandit_result = self.sandbox.execute(
            "bandit -r . -f json -ll",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if bandit_result.stdout:
            try:
                data = json.loads(bandit_result.stdout)
                for result in data.get("results", []):
                    findings.append({
                        "tool": "bandit",
                        "file": result.get("filename"),
                        "line": result.get("line_number"),
                        "severity": result.get("issue_severity", "medium").lower(),
                        "confidence": result.get("issue_confidence", "medium").lower(),
                        "message": result.get("issue_text"),
                        "code": result.get("code"),
                        "cwe": result.get("issue_cwe", {}).get("id") if isinstance(result.get("issue_cwe"), dict) else result.get("issue_cwe"),
                    })
            except json.JSONDecodeError:
                pass

        # Semgrep (multi-language)
        semgrep_result = self.sandbox.execute(
            "semgrep scan --json --config=auto",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if semgrep_result.stdout:
            try:
                data = json.loads(semgrep_result.stdout)
                for result in data.get("results", []):
                    findings.append({
                        "tool": "semgrep",
                        "file": result.get("path"),
                        "line": result.get("start", {}).get("line"),
                        "severity": result.get("extra", {}).get("severity", "medium").lower(),
                        "message": result.get("extra", {}).get("message"),
                        "rule_id": result.get("check_id"),
                        "code": result.get("extra", {}).get("lines"),
                    })
            except json.JSONDecodeError:
                pass

        return {"findings": findings, "tools_run": ["bandit", "semgrep"]}

    def _run_dependency_audit(self, working_dir: str, timeout: int) -> dict[str, Any]:
        """Run dependency vulnerability scans."""
        findings = []
        tools_run = []

        # Python: pip-audit
        pip_audit = self.sandbox.execute(
            "pip-audit --format=json",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if pip_audit.stdout:
            try:
                data = json.loads(pip_audit.stdout)
                for vuln in data.get("vulnerabilities", []):
                    findings.append({
                        "tool": "pip-audit",
                        "package": vuln.get("package"),
                        "installed_version": vuln.get("installed_version"),
                        "fixed_version": vuln.get("fixed_version"),
                        "severity": self._map_pip_audit_severity(vuln.get("vulnerability_id", "")),
                        "cve": vuln.get("vulnerability_id"),
                        "description": vuln.get("description"),
                    })
                tools_run.append("pip-audit")
            except json.JSONDecodeError:
                pass

        # Node: npm audit
        npm_audit = self.sandbox.execute(
            "npm audit --json",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if npm_audit.stdout:
            try:
                data = json.loads(npm_audit.stdout)
                for pkg_name, pkg_info in data.get("vulnerabilities", {}).items():
                    findings.append({
                        "tool": "npm-audit",
                        "package": pkg_name,
                        "severity": pkg_info.get("severity", "moderate").lower(),
                        "cve": pkg_info.get("cves", []),
                        "description": pkg_info.get("title"),
                        "fixed_version": pkg_info.get("fixed"),
                    })
                tools_run.append("npm-audit")
            except json.JSONDecodeError:
                pass

        # Rust: cargo audit
        cargo_audit = self.sandbox.execute(
            "cargo audit --json",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if cargo_audit.stdout:
            for line in cargo_audit.stdout.strip().split("\n"):
                try:
                    data = json.loads(line)
                    if data.get("reason") == "vulnerability":
                        vuln = data.get("vulnerability", {})
                        findings.append({
                            "tool": "cargo-audit",
                            "package": vuln.get("package", {}).get("name"),
                            "severity": "high",  # cargo audit doesn't classify
                            "cve": vuln.get("advisory", {}).get("id"),
                            "description": vuln.get("advisory", {}).get("description"),
                        })
                except json.JSONDecodeError:
                    pass
            tools_run.append("cargo-audit")

        return {"findings": findings, "tools_run": tools_run}

    def _map_pip_audit_severity(self, cve_id: str) -> str:
        """Map CVE to severity (simplified)."""
        # In practice, would query CVE database
        return "medium"

    def _run_secret_detection(self, working_dir: str, timeout: int) -> dict[str, Any]:
        """Run secret detection with trufflehog and gitleaks."""
        findings = []
        tools_run = []

        # TruffleHog
        trufflehog = self.sandbox.execute(
            "trufflehog filesystem . --json",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if trufflehog.stdout:
            for line in trufflehog.stdout.strip().split("\n"):
                try:
                    data = json.loads(line)
                    if data.get("verified") or data.get("raw"):
                        findings.append({
                            "tool": "trufflehog",
                            "file": data.get("source_metadata", {}).get("path"),
                            "line": data.get("source_metadata", {}).get("line"),
                            "severity": "critical",
                            "type": data.get("detector_type"),
                            "detector": data.get("detector_name"),
                            "verified": data.get("verified", False),
                        })
                except json.JSONDecodeError:
                    pass
            tools_run.append("trufflehog")

        # Gitleaks
        gitleaks = self.sandbox.execute(
            "gitleaks detect --source . --report-format json --no-banner",
            working_dir=working_dir,
            timeout_seconds=timeout,
        )
        if gitleaks.stdout:
            try:
                data = json.loads(gitleaks.stdout)
                for leak in data:
                    findings.append({
                        "tool": "gitleaks",
                        "file": leak.get("File"),
                        "line": leak.get("StartLine"),
                        "severity": "high",
                        "rule": leak.get("RuleID"),
                        "description": leak.get("Description"),
                    })
                tools_run.append("gitleaks")
            except json.JSONDecodeError:
                pass

        return {"findings": findings, "tools_run": tools_run}


class RBACVerificationTool(BaseTool):
    """Verify RBAC policies against employee catalog."""

    name = "rbac_verification"
    description = "Verify role-based access control policies and permission boundaries"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "employee_id": {"type": "string", "description": "Employee to verify"},
            "action": {"type": "string", "description": "Action to verify permission for"},
            "resource": {"type": "string", "description": "Resource being accessed"},
        },
        "required": ["project_id", "employee_id", "action"],
    }
    required_permissions = ["security_audit"]

    def __init__(self, sandbox_executor=None, project_root=None, permission_manager=None):
        super().__init__(sandbox_executor, project_root)
        self.permission_manager = permission_manager

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        employee_id = kwargs.get("employee_id", "")
        action = kwargs.get("action", "")
        resource = kwargs.get("resource", "")

        if not self.permission_manager:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Permission manager not available",
            )

        try:
            from backend.security.autonomous import PermissionLevel
            level_map = {
                "read": PermissionLevel.LEVEL_1_READ_ONLY,
                "write": PermissionLevel.LEVEL_2_READ_WRITE,
                "admin": PermissionLevel.LEVEL_3_ADMIN,
                "execute": PermissionLevel.LEVEL_2_READ_WRITE,
            }
            level = level_map.get(action, PermissionLevel.LEVEL_1_READ_ONLY)

            allowed = self.permission_manager.check_and_audit(
                employee_id, level, project_id=project_id, resource=resource
            )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={
                    "allowed": allowed,
                    "employee_id": employee_id,
                    "action": action,
                    "resource": resource,
                    "required_level": level.name,
                },
                metadata={"project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


def register_security_tools(sandbox_executor=None, project_root=None, permission_manager=None):
    """Register all security tools."""
    tool_registry.register(
        SecurityScanTool(sandbox_executor, project_root),
        departments=["dept-security"],
        skills=["security_audit", "rbac_verification", "threat_modeling"],
    )
    tool_registry.register(
        RBACVerificationTool(sandbox_executor, project_root, permission_manager),
        departments=["dept-security"],
        skills=["rbac_verification", "security_audit"],
    )