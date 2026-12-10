#!/usr/bin/env python3
"""
TEST E: AI/Data Pipeline - Model Router & RAG
Tests AI and data tools for model routing, RAG pipeline, and benchmarks.
"""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "/Users/tukaramgore/Projects/NEURON/backend")

from execution.sandbox import SandboxManager, ResourceLimits
from tools.registry import ToolRegistry
from tools.ai_data import ModelRouterTool, BenchmarkRunnerTool, RAGPipelineTool, DataPipelineTool


async def test_e_ai_data_pipeline():
    """Test E: AI/Data Pipeline for model routing and RAG."""
    print("=" * 60)
    print("TEST E: AI/Data Pipeline - Model Router & RAG")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir) / "ai_pipeline"
        project_root.mkdir()

        # Create sample documents for RAG
        docs_dir = project_root / "documents"
        docs_dir.mkdir()

        documents = [
            {"id": "doc1", "title": "NEURON Architecture Overview", "content": "NEURON is a modular AI operating system designed for autonomous software engineering. It features a 120-agent workforce across 12 departments on 11 floors."},
            {"id": "doc2", "title": "Autonomous Execution Engine", "content": "The execution engine provides sandboxed code execution with resource limits. It supports Python, Node.js, and shell commands with CPU, memory, and disk quotas."},
            {"id": "doc3", "title": "Tool Registry System", "content": "NEURON's tool registry manages 20+ tools across categories: core engineering, security, game dev, cloud/DevOps, and AI/data. Each tool runs in isolated sandboxes."},
            {"id": "doc4", "title": "Planning Engine", "content": "The 13-phase planning engine decomposes complex objectives into executable tasks. It uses cognitive models for reasoning and validation."},
            {"id": "doc5", "title": "Living World Visualization", "content": "The 3D Living World visualizes real-time agent activity across the company HQ. Each floor represents a department with animated agent characters."},
        ]

        for doc in documents:
            (docs_dir / f"{doc['id']}.json").write_text(json.dumps(doc, indent=2))

        print(f"\nProject created at: {project_root}")

        limits = ResourceLimits(cpu_time=60, memory_mb=1024, disk_mb=500)
        sandbox = SandboxManager(limits)
        registry = ToolRegistry()

        # Note: These tools require model_router and db_manager which may not be available in test
        # We'll test the tool registration and basic structure
        registry.register(ModelRouterTool(sandbox))
        registry.register(BenchmarkRunnerTool(sandbox))
        registry.register(RAGPipelineTool(sandbox))
        registry.register(DataPipelineTool(sandbox))

        print("\n--- Step 1: Model Router Tool ---")
        model_tool = registry.get("model_router")
        result = await model_tool.execute({
            "prompt": "Explain NEURON's architecture in one sentence",
            "complexity": "simple",
            "max_tokens": 100
        })
        print(f"Model router: {json.dumps(result, indent=2)}")

        print("\n--- Step 2: Benchmark Runner ---")
        bench_tool = registry.get("benchmark_runner")
        result = await bench_tool.execute({
            "benchmark_type": "inference",
            "models": ["local:llama-3.2-1b"],
            "prompts": ["Test prompt 1", "Test prompt 2"],
            "iterations": 1
        })
        print(f"Benchmark runner: {json.dumps(result, indent=2)}")

        print("\n--- Step 3: RAG Pipeline ---")
        rag_tool = registry.get("rag_pipeline")
        result = await rag_tool.execute({
            "operation": "ingest",
            "documents_dir": str(docs_dir),
            "chunk_size": 512,
            "chunk_overlap": 50
        })
        print(f"RAG pipeline (ingest): {json.dumps(result, indent=2)}")

        result = await rag_tool.execute({
            "operation": "query",
            "query": "How does NEURON execute code?",
            "top_k": 3
        })
        print(f"RAG pipeline (query): {json.dumps(result, indent=2)}")

        print("\n--- Step 4: Data Pipeline ---")
        data_tool = registry.get("data_pipeline")
        result = await data_tool.execute({
            "operation": "transform",
            "input_path": str(docs_dir),
            "transform_type": "json_to_text",
            "output_path": str(project_root / "output.txt")
        })
        print(f"Data pipeline: {json.dumps(result, indent=2)}")

    print("\n✅ TEST E COMPLETED: AI/Data pipeline executed")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_e_ai_data_pipeline())
    sys.exit(0 if success else 1)