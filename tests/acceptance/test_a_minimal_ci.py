#!/usr/bin/env python3
"""
TEST A: Minimal CI Pipeline - Greenfield Python Package
Tests the autonomous execution environment with a simple CI pipeline.
"""

import asyncio
import json
import os
import sys
import tempfile
import subprocess
from pathlib import Path

# Add backend to path
sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from execution.sandbox import SandboxManager, ResourceLimits
from tools.registry import ToolRegistry
from tools.engineering import RepoSearchTool, ASTSymbolsTool, BuildCheckTool, TestRunnerTool


async def test_a_minimal_ci_pipeline():
    """Test A: Minimal CI Pipeline for a greenfield Python package."""
    print("=" * 60)
    print("TEST A: Minimal CI Pipeline - Greenfield Python Package")
    print("=" * 60)

    # Create a temporary project directory
    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir) / "test_package"
        project_root.mkdir()

        # Create a minimal Python package structure
        (project_root / "src" / "testpkg").mkdir(parents=True)
        (project_root / "tests").mkdir()

        # Create __init__.py
        (project_root / "src" / "testpkg" / "__init__.py").write_text('__version__ = "0.1.0"\n')

        # Create main module
        (project_root / "src" / "testpkg" / "core.py").write_text('''
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b

def multiply(a: int, b: int) -> int:
    """Multiply two numbers."""
    return a * b

class Calculator:
    """Simple calculator class."""
    
    def __init__(self, initial: int = 0):
        self.value = initial
    
    def add(self, x: int) -> int:
        self.value += x
        return self.value
    
    def multiply(self, x: int) -> int:
        self.value *= x
        return self.value
''')

        # Create test file
        (project_root / "tests" / "test_core.py").write_text('''
import pytest
from testpkg.core import add, multiply, Calculator

def test_add():
    assert add(2, 3) == 5
    assert add(-1, 1) == 0
    assert add(0, 0) == 0

def test_multiply():
    assert multiply(3, 4) == 12
    assert multiply(-2, 3) == -6
    assert multiply(0, 5) == 0

def test_calculator():
    calc = Calculator(10)
    assert calc.add(5) == 15
    assert calc.multiply(2) == 30
    assert calc.add(-10) == 20
''')

        # Create pyproject.toml
        (project_root / "pyproject.toml").write_text('''
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "test-package"
version = "0.1.0"
description = "Test package for CI pipeline"
requires-python = ">=3.8"

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
''')

        # Create requirements.txt
        (project_root / "requirements.txt").write_text("pytest>=7.0.0\n")

        print(f"\nProject created at: {project_root}")
        print("Structure:")
        for f in project_root.rglob("*"):
            if f.is_file():
                print(f"  {f.relative_to(project_root)}")

        # Initialize tools
        limits = ResourceLimits(cpu_time=30, memory_mb=512, disk_mb=100)
        sandbox = SandboxManager(limits)
        registry = ToolRegistry()
        
        # Register core tools
        registry.register(RepoSearchTool(sandbox))
        registry.register(ASTSymbolsTool(sandbox))
        registry.register(BuildCheckTool(sandbox))
        registry.register(TestRunnerTool(sandbox))

        print("\n--- Step 1: Repo Search ---")
        repo_tool = registry.get("repo_search")
        result = await repo_tool.execute({
            "query": "Calculator",
            "root": str(project_root),
            "max_results": 10
        })
        print(f"Repo search results: {json.dumps(result, indent=2)}")

        print("\n--- Step 2: AST Symbols ---")
        ast_tool = registry.get("ast_symbols")
        result = await ast_tool.execute({
            "paths": [str(project_root / "src" / "testpkg" / "core.py")],
            "include_private": False
        })
        print(f"AST symbols: {json.dumps(result, indent=2)}")

        print("\n--- Step 3: Build Check ---")
        build_tool = registry.get("build_check")
        result = await build_tool.execute({
            "project_root": str(project_root),
            "check_types": False
        })
        print(f"Build check: {json.dumps(result, indent=2)}")

        print("\n--- Step 4: Test Runner ---")
        test_tool = registry.get("test_runner")
        result = await test_tool.execute({
            "project_root": str(project_root),
            "test_args": ["-v"]
        })
        print(f"Test runner: {json.dumps(result, indent=2)}")

        # Verify tests passed
        if result.get("passed", 0) > 0 and result.get("failed", 0) == 0:
            print("\n✅ TEST A PASSED: Minimal CI pipeline works!")
            return True
        else:
            print("\n❌ TEST A FAILED: Tests did not pass")
            return False


if __name__ == "__main__":
    success = asyncio.run(test_a_minimal_ci_pipeline())
    sys.exit(0 if success else 1)