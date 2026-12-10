#!/usr/bin/env python3
"""
TEST D: Build and evaluate an ML pipeline (RAG, embeddings, vector DB).

This test validates the autonomous workforce can:
1. Design an ML pipeline for a specific use case
2. Implement RAG with embeddings and vector database
3. Run benchmarks and evaluate model performance
4. Document the pipeline and results
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.autonomous.project_builder import UnifiedProjectBuilder, ProjectSpec, ProjectType
from backend.execution.sandbox import SandboxManager, ResourceLimits
from backend.tools.registry import tool_registry


async def run_test_d():
    """Run TEST D: Build and evaluate an ML pipeline."""

    print("=" * 60)
    print("TEST D: Build and evaluate an ML pipeline (RAG, embeddings, vector DB)")
    print("=" * 60)

    sandbox_manager = SandboxManager()
    default_limits = ResourceLimits()
    sandbox = sandbox_manager.get_sandbox("test-d", default_limits)

    project_builder = UnifiedProjectBuilder(
        sandbox_executor=sandbox,
        project_root="/tmp/neuron-test-projects",
        tool_registry=tool_registry,
    )

    spec = ProjectSpec(
        name="ML Pipeline: Document QA System",
        description="""
        Build a Retrieval-Augmented Generation (RAG) system for document Q&A:
        - Ingest PDF/text documents into vector database
        - Generate embeddings using sentence-transformers
        - Implement semantic search with vector similarity
        - Build RAG pipeline with LLM for answer generation
        - Evaluate with benchmark questions
        - Compare embedding models (all-MiniLM-L6-v2 vs all-mpnet-base-v2)
        """,
        project_type=ProjectType.AI_ML_PIPELINE,
        requirements={
            "data_ingestion": {
                "formats": ["pdf", "txt", "md"],
                "chunking": "semantic",
                "chunk_size": 512,
                "chunk_overlap": 50,
            },
            "embeddings": {
                "models": ["all-MiniLM-L6-v2", "all-mpnet-base-v2"],
                "vector_db": "chromadb",
                "collection_name": "documents",
            },
            "rag_pipeline": {
                "llm": "local_llm_or_api",
                "retrieval_k": 5,
                "prompt_template": "context_based_qa",
            },
            "evaluation": {
                "benchmark_questions": 20,
                "metrics": ["accuracy", "relevance", "latency"],
                "comparison": "embedding_models",
            },
        },
        acceptance_criteria=[
            "Documents ingested and chunked correctly",
            "Embeddings generated for both models",
            "Vector database populated with collections",
            "RAG pipeline returns relevant answers",
            "Benchmark evaluation completed",
            "Embedding model comparison documented",
            "Latency measurements recorded",
        ],
    )

    print(f"\nProject: {spec.name}")
    print(f"Type: {spec.project_type.value}")

    print("\n" + "-" * 60)
    print("Starting Unified Project Builder...")
    print("-" * 60)

    try:
        result = await project_builder.build_project(spec)

        print("\n" + "=" * 60)
        print("TEST D RESULT")
        print("=" * 60)
        print(f"Status: {result.status.value}")
        print(f"Project ID: {result.project_id}")
        print(f"Duration: {result.duration_seconds:.1f}s")
        print(f"Phases Completed: {len(result.phases_completed)}/10")

        if result.errors:
            print(f"\nErrors ({len(result.errors)}):")
            for error in result.errors:
                print(f"  - {error}")

        success = result.status.value == "completed"
        print("\n" + "=" * 60)
        if success:
            print("✅ TEST D PASSED")
        else:
            print("❌ TEST D FAILED")
        print("=" * 60)

        return success

    except Exception as e:
        print(f"\n❌ TEST D FAILED with exception: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test_d())
    sys.exit(0 if success else 1)