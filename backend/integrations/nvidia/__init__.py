"""NVIDIA NIM direct inference & MCP integration for NEURON."""

from backend.integrations.nvidia.client import (
    NVIDIA_BASE_URL,
    NvidiaAuthError,
    NvidiaError,
    NvidiaNIMClient,
    NvidiaNetworkError,
    NvidiaRateLimitError,
    NvidiaValidationError,
    redact_secret,
)
from backend.integrations.nvidia.registry import NvidiaModelMetadata, NvidiaModelRegistry

__all__ = [
    "NVIDIA_BASE_URL",
    "NvidiaAuthError",
    "NvidiaError",
    "NvidiaModelMetadata",
    "NvidiaModelRegistry",
    "NvidiaNIMClient",
    "NvidiaNetworkError",
    "NvidiaRateLimitError",
    "NvidiaValidationError",
    "redact_secret",
]
