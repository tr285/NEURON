"""Core Software Engineering Tools for Autonomous Employees."""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from backend.tools.registry import BaseTool, ToolResult, tool_registry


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