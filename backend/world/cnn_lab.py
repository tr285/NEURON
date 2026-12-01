"""Deterministic 2D CNN pipeline inspector for NEURON Neural Model Lab."""

from __future__ import annotations

import math
from typing import Any

KERNELS: dict[str, list[list[float]]] = {
    "sobel_x": [
        [-1.0, 0.0, 1.0],
        [-2.0, 0.0, 2.0],
        [-1.0, 0.0, 1.0],
    ],
    "sobel_y": [
        [-1.0, -2.0, -1.0],
        [0.0, 0.0, 0.0],
        [1.0, 2.0, 1.0],
    ],
    "laplacian": [
        [0.0, -1.0, 0.0],
        [-1.0, 4.0, -1.0],
        [0.0, -1.0, 0.0],
    ],
}


def _demo_grid(size: int = 16) -> list[list[float]]:
    grid = [[0.0 for _ in range(size)] for _ in range(size)]
    for r in range(3, size - 3):
        for c in range(3, size - 3):
            if r in {3, size - 4} or c in {3, size - 4} or r == c:
                grid[r][c] = 1.0
    return grid


def _conv2d_valid(grid: list[list[float]], kernel: list[list[float]]) -> list[list[float]]:
    h = len(grid)
    w = len(grid[0]) if h else 0
    kh = len(kernel)
    kw = len(kernel[0]) if kh else 0
    out_h = max(0, h - kh + 1)
    out_w = max(0, w - kw + 1)
    out: list[list[float]] = []
    for r in range(out_h):
        row: list[float] = []
        for c in range(out_w):
            acc = 0.0
            for kr in range(kh):
                for kc in range(kw):
                    acc += grid[r + kr][c + kc] * kernel[kr][kc]
            row.append(round(acc, 4))
        out.append(row)
    return out


def _relu(grid: list[list[float]]) -> list[list[float]]:
    return [[round(max(0.0, v), 4) for v in row] for row in grid]


def _maxpool2x2(grid: list[list[float]]) -> list[list[float]]:
    h = len(grid)
    w = len(grid[0]) if h else 0
    out: list[list[float]] = []
    for r in range(0, h - 1, 2):
        row: list[float] = []
        for c in range(0, w - 1, 2):
            row.append(max(grid[r][c], grid[r][c + 1], grid[r + 1][c], grid[r + 1][c + 1]))
        out.append(row)
    return out


def _softmax(logits: list[float]) -> list[float]:
    if not logits:
        return []
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps) or 1.0
    return [round(e / s, 4) for e in exps]


def inspect_cnn_pipeline(
    matrix: list[list[float]] | None = None,
    label: str = "demonstration_pattern",
) -> dict[str, Any]:
    """Run an actual 2D Conv -> ReLU -> MaxPool -> Flatten -> Dense -> Softmax pass."""
    is_demo = matrix is None
    grid = matrix if matrix is not None else _demo_grid(16)
    h = len(grid)
    w = len(grid[0]) if h else 0

    feature_maps: dict[str, list[list[float]]] = {}
    pooled_maps: dict[str, list[list[float]]] = {}
    flattened: list[float] = []

    for kname, kernel in KERNELS.items():
        conv = _conv2d_valid(grid, kernel)
        act = _relu(conv)
        pool = _maxpool2x2(act)
        feature_maps[kname] = act
        pooled_maps[kname] = pool
        for row in pool:
            flattened.extend(row)

    # Deterministic 3-class linear projection over pooled energy
    f_len = max(1, len(flattened))
    third = max(1, f_len // 3)
    logits = [
        round(sum(flattened[:third]) / third, 4),
        round(sum(flattened[third : 2 * third]) / third, 4),
        round(sum(flattened[2 * third :]) / max(1, f_len - 2 * third), 4),
    ]
    probs = _softmax(logits)
    classes = ["vertical_edges", "horizontal_edges", "diagonal_structure"]

    return {
        "mode": "demonstration" if is_demo else "user_matrix",
        "disclaimer": (
            "Demonstration mode: computed with deterministic Sobel/Laplacian 2D convolutions (not a pretrained classifier)."
            if is_demo
            else "Computed directly from user-supplied pixel matrix using deterministic 2D convolutions."
        ),
        "input_label": label,
        "input_shape": [h, w],
        "input_grid": grid,
        "layers": [
            {"name": "Input", "type": "input", "shape": [h, w, 1]},
            {"name": "Conv2D + ReLU", "type": "conv2d", "filters": len(KERNELS), "kernel_size": [3, 3], "shape": [max(0, h - 2), max(0, w - 2), len(KERNELS)]},
            {"name": "MaxPool2D", "type": "maxpool2d", "pool_size": [2, 2], "shape": [max(0, (h - 2) // 2), max(0, (w - 2) // 2), len(KERNELS)]},
            {"name": "Flatten", "type": "flatten", "shape": [len(flattened)]},
            {"name": "Dense + Softmax", "type": "dense", "shape": [len(classes)]},
        ],
        "feature_maps": feature_maps,
        "pooled_maps": pooled_maps,
        "flattened_length": len(flattened),
        "logits": logits,
        "predictions": [
            {"label": cls, "probability": prob}
            for cls, prob in zip(classes, probs)
        ],
    }
