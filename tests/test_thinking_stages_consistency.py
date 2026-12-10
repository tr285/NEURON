"""Consistency test ensuring backend and frontend thinking-stage definitions agree.

This test is the enforcement mechanism for Phase G acceptance criterion 1:
"Canonical thinking stages are consistent."

It loads the backend canonical definition and the frontend TypeScript mirror,
then asserts they cannot silently disagree about stage order, labels, gate
stages, execution stages, or legal transitions.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from backend.cognitive.thinking_stages import (  # noqa: E402
    EXECUTION_STAGES,
    GATE_STAGES,
    LEGAL_FORWARD,
    RECOVERY_TRANSITIONS,
    STAGE_INDEX,
    STAGE_LABELS,
    STAGE_ORDER,
    ThinkingStage,
    serialize_for_frontend,
    validate_stage_order,
)


def _extract_frontend_constants() -> dict:
    """Parse the frontend thinkingStages.ts file to extract its constants.

    Uses a lightweight regex-based parser (no Node/TS dependency) so this test
    runs in pure Python CI.
    """
    ts_path = REPO_ROOT / "apps" / "desktop" / "src" / "lib" / "thinkingStages.ts"
    text = ts_path.read_text(encoding="utf-8")

    def _extract_array(name: str) -> list[str]:
        pattern = rf"export const {name}: (?:ThinkingStage|string)\[\] = (\[[^\]]*\]);"
        m = re.search(pattern, text)
        assert m, f"Could not find frontend constant {name}"
        raw = m.group(1)
        return [x.strip().strip('"').strip("'") for x in raw.strip("[]").split(",") if x.strip()]

    def _extract_record(name: str) -> dict[str, str]:
        pattern = rf"export const {name}: Record<ThinkingStage, string> = (\{{[^}}]*\}});"
        m = re.search(pattern, text)
        assert m, f"Could not find frontend constant {name}"
        raw = m.group(1)
        result: dict[str, str] = {}
        for pair in re.findall(r'(\w+):\s*"([^"]*)"', raw):
            result[pair[0]] = pair[1]
        return result

    stage_order = _extract_array("STAGE_ORDER")
    stage_labels = _extract_record("STAGE_LABELS")
    gate_stages = _extract_array("GATE_STAGES")
    recovery = _extract_array("RECOVERY_TRANSITIONS")

    # Legal forward: parse the object literal
    lf_pattern = r"export const LEGAL_FORWARD: Record<ThinkingStage, ThinkingStage\[\]> = (\{[^}]*(\{[^}]*\}[^}]*)*});"
    lf_m = re.search(lf_pattern, text, re.DOTALL)
    assert lf_m, "Could not find frontend LEGAL_FORWARD"
    legal_forward: dict[str, list[str]] = {}
    for key_match in re.finditer(r'(\w+):\s*\[([^\]]*)\]', lf_m.group(1)):
        key = key_match.group(1)
        values = [v.strip().strip('"').strip("'") for v in key_match.group(2).split(",") if v.strip()]
        legal_forward[key] = values

    return {
        "stage_order": stage_order,
        "stage_labels": stage_labels,
        "gate_stages": gate_stages,
        "recovery_transitions": recovery,
        "legal_forward": legal_forward,
    }


def test_backend_stage_order_is_valid() -> None:
    """The backend canonical definition must be internally consistent."""
    problems = validate_stage_order()
    assert problems == [], f"Backend stage order invalid: {problems}"


def test_backend_has_exactly_nine_stages() -> None:
    assert len(STAGE_ORDER) == 9
    assert len(STAGE_INDEX) == 9
    assert len(STAGE_LABELS) == 9


def test_frontend_and_backend_stage_order_match() -> None:
    """Frontend STAGE_ORDER must equal backend STAGE_ORDER values."""
    frontend = _extract_frontend_constants()
    backend_order = [s.value for s in STAGE_ORDER]
    assert frontend["stage_order"] == backend_order, (
        f"Frontend stage order {frontend['stage_order']} != backend {backend_order}"
    )


def test_frontend_and_backend_labels_match() -> None:
    frontend = _extract_frontend_constants()
    backend_labels = {s.value: STAGE_LABELS[s] for s in STAGE_ORDER}
    assert frontend["stage_labels"] == backend_labels, (
        f"Frontend labels {frontend['stage_labels']} != backend {backend_labels}"
    )


def test_frontend_and_backend_gate_stages_match() -> None:
    frontend = _extract_frontend_constants()
    backend_gates = [s.value for s in GATE_STAGES]
    assert sorted(frontend["gate_stages"]) == sorted(backend_gates), (
        f"Frontend gate stages {frontend['gate_stages']} != backend {backend_gates}"
    )


def test_frontend_and_backend_legal_forward_match() -> None:
    frontend = _extract_frontend_constants()
    backend_forward = {
        k: [v.value for v in vs] for k, vs in LEGAL_FORWARD.items()
    }
    assert frontend["legal_forward"] == backend_forward, (
        f"Frontend legal_forward {frontend['legal_forward']} != backend {backend_forward}"
    )


def test_frontend_and_backend_recovery_match() -> None:
    frontend = _extract_frontend_constants()
    backend_recovery = list(RECOVERY_TRANSITIONS)
    assert sorted(frontend["recovery_transitions"]) == sorted(backend_recovery), (
        f"Frontend recovery {frontend['recovery_transitions']} != backend {backend_recovery}"
    )


def test_serialize_for_frontend_is_json_serializable() -> None:
    """The snapshot the frontend consumes must round-trip through JSON."""
    payload = serialize_for_frontend()
    text = json.dumps(payload)
    loaded = json.loads(text)
    assert loaded["stage_order"] == [s.value for s in STAGE_ORDER]
    assert loaded["gate_stages"] == ["verify", "review"]
    assert set(loaded["execution_stages"]) == {"execute", "verify", "review", "deliver"}
