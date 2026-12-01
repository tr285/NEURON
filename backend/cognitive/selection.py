"""Context selection, deduplication, token estimation, and budget enforcement."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


def estimate_tokens(text: str) -> int:
    """Deterministic lightweight token estimator (~4 chars per token)."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def estimate_json_tokens(obj: Any) -> int:
    """Estimate tokens for a JSON-serializable structure."""
    return estimate_tokens(json.dumps(obj, ensure_ascii=False))


@dataclass
class SelectionResult:
    """Selected and compressed context items with explainable inclusion/exclusion."""

    relevant_files: list[dict[str, Any]] = field(default_factory=list)
    relevant_symbols: list[dict[str, Any]] = field(default_factory=list)
    relevant_memories: list[dict[str, Any]] = field(default_factory=list)
    decisions: list[dict[str, Any]] = field(default_factory=list)
    known_issues: list[dict[str, Any]] = field(default_factory=list)
    verified_solutions: list[dict[str, Any]] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    source_references: list[dict[str, Any]] = field(default_factory=list)
    included_reasons: list[str] = field(default_factory=list)
    excluded_reasons: list[str] = field(default_factory=list)
    estimated_token_count: int = 0


def select_and_compress_context(
    project_summary: str,
    files: list[dict[str, Any]],
    symbols: list[dict[str, Any]],
    memories: list[dict[str, Any]],
    decisions: list[dict[str, Any]],
    issues: list[dict[str, Any]],
    dependencies: list[str],
    context_budget: int = 4000,
) -> SelectionResult:
    """Deduplicate, rank, and pack the smallest useful context within token budget."""
    result = SelectionResult()
    used_tokens = estimate_tokens(project_summary) + 120  # reserve header overhead

    # Deduplicate & separate verified solutions vs open/unverified issues
    seen_issue_ids: set[str] = set()
    verified_sols: list[dict[str, Any]] = []
    open_issues: list[dict[str, Any]] = []
    for iss in issues:
        if iss["id"] in seen_issue_ids:
            continue
        seen_issue_ids.add(iss["id"])
        compact_iss = {
            "id": iss["id"],
            "title": iss["title"],
            "category": iss["category"],
            "description": iss["description"][:300],
            "solution": iss["solution"][:300],
            "verification_status": iss["verification_status"],
            "source_evidence": iss["source_evidence"],
        }
        if iss["verification_status"] == "verified":
            verified_sols.append(compact_iss)
        else:
            open_issues.append(compact_iss)

    # 1. Priority: Decisions & Verified Solutions (critical constraints)
    seen_dec_ids: set[str] = set()
    for dec in decisions:
        if dec["id"] in seen_dec_ids:
            continue
        seen_dec_ids.add(dec["id"])
        compact_dec = {
            "id": dec["id"],
            "title": dec["title"],
            "status": dec["status"],
            "decision": dec["decision"][:300],
            "reason": dec.get("reason", "")[:200],
        }
        cost = estimate_json_tokens(compact_dec)
        if used_tokens + cost <= context_budget:
            result.decisions.append(compact_dec)
            used_tokens += cost
            result.included_reasons.append(f"decision:{dec['title']}")
        else:
            result.excluded_reasons.append(f"budget_exceeded:decision:{dec['title']}")

    for sol in verified_sols:
        cost = estimate_json_tokens(sol)
        if used_tokens + cost <= context_budget:
            result.verified_solutions.append(sol)
            used_tokens += cost
            result.included_reasons.append(f"verified_solution:{sol['title']}")
        else:
            result.excluded_reasons.append(f"budget_exceeded:verified_solution:{sol['title']}")

    # 2. Relevant Files (deduplicated by relative_path)
    seen_paths: set[str] = set()
    for f in files:
        rel = f["relative_path"]
        if rel in seen_paths:
            result.excluded_reasons.append(f"duplicate:file:{rel}")
            continue
        seen_paths.add(rel)
        compact_file = {
            "id": f["id"],
            "relative_path": rel,
            "language": f.get("language"),
            "summary": f.get("summary", "")[:240],
            "score": f.get("score", 1.0),
        }
        cost = estimate_json_tokens(compact_file)
        if used_tokens + cost <= context_budget:
            result.relevant_files.append(compact_file)
            result.source_references.append(
                {
                    "type": "file",
                    "path": rel,
                    "confidence": f.get("score", 1.0),
                    "verified": True,
                }
            )
            used_tokens += cost
            result.included_reasons.append(f"file:{rel}")
        else:
            result.excluded_reasons.append(f"budget_exceeded:file:{rel}")

    # 3. Symbols (deduplicated by file_id + qualified_name)
    seen_syms: set[tuple[str, str]] = set()
    for sym in symbols:
        key = (sym["file_id"], sym["qualified_name"])
        if key in seen_syms:
            continue
        seen_syms.add(key)
        compact_sym = {
            "name": sym["qualified_name"],
            "type": sym["symbol_type"],
            "signature": sym.get("signature"),
            "file_path": sym.get("relative_path", ""),
            "start_line": sym["start_line"],
            "end_line": sym["end_line"],
        }
        cost = estimate_json_tokens(compact_sym)
        if used_tokens + cost <= context_budget:
            result.relevant_symbols.append(compact_sym)
            result.source_references.append(
                {
                    "type": "symbol",
                    "path": sym.get("relative_path", ""),
                    "start_line": sym["start_line"],
                    "end_line": sym["end_line"],
                    "symbol": sym["qualified_name"],
                    "verified": True,
                }
            )
            used_tokens += cost
        else:
            result.excluded_reasons.append(f"budget_exceeded:symbol:{sym['qualified_name']}")

    # 4. Known Issues
    for iss in open_issues:
        cost = estimate_json_tokens(iss)
        if used_tokens + cost <= context_budget:
            result.known_issues.append(iss)
            used_tokens += cost
        else:
            result.excluded_reasons.append(f"budget_exceeded:issue:{iss['title']}")

    # 5. Relevant Memories (deduplicated by id)
    seen_mems: set[str] = set()
    for mem in memories:
        if mem["id"] in seen_mems:
            continue
        seen_mems.add(mem["id"])
        compact_mem = {
            "id": mem["id"],
            "title": mem["title"],
            "category": mem.get("category", "user_approved"),
            "content": mem["content"][:320],
            "lifecycle_status": mem.get("lifecycle_status", "active"),
        }
        cost = estimate_json_tokens(compact_mem)
        if used_tokens + cost <= context_budget:
            result.relevant_memories.append(compact_mem)
            used_tokens += cost
        else:
            result.excluded_reasons.append(f"budget_exceeded:memory:{mem['title']}")

    # 6. Dependencies
    for dep in dict.fromkeys(dependencies):
        cost = estimate_tokens(dep) + 2
        if used_tokens + cost <= context_budget:
            result.dependencies.append(dep)
            used_tokens += cost
        else:
            break

    result.estimated_token_count = used_tokens
    return result
