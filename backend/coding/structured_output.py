"""Structured output schema, response parser, and validation for Phase 10.6."""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from backend.coding.patch_engine import FilePatchOperation

FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


class StructuredFileOperation(BaseModel):
    """Single validated file operation produced by NOVA."""

    file_path: str = Field(..., min_length=1)
    operation_type: Literal["create", "modify", "rename"]
    content: str | None = None
    new_path: str | None = None
    explanation: str = Field(default="")

    @model_validator(mode="after")
    def _validate_completeness(self) -> "StructuredFileOperation":
        clean_path = self.file_path.strip()
        if clean_path.startswith("./"):
            clean_path = clean_path[2:]
        if not clean_path or clean_path.startswith("/") or ".." in PathParts(clean_path):
            raise ValueError(f"Unsafe or invalid relative file_path: '{self.file_path}'")
        self.file_path = clean_path

        if self.operation_type in ("create", "modify"):
            if self.content is None or not self.content.strip():
                raise ValueError(
                    f"Operation '{self.operation_type}' for '{self.file_path}' is incomplete: missing non-empty 'content'."
                )
        elif self.operation_type == "rename":
            if not self.new_path or not self.new_path.strip():
                raise ValueError(
                    f"Operation 'rename' for '{self.file_path}' is incomplete: missing 'new_path'."
                )
            clean_new = self.new_path.strip()
            if clean_new.startswith("./"):
                clean_new = clean_new[2:]
            if clean_new.startswith("/") or ".." in PathParts(clean_new):
                raise ValueError(f"Unsafe rename destination: '{self.new_path}'")
            self.new_path = clean_new
        return self


def PathParts(p: str) -> tuple[str, ...]:
    return tuple(part for part in p.replace("\\", "/").split("/") if part)


class StructuredCodingResponse(BaseModel):
    """Strict structured coding response required from NOVA."""

    task_summary: str = Field(..., min_length=1)
    files: list[str] = Field(default_factory=list)
    operations: list[StructuredFileOperation] = Field(..., min_length=1)


CODER_JSON_SCHEMA: dict[str, Any] = {
    "name": "neuron_coding_response",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["task_summary", "files", "operations"],
        "properties": {
            "task_summary": {"type": "string"},
            "files": {"type": "array", "items": {"type": "string"}},
            "operations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["file_path", "operation_type", "content", "explanation"],
                    "properties": {
                        "file_path": {"type": "string"},
                        "operation_type": {"type": "string", "enum": ["create", "modify", "rename"]},
                        "content": {"type": ["string", "null"]},
                        "new_path": {"type": ["string", "null"]},
                        "explanation": {"type": "string"},
                    },
                },
            },
        },
    },
}


class StructuredParseError(ValueError):
    """Raised when model output fails JSON extraction or schema validation."""

    def __init__(self, message: str, raw_response: str) -> None:
        super().__init__(message)
        self.raw_response = raw_response


def _extract_balanced_json(text: str) -> str | None:
    """Find the first balanced JSON object `{...}` respecting string literals."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    in_str = False
    escape = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return None


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from raw model output."""
    if not raw_text or not raw_text.strip():
        raise StructuredParseError("Model returned an empty response.", raw_text)

    normalized = raw_text.strip().lstrip("\ufeff")
    candidates: list[str] = [normalized]

    for match in FENCE_RE.finditer(normalized):
        candidates.insert(0, match.group(1).strip())

    balanced = _extract_balanced_json(normalized)
    if balanced:
        candidates.append(balanced.strip())

    last_err: Exception | None = None
    for cand in candidates:
        if not cand:
            continue
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError as exc:
            last_err = exc
            continue

    raise StructuredParseError(
        f"Failed to extract valid JSON object: {last_err or 'no JSON object found'}",
        raw_text,
    )


def parse_structured_coding_response(raw_text: str) -> StructuredCodingResponse:
    """Parse and validate a model response into StructuredCodingResponse."""
    data = extract_json_payload(raw_text)

    # Normalize legacy `summary`/`patches` format if returned by older prompts/mocks
    if "operations" not in data and "patches" in data:
        normalized_ops = []
        for p in data.get("patches") or []:
            if not isinstance(p, dict):
                continue
            normalized_ops.append(
                {
                    "file_path": p.get("file_path", ""),
                    "operation_type": p.get("action", "modify"),
                    "content": p.get("new_content"),
                    "new_path": p.get("new_path"),
                    "explanation": p.get("explanation", "Patch operation"),
                }
            )
        data = {
            "task_summary": data.get("summary") or data.get("task_summary") or "Code update",
            "files": [op["file_path"] for op in normalized_ops if op.get("file_path")],
            "operations": normalized_ops,
        }

    try:
        validated = StructuredCodingResponse.model_validate(data)
    except Exception as exc:
        raise StructuredParseError(f"Schema validation failed: {exc}", raw_text) from exc

    if not validated.files:
        validated.files = [op.file_path for op in validated.operations]
    return validated


def to_patch_operations(response: StructuredCodingResponse) -> list[FilePatchOperation]:
    """Convert validated StructuredCodingResponse into FilePatchOperation list."""
    return [
        FilePatchOperation(
            file_path=op.file_path,
            action=op.operation_type,
            new_content=op.content,
            new_path=op.new_path,
            allow_delete=False,
        )
        for op in response.operations
    ]
