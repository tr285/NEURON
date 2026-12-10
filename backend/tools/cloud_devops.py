"""Cloud/DevOps Tools for Autonomous Operations Employees."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from backend.tools.registry import BaseTool, ToolResult, tool_registry


class DockerTool(BaseTool):
    """Docker operations: build, run, compose."""

    name = "docker"
    description = "Docker operations: build images, run containers, docker-compose"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "operation": {"type": "string", "enum": ["build", "run", "compose_up", "compose_down", "push", "pull", "inspect"], "description": "Docker operation"},
            "working_dir": {"type": "string", "default": ".", "description": "Working directory with Dockerfile/compose.yml"},
            "image_name": {"type": "string", "description": "Image name for build/run"},
            "dockerfile": {"type": "string", "default": "Dockerfile", "description": "Dockerfile path"},
            "tag": {"type": "string", "default": "latest", "description": "Image tag"},
            "build_args": {"type": "object", "description": "Build arguments"},
            "compose_file": {"type": "string", "default": "docker-compose.yml", "description": "Compose file path"},
            "detach": {"type": "boolean", "default": False, "description": "Run container detached"},
            "ports": {"type": "array", "items": {"type": "string"}, "description": "Port mappings"},
            "env_vars": {"type": "object", "description": "Environment variables"},
            "timeout_seconds": {"type": "integer", "default": 300},
        },
        "required": ["project_id", "operation"],
    }
    required_permissions = ["build_execute", "docker_access"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        operation = kwargs.get("operation", "")
        working_dir = kwargs.get("working_dir", ".")
        image_name = kwargs.get("image_name", "")
        dockerfile = kwargs.get("dockerfile", "Dockerfile")
        tag = kwargs.get("tag", "latest")
        build_args = kwargs.get("build_args", {})
        compose_file = kwargs.get("compose_file", "docker-compose.yml")
        detach = kwargs.get("detach", False)
        ports = kwargs.get("ports", [])
        env_vars = kwargs.get("env_vars", {})
        timeout = kwargs.get("timeout_seconds", 300)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        # Check Docker availability
        try:
            check = self.sandbox.execute("docker --version", timeout_seconds=10)
            if check.exit_code != 0:
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Docker not available in sandbox",
                )
        except Exception:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Docker not available",
            )

        try:
            if operation == "build":
                cmd = ["docker", "build", "-f", dockerfile, "-t", f"{image_name}:{tag}"]
                for k, v in build_args.items():
                    cmd.extend(["--build-arg", f"{k}={v}"])
                cmd.append(".")
            elif operation == "run":
                if not image_name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="image_name required for run")
                cmd = ["docker", "run"]
                if detach:
                    cmd.append("-d")
                for port in ports:
                    cmd.extend(["-p", port])
                for k, v in env_vars.items():
                    cmd.extend(["-e", f"{k}={v}"])
                cmd.append(f"{image_name}:{tag}")
            elif operation == "compose_up":
                cmd = ["docker-compose", "-f", compose_file, "up"]
                if detach:
                    cmd.append("-d")
            elif operation == "compose_down":
                cmd = ["docker-compose", "-f", compose_file, "down"]
            elif operation == "push":
                if not image_name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="image_name required for push")
                cmd = ["docker", "push", f"{image_name}:{tag}"]
            elif operation == "pull":
                if not image_name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="image_name required for pull")
                cmd = ["docker", "pull", f"{image_name}:{tag}"]
            elif operation == "inspect":
                if not image_name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="image_name required for inspect")
                cmd = ["docker", "inspect", f"{image_name}:{tag}"]
            else:
                return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error=f"Unknown operation: {operation}")

            result = self.sandbox.execute(
                " ".join(cmd),
                working_dir=working_dir,
                timeout_seconds=timeout,
                capture_artifacts=True,
            )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.exit_code == 0,
                output={
                    "exit_code": result.exit_code,
                    "stdout": result.stdout[-5000:],
                    "stderr": result.stderr[-5000:],
                    "duration_ms": result.duration_ms,
                    "artifacts": result.artifacts,
                },
                error=result.stderr if result.exit_code != 0 else None,
                duration_ms=result.duration_ms,
                metadata={"operation": operation},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class KubernetesTool(BaseTool):
    """Kubernetes operations: apply, delete, get, logs."""

    name = "kubectl"
    description = "Kubernetes operations via kubectl (dry-run by default for safety)"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "operation": {"type": "string", "enum": ["apply", "delete", "get", "logs", "describe", "rollout", "dry_run"], "description": "kubectl operation"},
            "working_dir": {"type": "string", "default": ".", "description": "Working directory with manifests"},
            "manifest_file": {"type": "string", "description": "Manifest file for apply/delete"},
            "resource": {"type": "string", "description": "Resource type (pod, deployment, service, etc.)"},
            "name": {"type": "string", "description": "Resource name"},
            "namespace": {"type": "string", "default": "default", "description": "Kubernetes namespace"},
            "dry_run": {"type": "boolean", "default": True, "description": "Use --dry-run=client for safety"},
            "timeout_seconds": {"type": "integer", "default": 120},
        },
        "required": ["project_id", "operation"],
    }
    required_permissions = ["build_execute", "k8s_access"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        operation = kwargs.get("operation", "")
        working_dir = kwargs.get("working_dir", ".")
        manifest_file = kwargs.get("manifest_file", "")
        resource = kwargs.get("resource", "")
        name = kwargs.get("name", "")
        namespace = kwargs.get("namespace", "default")
        dry_run = kwargs.get("dry_run", True)
        timeout = kwargs.get("timeout_seconds", 120)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        try:
            check = self.sandbox.execute("kubectl version --client", timeout_seconds=10)
            if check.exit_code != 0:
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="kubectl not available in sandbox",
                )
        except Exception:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="kubectl not available",
            )

        try:
            if operation == "apply":
                if not manifest_file:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="manifest_file required for apply")
                cmd = ["kubectl", "apply", "-f", manifest_file, "-n", namespace]
                if dry_run:
                    cmd.append("--dry-run=client")
            elif operation == "delete":
                if not manifest_file:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="manifest_file required for delete")
                cmd = ["kubectl", "delete", "-f", manifest_file, "-n", namespace]
                if dry_run:
                    cmd.append("--dry-run=client")
            elif operation == "get":
                if not resource:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="resource required for get")
                cmd = ["kubectl", "get", resource, "-n", namespace, "-o", "json"]
                if name:
                    cmd.insert(3, name)
            elif operation == "logs":
                if not name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="name required for logs")
                cmd = ["kubectl", "logs", name, "-n", namespace]
            elif operation == "describe":
                if not resource or not name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="resource and name required for describe")
                cmd = ["kubectl", "describe", resource, name, "-n", namespace]
            elif operation == "rollout":
                if not resource or not name:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="resource and name required for rollout")
                cmd = ["kubectl", "rollout", "status", resource, name, "-n", namespace]
            elif operation == "dry_run":
                if not manifest_file:
                    return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error="manifest_file required for dry_run")
                cmd = ["kubectl", "apply", "-f", manifest_file, "-n", namespace, "--dry-run=client", "-o", "yaml"]
            else:
                return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error=f"Unknown operation: {operation}")

            result = self.sandbox.execute(
                " ".join(cmd),
                working_dir=working_dir,
                timeout_seconds=timeout,
                capture_artifacts=True,
            )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.exit_code == 0,
                output={
                    "exit_code": result.exit_code,
                    "stdout": result.stdout[-5000:],
                    "stderr": result.stderr[-5000:],
                    "duration_ms": result.duration_ms,
                    "artifacts": result.artifacts,
                },
                error=result.stderr if result.exit_code != 0 else None,
                duration_ms=result.duration_ms,
                metadata={"operation": operation, "dry_run": dry_run},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class TerraformTool(BaseTool):
    """Terraform operations: init, plan, apply, destroy."""

    name = "terraform"
    description = "Terraform operations: init, plan, apply, destroy (plan by default for safety)"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "operation": {"type": "string", "enum": ["init", "plan", "apply", "destroy", "validate", "fmt", "output"], "description": "Terraform operation"},
            "working_dir": {"type": "string", "default": ".", "description": "Working directory with Terraform config"},
            "auto_approve": {"type": "boolean", "default": False, "description": "Auto-approve apply/destroy (requires explicit opt-in)"},
            "var_file": {"type": "string", "description": "Variable file path"},
            "variables": {"type": "object", "description": "Terraform variables"},
            "timeout_seconds": {"type": "integer", "default": 300},
        },
        "required": ["project_id", "operation"],
    }
    required_permissions = ["build_execute", "terraform_access"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        operation = kwargs.get("operation", "")
        working_dir = kwargs.get("working_dir", ".")
        auto_approve = kwargs.get("auto_approve", False)
        var_file = kwargs.get("var_file", "")
        variables = kwargs.get("variables", {})
        timeout = kwargs.get("timeout_seconds", 300)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        try:
            check = self.sandbox.execute("terraform version", timeout_seconds=10)
            if check.exit_code != 0:
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Terraform not available in sandbox",
                )
        except Exception:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Terraform not available",
            )

        try:
            if operation == "init":
                cmd = ["terraform", "init"]
            elif operation == "plan":
                cmd = ["terraform", "plan", "-out=tfplan"]
                if var_file:
                    cmd.extend(["-var-file", var_file])
                for k, v in variables.items():
                    cmd.extend(["-var", f"{k}={v}"])
            elif operation == "apply":
                if not auto_approve:
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error="Terraform apply requires auto_approve=true (explicit opt-in required for safety)",
                    )
                cmd = ["terraform", "apply", "-auto-approve", "tfplan"]
            elif operation == "destroy":
                if not auto_approve:
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error="Terraform destroy requires auto_approve=true (explicit opt-in required for safety)",
                    )
                cmd = ["terraform", "destroy", "-auto-approve"]
            elif operation == "validate":
                cmd = ["terraform", "validate"]
            elif operation == "fmt":
                cmd = ["terraform", "fmt", "-check"]
            elif operation == "output":
                cmd = ["terraform", "output", "-json"]
            else:
                return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error=f"Unknown operation: {operation}")

            result = self.sandbox.execute(
                " ".join(cmd),
                working_dir=working_dir,
                timeout_seconds=timeout,
                capture_artifacts=True,
            )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.exit_code == 0,
                output={
                    "exit_code": result.exit_code,
                    "stdout": result.stdout[-5000:],
                    "stderr": result.stderr[-5000:],
                    "duration_ms": result.duration_ms,
                    "artifacts": result.artifacts,
                },
                error=result.stderr if result.exit_code != 0 else None,
                duration_ms=result.duration_ms,
                metadata={"operation": operation},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class CICDTool(BaseTool):
    """CI/CD pipeline generation and local execution (GitHub Actions via act)."""

    name = "cicd"
    description = "Generate CI/CD pipelines and run locally with act (GitHub Actions runner)"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "operation": {"type": "string", "enum": ["generate_github_actions", "generate_gitlab_ci", "run_act", "validate"], "description": "CI/CD operation"},
            "working_dir": {"type": "string", "default": ".", "description": "Working directory"},
            "language": {"type": "string", "enum": ["python", "node", "go", "rust", "java", "generic"], "default": "generic", "description": "Project language for template"},
            "test_command": {"type": "string", "description": "Test command for pipeline"},
            "build_command": {"type": "string", "description": "Build command for pipeline"},
            "deploy_command": {"type": "string", "description": "Deploy command for pipeline"},
            "act_job": {"type": "string", "description": "Specific job to run with act"},
            "timeout_seconds": {"type": "integer", "default": 300},
        },
        "required": ["project_id", "operation"],
    }
    required_permissions = ["build_execute", "ci_cd"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        operation = kwargs.get("operation", "")
        working_dir = kwargs.get("working_dir", ".")
        language = kwargs.get("language", "generic")
        test_command = kwargs.get("test_command", "")
        build_command = kwargs.get("build_command", "")
        deploy_command = kwargs.get("deploy_command", "")
        act_job = kwargs.get("act_job", "")
        timeout = kwargs.get("timeout_seconds", 300)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        try:
            if operation == "generate_github_actions":
                workflow = self._generate_github_actions(language, test_command, build_command, deploy_command)
                workflow_dir = Path(working_dir) / ".github" / "workflows"
                workflow_dir.mkdir(parents=True, exist_ok=True)
                workflow_file = workflow_dir / "ci.yml"
                workflow_file.write_text(workflow)

                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=True,
                    output={"workflow_file": str(workflow_file), "content": workflow},
                    metadata={"operation": operation, "language": language},
                )

            elif operation == "generate_gitlab_ci":
                gitlab_ci = self._generate_gitlab_ci(language, test_command, build_command, deploy_command)
                ci_file = Path(working_dir) / ".gitlab-ci.yml"
                ci_file.write_text(gitlab_ci)

                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=True,
                    output={"ci_file": str(ci_file), "content": gitlab_ci},
                    metadata={"operation": operation, "language": language},
                )

            elif operation == "run_act":
                # Check act availability
                check = self.sandbox.execute("act --version", timeout_seconds=10)
                if check.exit_code != 0:
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error="act (GitHub Actions local runner) not available",
                    )

                cmd = ["act"]
                if act_job:
                    cmd.extend(["-j", act_job])
                cmd.extend(["--rm", "--reuse"])

                result = self.sandbox.execute(
                    " ".join(cmd),
                    working_dir=working_dir,
                    timeout_seconds=timeout,
                    capture_artifacts=True,
                )

                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=result.exit_code == 0,
                    output={
                        "exit_code": result.exit_code,
                        "stdout": result.stdout[-5000:],
                        "stderr": result.stderr[-5000:],
                        "duration_ms": result.duration_ms,
                        "artifacts": result.artifacts,
                    },
                    error=result.stderr if result.exit_code != 0 else None,
                    duration_ms=result.duration_ms,
                    metadata={"operation": operation},
                )

            elif operation == "validate":
                # Validate workflow syntax
                workflow_dir = Path(working_dir) / ".github" / "workflows"
                if not workflow_dir.exists():
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error="No .github/workflows directory found",
                    )
                # Simple YAML validation
                import yaml
                errors = []
                for wf in workflow_dir.glob("*.yml"):
                    try:
                        yaml.safe_load(wf.read_text())
                    except Exception as e:
                        errors.append(f"{wf.name}: {e}")
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=len(errors) == 0,
                    output={"errors": errors},
                    metadata={"operation": operation},
                )

            else:
                return ToolResult(tool_id=self.name, tool_name=self.name, success=False, error=f"Unknown operation: {operation}")

        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )

    def _generate_github_actions(self, language: str, test_cmd: str, build_cmd: str, deploy_cmd: str) -> str:
        templates = {
            "python": """
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run tests
        run: {test_cmd}
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  build:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - name: Build
        run: {build_cmd}
""",
            "node": """
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      - name: Install dependencies
        run: npm ci
      - name: Run tests
        run: {test_cmd}
      - name: Build
        run: {build_cmd}
""",
            "go": """
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Go
        uses: actions/setup-go@v5
        with:
          go-version: '1.22'
      - name: Run tests
        run: {test_cmd}
      - name: Build
        run: {build_cmd}
""",
            "rust": """
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Rust
        uses: dtolnay/rust-toolchain@stable
      - name: Run tests
        run: {test_cmd}
      - name: Build
        run: {build_cmd}
""",
        }

        template = templates.get(language, templates["python"])
        return template.format(
            test_cmd=test_cmd or "pytest" if language == "python" else test_cmd or "npm test",
            build_cmd=build_cmd or "python -m build" if language == "python" else build_cmd or "npm run build",
        )

    def _generate_gitlab_ci(self, language: str, test_cmd: str, build_cmd: str, deploy_cmd: str) -> str:
        return f"""
stages:
  - test
  - build
  - deploy

test:
  stage: test
  image: {self._get_image(language)}
  script:
    - {test_cmd or 'echo "No test command"'}
  coverage: '/TOTAL.*\\s+(\\d+%/)/'

build:
  stage: build
  image: {self._get_image(language)}
  script:
    - {build_cmd or 'echo "No build command"'}
  artifacts:
    paths:
      - dist/
      - build/
    expire_in: 1 week

deploy:
  stage: deploy
  image: {self._get_image(language)}
  script:
    - {deploy_cmd or 'echo "No deploy command"'}
  when: manual
  only:
    - main
"""

    def _get_image(self, language: str) -> str:
        images = {
            "python": "python:3.11-slim",
            "node": "node:20-alpine",
            "go": "golang:1.22-alpine",
            "rust": "rust:1.78-alpine",
            "java": "eclipse-temurin:21-jdk",
            "generic": "alpine:latest",
        }
        return images.get(language, "alpine:latest")


def register_cloud_devops_tools(sandbox_executor=None, project_root=None):
    """Register all cloud/devops tools."""
    tool_registry.register(
        DockerTool(sandbox_executor, project_root),
        departments=["dept-operations", "dept-engineering"],
        skills=["ci_cd", "docker", "build_orchestration"],
    )
    tool_registry.register(
        KubernetesTool(sandbox_executor, project_root),
        departments=["dept-operations", "dept-engineering", "dept-security"],
        skills=["ci_cd", "kubernetes", "sre_monitoring"],
    )
    tool_registry.register(
        TerraformTool(sandbox_executor, project_root),
        departments=["dept-operations", "dept-engineering"],
        skills=["ci_cd", "infrastructure", "terraform"],
    )
    tool_registry.register(
        CICDTool(sandbox_executor, project_root),
        departments=["dept-operations", "dept-engineering"],
        skills=["ci_cd", "build_orchestration", "sre_monitoring"],
    )