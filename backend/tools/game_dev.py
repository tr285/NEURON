"""Game Development Tools for Autonomous Game Dev Employees."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from backend.tools.registry import BaseTool, ToolResult, tool_registry


class GameEngineDetector:
    """Detect available game engines on the system."""

    @staticmethod
    def detect_godot() -> dict[str, Any]:
        """Detect Godot installation."""
        godot_paths = [
            "/Applications/Godot.app/Contents/MacOS/Godot",
            "/Applications/Godot_mono.app/Contents/MacOS/Godot_mono",
            "/opt/homebrew/bin/godot",
            "/usr/local/bin/godot",
            shutil.which("godot"),
        ]
        for path in godot_paths:
            if path and Path(path).exists():
                try:
                    result = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        return {"found": True, "path": path, "version": result.stdout.strip()}
                except Exception:
                    pass
        return {"found": False}

    @staticmethod
    def detect_unity() -> dict[str, Any]:
        """Detect Unity installation."""
        unity_paths = [
            "/Applications/Unity/Hub/Editor",
            "/Applications/Unity",
        ]
        for base in unity_paths:
            base_path = Path(base)
            if base_path.exists():
                for version_dir in base_path.iterdir():
                    if version_dir.is_dir():
                        editor = version_dir / "Unity.app" / "Contents" / "MacOS" / "Unity"
                        if editor.exists():
                            try:
                                result = subprocess.run([str(editor), "-version"], capture_output=True, text=True, timeout=10)
                                if result.returncode == 0:
                                    return {"found": True, "path": str(editor), "version": result.stdout.strip()}
                            except Exception:
                                pass
        return {"found": False}

    @staticmethod
    def detect_unreal() -> dict[str, Any]:
        """Detect Unreal Engine installation."""
        unreal_paths = [
            Path.home() / "UnrealEngine",
            Path("/Users/Shared/Epic Games/UE_5.0"),
            Path("/Users/Shared/Epic Games/UE_5.1"),
            Path("/Users/Shared/Epic Games/UE_5.2"),
            Path("/Users/Shared/Epic Games/UE_5.3"),
            Path("/Users/Shared/Epic Games/UE_5.4"),
        ]
        for base in unreal_paths:
            ubt = base / "Engine" / "Build" / "BatchFiles" / "RunUAT.sh"
            if ubt.exists():
                return {"found": True, "path": str(base), "uat": str(ubt)}
        return {"found": False}

    @staticmethod
    def detect_blender() -> dict[str, Any]:
        """Detect Blender installation."""
        blender_paths = [
            "/Applications/Blender.app/Contents/MacOS/Blender",
            "/opt/homebrew/bin/blender",
            "/usr/local/bin/blender",
            shutil.which("blender"),
        ]
        for path in blender_paths:
            if path and Path(path).exists():
                try:
                    result = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=10)
                    if result.returncode == 0:
                        return {"found": True, "path": path, "version": result.stdout.strip()}
                except Exception:
                    pass
        return {"found": False}

    @classmethod
    def detect_all(cls) -> dict[str, Any]:
        """Detect all game engines."""
        return {
            "godot": cls.detect_godot(),
            "unity": cls.detect_unity(),
            "unreal": cls.detect_unreal(),
            "blender": cls.detect_blender(),
        }


class GameEngineDetectorTool(BaseTool):
    """Detect available game engines on the system."""

    name = "game_engine_detect"
    description = "Detect installed game engines (Godot, Unity, Unreal, Blender) and their versions"
    parameters_schema = {
        "type": "object",
        "properties": {},
        "required": [],
    }
    required_permissions = ["tool_execute"]

    def execute(self, **kwargs) -> ToolResult:
        try:
            result = GameEngineDetector.detect_all()
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=True,
                output=result,
                metadata={},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class GodotBuildTool(BaseTool):
    """Build Godot projects headlessly."""

    name = "godot_build"
    description = "Build Godot project for specified platform (headless export)"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "project_path": {"type": "string", "description": "Path to Godot project (contains project.godot)"},
            "platform": {"type": "string", "enum": ["linux", "windows", "macos", "web", "android", "ios"], "default": "linux"},
            "export_preset": {"type": "string", "description": "Export preset name from export_presets.cfg"},
            "output_path": {"type": "string", "description": "Output path for build"},
            "timeout_seconds": {"type": "integer", "default": 300},
        },
        "required": ["project_id", "project_path"],
    }
    required_permissions = ["build_execute"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        project_path = kwargs.get("project_path", "")
        platform = kwargs.get("platform", "linux")
        export_preset = kwargs.get("export_preset")
        output_path = kwargs.get("output_path")
        timeout = kwargs.get("timeout_seconds", 300)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        # Find Godot
        detector = GameEngineDetector()
        godot_info = detector.detect_godot()
        if not godot_info["found"]:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Godot not found on system",
            )

        godot_path = godot_info["path"]

        # Build command
        if export_preset:
            cmd = [godot_path, "--headless", "--export", export_preset, output_path or f"build/{platform}/game"]
        else:
            # Try to auto-detect preset
            cmd = [godot_path, "--headless", "--export", platform, output_path or f"build/{platform}/game"]

        try:
            result = self.sandbox.execute(
                " ".join(cmd),
                working_dir=project_path,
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
                metadata={"platform": platform, "godot_version": godot_info.get("version")},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class UnityBuildTool(BaseTool):
    """Build Unity projects in batch mode."""

    name = "unity_build"
    description = "Build Unity project in batch mode for specified platform"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "project_path": {"type": "string", "description": "Path to Unity project"},
            "platform": {"type": "string", "enum": ["StandaloneLinux64", "StandaloneWindows64", "StandaloneOSX", "WebGL", "Android", "iOS"], "default": "StandaloneLinux64"},
            "output_path": {"type": "string", "description": "Output path for build"},
            "execute_method": {"type": "string", "description": "Custom build script method (e.g., 'BuildScript.PerformBuild')"},
            "timeout_seconds": {"type": "integer", "default": 600},
        },
        "required": ["project_id", "project_path"],
    }
    required_permissions = ["build_execute"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        project_path = kwargs.get("project_path", "")
        platform = kwargs.get("platform", "StandaloneLinux64")
        output_path = kwargs.get("output_path")
        execute_method = kwargs.get("execute_method")
        timeout = kwargs.get("timeout_seconds", 600)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        detector = GameEngineDetector()
        unity_info = detector.detect_unity()
        if not unity_info["found"]:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Unity not found on system",
            )

        unity_path = unity_info["path"]

        if execute_method:
            cmd = [unity_path, "-batchmode", "-quit", "-projectPath", project_path, "-executeMethod", execute_method]
        else:
            cmd = [
                unity_path, "-batchmode", "-quit",
                "-projectPath", project_path,
                "-buildTarget", platform,
            ]
            if output_path:
                cmd.extend(["-outputPath", output_path])

        try:
            result = self.sandbox.execute(
                " ".join(cmd),
                working_dir=project_path,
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
                metadata={"platform": platform, "unity_version": unity_info.get("version")},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


class BlenderTool(BaseTool):
    """Run Blender Python scripts for asset pipeline automation."""

    name = "blender_script"
    description = "Execute Blender Python script for 3D asset processing, validation, or export"
    parameters_schema = {
        "type": "object",
        "properties": {
            "project_id": {"type": "string", "description": "Project ID"},
            "script_path": {"type": "string", "description": "Path to Blender Python script"},
            "script_args": {"type": "array", "items": {"type": "string"}, "default": [], "description": "Arguments to pass to script"},
            "blend_file": {"type": "string", "description": "Optional .blend file to open"},
            "timeout_seconds": {"type": "integer", "default": 300},
        },
        "required": ["project_id", "script_path"],
    }
    required_permissions = ["build_execute"]

    def __init__(self, sandbox_executor=None, project_root=None):
        super().__init__(sandbox_executor, project_root)

    def execute(self, **kwargs) -> ToolResult:
        project_id = kwargs.get("project_id", "")
        script_path = kwargs.get("script_path", "")
        script_args = kwargs.get("script_args", [])
        blend_file = kwargs.get("blend_file")
        timeout = kwargs.get("timeout_seconds", 300)

        if not self.sandbox:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Sandbox executor not available",
            )

        detector = GameEngineDetector()
        blender_info = detector.detect_blender()
        if not blender_info["found"]:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error="Blender not found on system",
            )

        blender_path = blender_info["path"]

        cmd = [blender_path, "--background", "--python", script_path]
        if blend_file:
            cmd.insert(2, blend_file)
        if script_args:
            cmd.append("--")
            cmd.extend(script_args)

        try:
            result = self.sandbox.execute(
                " ".join(cmd),
                working_dir=".",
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
                metadata={"blender_version": blender_info.get("version")},
            )
        except Exception as e:
            return ToolResult(
                tool_id=self.name,
                tool_name=self.name,
                success=False,
                error=str(e),
            )


def register_game_dev_tools(sandbox_executor=None, project_root=None):
    """Register all game development tools."""
    tool_registry.register(
        GameEngineDetectorTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-product-design"],
        skills=["game_dev", "godot", "unity", "unreal", "blender"],
    )
    tool_registry.register(
        GodotBuildTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-product-design"],
        skills=["game_dev", "godot", "ci_cd"],
    )
    tool_registry.register(
        UnityBuildTool(sandbox_executor, project_root),
        departments=["dept-engineering", "dept-product-design"],
        skills=["game_dev", "unity", "ci_cd"],
    )
    tool_registry.register(
        BlenderTool(sandbox_executor, project_root),
        departments=["dept-product-design"],
        skills=["3d_asset_design", "blender", "game_dev"],
    )