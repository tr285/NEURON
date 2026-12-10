#!/usr/bin/env python3
"""
TEST C: Game Dev Asset Pipeline - Unity/Godot Project
Tests game development tools for asset optimization and scene validation.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from execution.sandbox import SandboxManager, ResourceLimits
from tools.registry import ToolRegistry
from tools.game_dev import GameEngineDetectorTool, GodotBuildTool, UnityBuildTool, BlenderTool


async def test_c_gamedev_asset_pipeline():
    """Test C: Game Dev Asset Pipeline for Unity/Godot project."""
    print("=" * 60)
    print("TEST C: Game Dev Asset Pipeline - Unity/Godot Project")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir) / "game_project"
        project_root.mkdir()

        # Create a mock Godot project structure
        (project_root / "assets" / "textures").mkdir(parents=True)
        (project_root / "assets" / "models").mkdir(parents=True)
        (project_root / "scenes").mkdir(parents=True)

        # Create mock texture files (empty for testing)
        (project_root / "assets" / "textures" / "player.png").write_text("mock png data")
        (project_root / "assets" / "textures" / "enemy.png").write_text("mock png data")
        (project_root / "assets" / "textures" / "background.jpg").write_text("mock jpg data")

        # Create mock model files
        (project_root / "assets" / "models" / "player.glb").write_text("mock glb data")
        (project_root / "assets" / "models" / "enemy.gltf").write_text("mock gltf data")

        # Create mock Godot scene files
        (project_root / "scenes" / "main.tscn").write_text('''
[gd_scene load_steps=2 format=3 uid://main]

[ext_resource type="PackedScene" uid="uid://player" path="res://scenes/player.tscn" id="1_player"]

[node name="Main" type="Node"]
main = Main

[node name="Player" instance=ExtResource("1_player")]

[node name="World" type="Node3D"]
''')

        (project_root / "scenes" / "player.tscn").write_text('''
[gd_scene load_steps=3 format=3 uid://player]

[ext_resource type="Texture2D" uid="uid://player_texture" path="res://assets/textures/player.png" id="1_texture"]
[ext_resource type="Mesh" uid="uid://player_mesh" path="res://assets/models/player.glb" id="2_mesh"]

[node name="Player" type="CharacterBody3D"]
script = null

[node name="Sprite3D" type="Sprite3D" parent="."]
texture = ExtResource("1_texture")

[node name="MeshInstance3D" type="MeshInstance3D" parent="."]
mesh = ExtResource("2_mesh")
''')

        # Create project.godot
        (project_root / "project.godot").write_text('''
[application]
config/name="Test Game"
config/icon="res://assets/textures/icon.png"

[rendering]
environment/defaults/default_environment=ExtResource("1_env")

[physics]
common/enable_pause_aware_picking=true
''')

        print(f"\nProject created at: {project_root}")

        limits = ResourceLimits(cpu_time=30, memory_mb=512, disk_mb=200)
        sandbox = SandboxManager(limits)
        registry = ToolRegistry()

        registry.register(GameEngineDetectorTool(sandbox))
        registry.register(GodotBuildTool(sandbox))
        registry.register(UnityBuildTool(sandbox))
        registry.register(BlenderTool(sandbox))

        print("\n--- Step 1: Game Engine Detector ---")
        detector_tool = registry.get("game_engine_detector")
        result = await detector_tool.execute({
            "project_root": str(project_root)
        })
        print(f"Engine detector: {json.dumps(result, indent=2)}")

        print("\n--- Step 2: Godot Build (dry-run) ---")
        godot_tool = registry.get("godot_build")
        result = await godot_tool.execute({
            "project_root": str(project_root),
            "export_preset": "Web",
            "output_dir": str(project_root / "build"),
            "dry_run": True
        })
        print(f"Godot build: {json.dumps(result, indent=2)}")

        print("\n--- Step 3: Unity Build (dry-run) ---")
        unity_tool = registry.get("unity_build")
        result = await unity_tool.execute({
            "project_root": str(project_root),
            "build_target": "WebGL",
            "output_dir": str(project_root / "build_unity"),
            "dry_run": True
        })
        print(f"Unity build: {json.dumps(result, indent=2)}")

    print("\n✅ TEST C COMPLETED: Game dev asset pipeline executed")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_c_gamedev_asset_pipeline())
    sys.exit(0 if success else 1)