"""Lightweight system and process resource monitoring for Apple Silicon / 8GB RAM."""

from __future__ import annotations

import os
import platform
import time
from dataclasses import dataclass
from pathlib import Path

import psutil


@dataclass(frozen=True)
class ResourceSnapshot:
    """Point-in-time system and NEURON process resource usage."""

    cpu_percent: float
    process_cpu_percent: float
    memory_used_mb: float
    memory_total_mb: float
    memory_percent: float
    process_memory_mb: float
    disk_free_gb: float
    disk_total_gb: float
    database_size_bytes: int
    uptime_seconds: float
    architecture: str
    os_version: str


class ResourceMonitor:
    """Non-blocking, low-overhead resource monitor using psutil."""

    def __init__(self, data_dir: Path) -> None:
        self._start_time = time.monotonic()
        self._process = psutil.Process(os.getpid())
        self._data_dir = data_dir
        # Prime cpu_percent so subsequent non-blocking calls return meaningful deltas
        psutil.cpu_percent(interval=None)
        self._process.cpu_percent(interval=None)

    def snapshot(self, database_size_bytes: int) -> ResourceSnapshot:
        """Capture current system and process metrics without blocking."""
        vm = psutil.virtual_memory()
        proc_mem = self._process.memory_info()
        disk_target = self._data_dir if self._data_dir.exists() else Path("/")
        disk = psutil.disk_usage(str(disk_target))

        return ResourceSnapshot(
            cpu_percent=round(float(psutil.cpu_percent(interval=None)), 1),
            process_cpu_percent=round(float(self._process.cpu_percent(interval=None)), 1),
            memory_used_mb=round(vm.used / (1024 * 1024), 1),
            memory_total_mb=round(vm.total / (1024 * 1024), 1),
            memory_percent=round(float(vm.percent), 1),
            process_memory_mb=round(proc_mem.rss / (1024 * 1024), 2),
            disk_free_gb=round(disk.free / (1024 * 1024 * 1024), 2),
            disk_total_gb=round(disk.total / (1024 * 1024 * 1024), 2),
            database_size_bytes=database_size_bytes,
            uptime_seconds=round(time.monotonic() - self._start_time, 1),
            architecture=platform.machine(),
            os_version=platform.mac_ver()[0] or platform.release(),
        )
