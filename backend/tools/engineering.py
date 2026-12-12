"""Core Software Engineering Tools for Autonomous Employees."""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from backend.tools.registry import BaseTool, ToolResult, tool_registry
from backend.coding.patch_engine import FilePatchEngine
from backend.coding.git_engine import GitManagementEngine


class RepoSearchTool(BaseTool):
    """Search repository files using semantic search and pattern matching."""

    name = "repo_search"
    description = "Search codebase for files, symbols, or patterns using semantic search and grep"
    parameters_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query (keywords, function names, patterns)"},
            "project_id": {"type": "string", "description": "Project ID to search in"},
            "file_pattern": {"type": "string", "description": "File pattern filter (e.g., '*.py', '*.ts')"},
            "limit": {"type": "integer", "default": 20, "description": "Maximum results"},
            "search_type": {"type": "string", "enum": ["semantic", "grep", "symbol"], "default": "semantic"},
        },
        "required": ["query", "project_id"],
    }
    required_permissions = ["repo_read"]

    def __init__(self, sandbox_executor=None, project_root=None, indexing_pipeline=None):
        super().__init__(sandbox_executor, project_root)
        self.indexing_pipeline = indexing_pipeline

    def execute(self, **kwargs) -> ToolResult:
        query = kwargs.get("query", "")
        project_id = kwargs.get("project_id", "")
        file_pattern = kwargs.get("file_pattern")
        limit = kwargs.get("limit", 20)
        search_type = kwargs.get("search_type", "semantic")

        if not self.indexing_pipeline:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Indexing pipeline not available",
            )

        try:
            if search_type == "semantic":
                hits = self.indexing_pipeline.search_files(query, project_id=project_id, limit=limit)
            elif search_type == "grep":
                hits = self._grep_search(query, project_id, file_pattern, limit)
            elif search_type == "symbol":
                hits = self._symbol_search(query, project_id, limit)
            else:
                hits = self.indexing_pipeline.search_files(query, project_id=project_id, limit=limit)

            results = []
            for hit in hits[:limit]:
                results.append({
                    "file_id": hit.get("id"),
                    "relative_path": hit.get("relative_path"),
                    "language": hit.get("language"),
                    "summary": hit.get("summary"),
                    "score": hit.get("score", 0),
                })

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={"results": results, "count": len(results)},
                metadata={"query": query, "search_type": search_type},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )

    def _grep_search(self, query: str, project_id: str, file_pattern: str | None, limit: int) -> list[dict]:
        """Fallback grep search."""
        # Implementation would use the database FTS5
        return []

    def _symbol_search(self, query: str, project_id: str, limit: int) -> list[dict]:
        """Search code symbols."""
        return []


class ASTSymbolsTool(BaseTool):
    """Extract and analyze AST symbols from source code."""

    name = "ast_symbols"
    description = "Parse source code to extract functions, classes, imports, and dependencies"
    parameters_schema = {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Path to source file"},
            "project_id": {"type": "string", "description": "Project ID"},
            "extract": {"type": "array", "items": {"type": "string", "enum": ["functions", "classes", "imports", "exports", "types"]}, "default": ["functions", "classes", "imports"]},
            "language": {"type": "string", "enum": ["python", "typescript", "javascript", "go", "rust"], "description": "Programming language"},
        },
        "required": ["file_path", "project_id"],
    }
    required_permissions = ["repo_read"]

    def execute(self, **kwargs) -> ToolResult:
        file_path = kwargs.get("file_path", "")
        project_id = kwargs.get("project_id", "")
        extract = kwargs.get("extract", ["functions", "classes", "imports"])
        language = kwargs.get("language", "python")

        try:
            full_path = Path(self.project_root or ".") / project_id / file_path
            if not full_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"File not found: {file_path}",
                )

            content = full_path.read_text(encoding="utf-8", errors="replace")

            if language == "python":
                result = self._parse_python(content, extract)
            elif language in ("typescript", "javascript"):
                result = self._parse_typescript(content, extract)
            else:
                result = {"error": f"Language {language} not yet supported"}

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output=result,
                metadata={"file": file_path, "language": language},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )

    def _parse_python(self, content: str, extract: list[str]) -> dict[str, Any]:
        """Parse Python AST."""
        tree = ast.parse(content)
        result = {}

        if "imports" in extract:
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append({"type": "import", "name": alias.name, "asname": alias.asname, "lineno": node.lineno})
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        imports.append({"type": "from_import", "module": module, "name": alias.name, "asname": alias.asname, "lineno": node.lineno})
            result["imports"] = imports

        if "functions" in extract:
            functions = []
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append({
                        "name": node.name,
                        "lineno": node.lineno,
                        "end_lineno": getattr(node, "end_lineno", node.lineno),
                        "args": [arg.arg for arg in node.args.args],
                        "returns": ast.unparse(node.returns) if node.returns and hasattr(ast, "unparse") else None,
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                        "decorators": [ast.unparse(d) if hasattr(ast, "unparse") else str(d) for d in node.decorator_list],
                    })
            result["functions"] = functions

        if "classes" in extract:
            classes = []
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    classes.append({
                        "name": node.name,
                        "lineno": node.lineno,
                        "end_lineno": getattr(node, "end_lineno", node.lineno),
                        "bases": [ast.unparse(b) if hasattr(ast, "unparse") else str(b) for b in node.bases],
                        "methods": [
                            {"name": m.name, "lineno": m.lineno, "is_async": isinstance(m, ast.AsyncFunctionDef)}
                            for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                        ],
                        "decorators": [ast.unparse(d) if hasattr(ast, "unparse") else str(d) for d in node.decorator_list],
                    })
            result["classes"] = classes

        if "exports" in extract:
            # Python doesn't have explicit exports, but we can check __all__
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == "__all__":
                            if isinstance(node.value, (ast.List, ast.Tuple)):
                                result["exports"] = [ast.unparse(e) if hasattr(ast, "unparse") else str(e) for e in node.value.elts]

        return result

    def _parse_typescript(self, content: str, extract: list[str]) -> dict[str, Any]:
        """Parse TypeScript/JavaScript (basic regex-based, replace with proper parser)."""
        import re
        result = {}

        if "imports" in extract:
            imports = []
            # Match import statements
            for match in re.finditer(r'import\s+(?:(?:\w+|\{[^}]+\})\s+from\s+)?[\'"]([^\'"]+)[\'"]', content):
                imports.append({"type": "import", "module": match.group(1), "lineno": content[:match.start()].count("\n") + 1})
            result["imports"] = imports

        if "functions" in extract:
            functions = []
            for match in re.finditer(r'(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)', content):
                functions.append({"name": match.group(1), "params": match.group(2), "lineno": content[:match.start()].count("\n") + 1})
            # Arrow functions
            for match in re.finditer(r'(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>', content):
                functions.append({"name": match.group(1), "params": match.group(2), "lineno": content[:match.start()].count("\n") + 1, "arrow": True})
            result["functions"] = functions

        if "classes" in extract:
            classes = []
            for match in re.finditer(r'(?:export\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?', content):
                classes.append({"name": match.group(1), "extends": match.group(2), "lineno": content[:match.start()].count("\n") + 1})
            result["classes"] = classes

        return result


class BuildCheckTool(BaseTool):
    """Run project build and capture results."""

    name = "build_check"
    description = "Execute project build command and return success/failure with details"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "command": {"type": "string", "description": "Build command (e.g., 'npm run build', 'cargo build', 'python -m pip install -e .')"},
            "working_dir": {"type": "string", "description": "Working directory relative to project root"},
            "timeout_seconds": {"type": "integer", "default": 120, "description": "Build timeout"},
            "capture_artifacts": {"type": "boolean", "default": True, "description": "Collect build artifacts"},
        },
        "required": ["project_id", "command"],
    }
    required_permissions = ["build_execute"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        command = kwargs.get("command", "")
        working_dir = kwargs.get("working_dir", ".")
        timeout_seconds = kwargs.get("timeout_seconds", 120)
        capture_artifacts = kwargs.get("capture_artifacts", True)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        try:
            result = self.sandbox.execute(
                command,
                working_dir=working_dir,
                timeout_seconds=timeout_seconds,
                capture_artifacts=capture_artifacts,
            )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.exit_code == 0,
                output={
                    "exit_code": result.exit_code,
                    "stdout": result.stdout[-5000:] if result.stdout else "",
                    "stderr": result.stderr[-5000:] if result.stderr else "",
                    "duration_ms": result.duration_ms,
                    "artifacts": result.artifacts,
                    "timed_out": result.timed_out,
                    "oom_killed": result.oom_killed,
                },
                error=result.stderr if result.exit_code != 0 else None,
                duration_ms=result.duration_ms,
                metadata={"command": command, "project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class TestRunnerTool(BaseTool):
    """Run test suite and collect results in structured format."""

    name = "test_runner"
    description = "Execute tests (pytest, jest, cargo test, go test) and return structured results"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "test_command": {"type": "string", "description": "Test command (e.g., 'pytest -v --junitxml=results.xml', 'npm test', 'cargo test')"},
            "working_dir": {"type": "string", "description": "Working directory relative to project root"},
            "framework": {"type": "string", "enum": ["pytest", "jest", "cargo", "go", "bun", "vitest"], "description": "Test framework for result parsing"},
            "timeout_seconds": {"type": "integer", "default": 180, "description": "Test timeout"},
            "collect_coverage": {"type": "boolean", "default": False, "description": "Collect coverage data"},
        },
        "required": ["project_id", "test_command"],
    }
    required_permissions = ["test_execute"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        test_command = kwargs.get("test_command", "")
        working_dir = kwargs.get("working_dir", ".")
        framework = kwargs.get("framework", "pytest")
        timeout_seconds = kwargs.get("timeout_seconds", 180)
        collect_coverage = kwargs.get("collect_coverage", False)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        try:
            result = self.sandbox.execute(
                test_command,
                working_dir=working_dir,
                timeout_seconds=timeout_seconds,
                capture_artifacts=True,
            )

            # Parse test results based on framework
            parsed = self._parse_test_output(result.stdout, result.stderr, framework, working_dir)

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.exit_code == 0,
                output={
                    "exit_code": result.exit_code,
                    "summary": parsed.get("summary", {}),
                    "tests": parsed.get("tests", []),
                    "coverage": parsed.get("coverage"),
                    "duration_ms": result.duration_ms,
                    "artifacts": result.artifacts,
                    "timed_out": result.timed_out,
                    "oom_killed": result.oom_killed,
                },
                error=result.stderr if result.exit_code != 0 else None,
                duration_ms=result.duration_ms,
                metadata={"command": test_command, "framework": framework, "project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )

    def _parse_test_output(self, stdout: str, stderr: str, framework: str, working_dir: str) -> dict[str, Any]:
        """Parse test output into structured format."""
        result = {"summary": {}, "tests": [], "coverage": None}

        if framework == "pytest":
            # Look for JUnit XML or parse stdout
            import xml.etree.ElementTree as ET
            import glob
            import os
            for xml_file in glob.glob(os.path.join(working_dir, "**", "*.xml"), recursive=True):
                try:
                    tree = ET.parse(xml_file)
                    root = tree.getroot()
                    for testsuite in root.findall(".//testsuite"):
                        result["summary"] = {
                            "total": int(testsuite.get("tests", 0)),
                            "passed": int(testsuite.get("tests", 0)) - int(testsuite.get("failures", 0)) - int(testsuite.get("errors", 0)),
                            "failed": int(testsuite.get("failures", 0)) + int(testsuite.get("errors", 0)),
                            "skipped": int(testsuite.get("skipped", 0)),
                        }
                        for testcase in testsuite.findall("testcase"):
                            test_result = {
                                "name": testcase.get("name"),
                                "classname": testcase.get("classname"),
                                "time": float(testcase.get("time", 0)),
                                "passed": testcase.find("failure") is None and testcase.find("error") is None,
                            }
                            failure = testcase.find("failure")
                            if failure is not None:
                                test_result["failure"] = failure.text
                            error = testcase.find("error")
                            if error is not None:
                                test_result["error"] = error.text
                            result["tests"].append(test_result)
                    break
                except Exception:
                    pass

        elif framework == "jest":
            # Parse Jest JSON output
            import json
            for line in stdout.split("\n"):
                if line.startswith("{"):
                    try:
                        data = json.loads(line)
                        if "testResults" in data:
                            for tr in data["testResults"]:
                                for tr_test in tr.get("testResults", []):
                                    result["tests"].append({
                                        "name": tr_test.get("fullName"),
                                        "passed": tr_test.get("status") == "passed",
                                        "duration": tr_test.get("duration"),
                                        "failure": tr_test.get("failureMessages", [None])[0] if tr_test.get("status") != "passed" else None,
                                    })
                            break
                    except Exception:
                        pass

        elif framework == "cargo":
            # Parse cargo test output
            for line in stdout.split("\n"):
                if "test result:" in line:
                    parts = line.split()
                    for i, p in enumerate(parts):
                        if p.isdigit():
                            # crude parsing
                            pass

        # Fallback: count pass/fail from stdout
        if not result["tests"]:
            passed = stdout.count("PASSED") + stdout.count("passed") + stdout.count("ok ")
            failed = stdout.count("FAILED") + stdout.count("failed") + stdout.count("FAIL")
            result["summary"] = {"total": passed + failed, "passed": passed, "failed": failed, "skipped": 0}

        return result


class ReadFileTool(BaseTool):
    """Read file content with project boundary protection."""

    name = "read_file"
    description = "Read a file's content from the project workspace"
    parameters_schema = {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Relative path to file from project root"},
            "project_id": {"type": "string", "description": "Project ID"},
            "encoding": {"type": "string", "default": "utf-8", "description": "File encoding"},
        },
        "required": ["file_path", "project_id"],
    }
    required_permissions = ["repo_read"]

    def execute(self, **kwargs) -> ToolResult:
        file_path = kwargs.get("file_path", "")
        project_id = kwargs.get("project_id", "")
        encoding = kwargs.get("encoding", "utf-8")

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            full_path = (Path(self.project_root) / project_id / file_path).resolve()
            project_root = Path(self.project_root).resolve()

            # Security: Ensure file is within project root
            if not str(full_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if not full_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"File not found: {file_path}",
                )

            if not full_path.is_file():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"Not a file: {file_path}",
                )

            content = full_path.read_text(encoding=encoding, errors="replace")

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={"content": content, "path": file_path, "size": len(content)},
                metadata={"project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class WriteFileTool(BaseTool):
    """Create a new file with content."""

    name = "write_file"
    description = "Create a new file with the given content"
    parameters_schema = {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Relative path to file from project root"},
            "project_id": {"type": "string", "description": "Project ID"},
            "content": {"type": "string", "description": "File content"},
            "encoding": {"type": "string", "default": "utf-8", "description": "File encoding"},
        },
        "required": ["file_path", "project_id", "content"],
    }
    required_permissions = ["repo_write"]

    def execute(self, **kwargs) -> ToolResult:
        file_path = kwargs.get("file_path", "")
        project_id = kwargs.get("project_id", "")
        content = kwargs.get("content", "")
        encoding = kwargs.get("encoding", "utf-8")

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            full_path = (Path(self.project_root) / project_id / file_path).resolve()
            project_root = Path(self.project_root).resolve()

            if not str(full_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if full_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"File already exists: {file_path} (use edit_file to modify)",
                )

            # Create parent directories
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding=encoding)

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={"path": file_path, "size": len(content), "created": True},
                metadata={"project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class EditFileTool(BaseTool):
    """Apply a unified diff patch to an existing file."""

    name = "edit_file"
    description = "Apply a unified diff patch to modify an existing file"
    parameters_schema = {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Relative path to file from project root"},
            "project_id": {"type": "string", "description": "Project ID"},
            "unified_diff": {"type": "string", "description": "Unified diff patch to apply"},
            "create_backup": {"type": "boolean", "default": True, "description": "Create backup before editing"},
        },
        "required": ["file_path", "project_id", "unified_diff"],
    }
    required_permissions = ["repo_write"]

    def __init__(self, sandbox_executor=None, project_root=None, db_manager=None):
        super().__init__(sandbox_executor, project_root)
        self.db_manager = db_manager
        self.patch_engine = FilePatchEngine(db_manager) if db_manager else FilePatchEngine(None)

    def execute(self, **kwargs) -> ToolResult:
        file_path = kwargs.get("file_path", "")
        project_id = kwargs.get("project_id", "")
        unified_diff = kwargs.get("unified_diff", "")
        create_backup = kwargs.get("create_backup", True)

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            full_path = (Path(self.project_root) / project_id / file_path).resolve()
            project_root = Path(self.project_root).resolve()

            if not str(full_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if not full_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"File not found: {file_path}",
                )

            # Apply patch using FilePatchEngine
            result = self.patch_engine.apply_patch(
                file_path=str(full_path),
                unified_diff=unified_diff,
                create_backup=create_backup,
            )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.success,
                output={
                    "path": file_path,
                    "changes": result.changes,
                    "backup_path": result.backup_path,
                },
                error=result.error,
                metadata={"project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class DeleteFileTool(BaseTool):
    """Delete a file from the project."""

    name = "delete_file"
    description = "Delete a file from the project workspace"
    parameters_schema = {
        "type": "object",
        "properties": {
            "file_path": {"type": "string", "description": "Relative path to file from project root"},
            "project_id": {"type": "string", "description": "Project ID"},
            "force": {"type": "boolean", "default": False, "description": "Force delete non-empty directories"},
        },
        "required": ["file_path", "project_id"],
    }
    required_permissions = ["repo_write"]

    def execute(self, **kwargs) -> ToolResult:
        file_path = kwargs.get("file_path", "")
        project_id = kwargs.get("project_id", "")
        force = kwargs.get("force", False)

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            full_path = (Path(self.project_root) / project_id / file_path).resolve()
            project_root = Path(self.project_root).resolve()

            if not str(full_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if not full_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"File not found: {file_path}",
                )

            if full_path.is_dir():
                if force:
                    import shutil
                    shutil.rmtree(full_path)
                else:
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error=f"Cannot delete directory without force=true: {file_path}",
                    )
            else:
                full_path.unlink()

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={"path": file_path, "deleted": True},
                metadata={"project_id": project_id},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class ListFilesTool(BaseTool):
    """List files in a directory tree."""

    name = "list_files"
    description = "List files and directories in the project workspace"
    parameters_schema = {
        "type": "object",
        "properties": {
            "directory": {"type": "string", "default": ".", "description": "Directory to list (relative to project root)"},
            "project_id": {"type": "string", "description": "Project ID"},
            "recursive": {"type": "boolean", "default": True, "description": "List recursively"},
            "pattern": {"type": "string", "description": "Glob pattern to filter (e.g., '*.py', '**/*.ts')"},
            "max_depth": {"type": "integer", "default": 10, "description": "Maximum recursion depth"},
        },
        "required": ["project_id"],
    }
    required_permissions = ["repo_read"]

    def execute(self, **kwargs) -> ToolResult:
        directory = kwargs.get("directory", ".")
        project_id = kwargs.get("project_id", "")
        recursive = kwargs.get("recursive", True)
        pattern = kwargs.get("pattern")
        max_depth = kwargs.get("max_depth", 10)

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            full_path = (Path(self.project_root) / project_id / directory).resolve()
            project_root = Path(self.project_root).resolve()

            if not str(full_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if not full_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"Directory not found: {directory}",
                )

            files = []
            if recursive:
                for item in full_path.rglob(pattern or "*"):
                    if max_depth and len(item.relative_to(full_path).parts) > max_depth:
                        continue
                    rel = item.relative_to(project_root / project_id)
                    files.append({
                        "path": str(rel),
                        "name": item.name,
                        "is_dir": item.is_dir(),
                        "size": item.stat().st_size if item.is_file() else None,
                        "modified": item.stat().st_mtime,
                    })
            else:
                for item in full_path.iterdir():
                    rel = item.relative_to(project_root / project_id)
                    files.append({
                        "path": str(rel),
                        "name": item.name,
                        "is_dir": item.is_dir(),
                        "size": item.stat().st_size if item.is_file() else None,
                        "modified": item.stat().st_mtime,
                    })

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={"files": files, "count": len(files)},
                metadata={"project_id": project_id, "directory": directory},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class GrepSearchTool(BaseTool):
    """Search for patterns in files using regex."""

    name = "grep_search"
    description = "Search for regex patterns in project files"
    parameters_schema = {
        "type": "object",
        "properties": {
            "pattern": {"type": "string", "description": "Regex pattern to search for"},
            "project_id": {"type": "string", "description": "Project ID"},
            "file_pattern": {"type": "string", "description": "File pattern filter (e.g., '*.py', '*.ts')"},
            "case_sensitive": {"type": "boolean", "default": True, "description": "Case sensitive search"},
            "max_results": {"type": "integer", "default": 100, "description": "Maximum results"},
        },
        "required": ["pattern", "project_id"],
    }
    required_permissions = ["repo_read"]

    def execute(self, **kwargs) -> ToolResult:
        pattern = kwargs.get("pattern", "")
        project_id = kwargs.get("project_id", "")
        file_pattern = kwargs.get("file_pattern")
        case_sensitive = kwargs.get("case_sensitive", True)
        max_results = kwargs.get("max_results", 100)

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            project_path = (Path(self.project_root) / project_id).resolve()
            project_root = Path(self.project_root).resolve()

            if not str(project_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if not project_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"Project not found: {project_id}",
                )

            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(pattern, flags)

            matches = []
            count = 0

            # Find files to search
            search_files = project_path.rglob(file_pattern) if file_pattern else project_path.rglob("*")

            for file_path in search_files:
                if count >= max_results:
                    break
                if not file_path.is_file():
                    continue
                try:
                    content = file_path.read_text(encoding="utf-8", errors="replace")
                    for i, line in enumerate(content.splitlines(), 1):
                        if regex.search(line):
                            rel = file_path.relative_to(project_root / project_id)
                            matches.append({
                                "file": str(rel),
                                "line": i,
                                "content": line[:200],
                                "match": regex.search(line).group() if regex.search(line) else None,
                            })
                            count += 1
                            if count >= max_results:
                                break
                except Exception:
                    continue

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output={"matches": matches, "count": len(matches)},
                metadata={"project_id": project_id, "pattern": pattern},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class GitOpsTool(BaseTool):
    """Git operations: status, diff, commit, branch, log."""

    name = "git_ops"
    description = "Execute Git operations in the project workspace"
    parameters_schema = {
        "type": "object",
        "properties": {
            "operation": {"type": "string", "enum": ["status", "diff", "commit", "branch", "log", "checkout", "push", "pull"], "description": "Git operation to perform"},
            "project_id": {"type": "string", "description": "Project ID"},
            "message": {"type": "string", "description": "Commit message (for commit operation)"},
            "branch_name": {"type": "string", "description": "Branch name (for checkout/branch operations)"},
            "file_paths": {"type": "array", "items": {"type": "string"}, "description": "Files to stage (for commit)"},
            "args": {"type": "string", "description": "Additional git arguments"},
        },
        "required": ["operation", "project_id"],
    }
    required_permissions = ["repo_write", "git_ops"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)
        self.git_engine = GitManagementEngine()

    def execute(self, **kwargs) -> ToolResult:
        operation = kwargs.get("operation", "")
        project_id = kwargs.get("project_id", "")
        message = kwargs.get("message", "")
        branch_name = kwargs.get("branch_name", "")
        file_paths = kwargs.get("file_paths", [])
        args = kwargs.get("args", "")

        if not self.project_root:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Project root not configured",
            )

        try:
            project_path = (Path(self.project_root) / project_id).resolve()
            project_root = Path(self.project_root).resolve()

            if not str(project_path).startswith(str(project_root)):
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error="Path traversal attempt blocked",
                )

            if not project_path.exists():
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"Project not found: {project_id}",
                )

            if operation == "status":
                result = self.git_engine.get_status(str(project_path))
            elif operation == "diff":
                result = self.git_engine.get_diff(str(project_path), file_paths)
            elif operation == "commit":
                if not message:
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error="Commit message required",
                    )
                result = self.git_engine.commit(str(project_path), message, file_paths)
            elif operation == "branch":
                if branch_name:
                    result = self.git_engine.create_branch(str(project_path), branch_name)
                else:
                    result = self.git_engine.list_branches(str(project_path))
            elif operation == "log":
                result = self.git_engine.get_log(str(project_path), limit=20)
            elif operation == "checkout":
                if not branch_name:
                    return ToolResult(
                        tool_id=self.name,
                        tool_name=self.name,
                        success=False,
                        error="Branch name required for checkout",
                    )
                result = self.git_engine.checkout(str(project_path), branch_name)
            elif operation == "push":
                result = self.git_engine.push(str(project_path), branch_name)
            elif operation == "pull":
                result = self.git_engine.pull(str(project_path))
            else:
                return ToolResult(
                    tool_id=self.name,
                    tool_name=self.name,
                    success=False,
                    error=f"Unknown operation: {operation}",
                )

            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=result.success,
                output=result.output,
                error=result.error,
                metadata={"project_id": project_id, "operation": operation},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


# Register core tools
def register_core_tools(sandbox_executor=None, project_root=None, indexing_pipeline=None):
    """Register all core engineering tools."""
    tool_registry.register(
        RepoSearchTool(sandbox_executor, project_root, indexing_pipeline),
        departments=["dept-engineering", "dept-ai-research", "dept-data", "dept-operations"],
        skills=["code_analysis", "system_architecture", "repo_search"],
    )
    tool_registry.register(
        ASTSymbolsTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-ai-research", "dept-operations"],
        skills=["code_analysis", "ast_symbols"],
    )
    tool_registry.register(
        BuildCheckTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-operations"],
        skills=["build_check", "ci_cd"],
    )
    tool_registry.register(
        TestRunnerTool(sandbox_executor, project_root),
        departments=["dept-qa", "dept-engineering"],
        skills=["test_runner", "regression_testing", "api_verification"],
    )
    tool_registry.register(
        ReadFileTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-ai-research", "dept-data", "dept-operations", "dept-qa", "dept-security"],
        skills=["file_read"],
    )
    tool_registry.register(
        WriteFileTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-ai-research", "dept-operations", "dept-product-design"],
        skills=["file_write"],
    )
    tool_registry.register(
        EditFileTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-ai-research", "dept-operations", "dept-product-design"],
        skills=["file_edit"],
    )
    tool_registry.register(
        DeleteFileTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-operations"],
        skills=["file_delete"],
    )
    tool_registry.register(
        ListFilesTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-ai-research", "dept-data", "dept-operations", "dept-qa", "dept-security"],
        skills=["file_list"],
    )
    tool_registry.register(
        GrepSearchTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-ai-research", "dept-data", "dept-operations", "dept-qa", "dept-security"],
        skills=["grep_search"],
    )
    tool_registry.register(
        GitOpsTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-operations"],
        skills=["git_status", "git_diff", "git_commit", "git_branch", "git_log"],
    )