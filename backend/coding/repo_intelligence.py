"""Phase 11 Advanced Repository Intelligence Engine."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.coding.patch_engine import resolve_workspace_path
from backend.cognitive.selection import estimate_tokens
from backend.graph.service import KnowledgeGraphEngine
from backend.indexing.exclusions import ExclusionConfig, ExclusionEngine
from backend.indexing.pipeline import IndexingPipeline
from backend.indexing.projects import ProjectManager
from backend.indexing.scanner import SUPPORTED_EXTENSIONS, detect_binary_and_encoding
from backend.security.secrets import SecretDetector, is_sensitive_filename
from database.connection import DatabaseManager

ENDPOINT_RE = re.compile(
    r"""@(?:router|app)\.(get|post|put|delete|patch)\(\s*['"]([^'"]+)['"]"""
)
JS_ENDPOINT_RE = re.compile(
    r"""(?:app|router)\.(get|post|put|delete|patch)\(\s*['"]([^'"]+)['"]"""
)
SQL_TABLE_RE = re.compile(
    r"""CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_]+)\s*\(""",
    re.IGNORECASE,
)
JS_IMPORT_RE = re.compile(r"""import\s+(?:.+?\s+from\s+)?['"]([^'"]+)['"]""")
JS_EXPORT_RE = re.compile(r"""export\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|type|interface)\s+([A-Za-z0-9_]+)""")
RUST_FN_RE = re.compile(r"""(?:pub\s+)?(?:async\s+)?fn\s+([A-Za-z0-9_]+)""")
RUST_STRUCT_RE = re.compile(r"""(?:pub\s+)?(?:struct|enum|trait)\s+([A-Za-z0-9_]+)""")
RUST_USE_RE = re.compile(r"""use\s+([A-Za-z0-9_:]+)""")
GO_FUNC_RE = re.compile(r"""func\s+(?:\([^)]+\)\s*)?([A-Za-z0-9_]+)\s*\(""")
GO_TYPE_RE = re.compile(r"""type\s+([A-Za-z0-9_]+)\s+(?:struct|interface)""")
GO_IMPORT_RE = re.compile(r"""import\s+["']([^"']+)["']""")
JAVA_CLASS_RE = re.compile(r"""(?:public\s+)?class\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_]+))?""")
JAVA_IMPORT_RE = re.compile(r"""import\s+([A-Za-z0-9_.]+);""")


@dataclass
class RepositoryMap:
    """Structured architectural and symbol map of a repository."""

    project_id: str
    root_path: str
    languages: dict[str, int] = field(default_factory=dict)
    frameworks: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    api_endpoints: list[dict[str, str]] = field(default_factory=list)
    database_tables: list[dict[str, str]] = field(default_factory=list)
    config_files: list[str] = field(default_factory=list)
    entry_points: list[str] = field(default_factory=list)
    import_edges: list[dict[str, str]] = field(default_factory=list)
    classes: list[dict[str, Any]] = field(default_factory=list)
    functions: list[dict[str, Any]] = field(default_factory=list)
    exports: list[dict[str, str]] = field(default_factory=list)
    call_edges: list[dict[str, str]] = field(default_factory=list)
    inheritance_edges: list[dict[str, str]] = field(default_factory=list)
    total_files: int = 0
    excluded_sensitive_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "root_path": self.root_path,
            "languages": self.languages,
            "frameworks": self.frameworks,
            "dependencies": self.dependencies,
            "api_endpoints": self.api_endpoints,
            "database_tables": self.database_tables,
            "config_files": self.config_files,
            "entry_points": self.entry_points,
            "import_edges": self.import_edges,
            "classes": self.classes[:200],
            "functions": self.functions[:300],
            "exports": self.exports[:200],
            "call_edges": self.call_edges[:200],
            "inheritance_edges": self.inheritance_edges[:100],
            "total_files": self.total_files,
            "excluded_sensitive_count": self.excluded_sensitive_count,
        }


class RepositoryIntelligenceEngine:
    """Deep repository scanner, dependency graph builder, semantic search & context builder."""

    def __init__(
        self,
        db_manager: DatabaseManager,
        project_manager: ProjectManager,
        indexing_pipeline: IndexingPipeline,
        graph_engine: KnowledgeGraphEngine | None = None,
    ) -> None:
        self.db_manager = db_manager
        self.project_manager = project_manager
        self.indexing_pipeline = indexing_pipeline
        self.graph_engine = graph_engine
        self.secret_detector = SecretDetector()

    def analyze_repository(self, project_id: str, max_files: int = 1000) -> RepositoryMap:
        """Deeply scan an approved repository using AST and lightweight language parsers."""
        project = self.project_manager.get_project(project_id)
        root = Path(project["root_path"]).resolve()
        exclusions = ExclusionEngine(root, ExclusionConfig())
        repo_map = RepositoryMap(project_id=project_id, root_path=str(root))

        frameworks: set[str] = set()
        deps: set[str] = set()
        scanned = 0

        for path in sorted(root.rglob("*")):
            if scanned >= max_files:
                break
            if path.is_dir():
                continue
            rel = path.relative_to(root).as_posix()
            if exclusions.is_file_excluded(rel, path)[0] or is_sensitive_filename(path):
                repo_map.excluded_sensitive_count += 1
                continue

            ext = path.suffix.lower()
            lang_info = SUPPORTED_EXTENSIONS.get(ext)
            if not lang_info:
                continue
            lang, classification = lang_info

            is_bin, encoding = detect_binary_and_encoding(path)
            if is_bin or not encoding:
                continue

            scanned += 1
            repo_map.languages[lang] = repo_map.languages.get(lang, 0) + 1
            if classification == "config":
                repo_map.config_files.append(rel)
            if path.name in ("main.py", "app.py", "index.ts", "main.tsx", "main.rs", "main.go", "App.tsx"):
                repo_map.entry_points.append(rel)

            try:
                if path.stat().st_size > 128 * 1024:
                    continue
                content = path.read_text(encoding=encoding, errors="replace")
            except OSError:
                continue

            self._extract_manifests(path.name, content, deps, frameworks)

            if lang == "python":
                self._extract_python_info(rel, content, repo_map, frameworks)
            elif lang in ("javascript", "typescript", "tsx", "jsx"):
                self._extract_js_info(rel, content, repo_map)
            elif lang == "rust":
                self._extract_rust_info(rel, content, repo_map, frameworks)
            elif lang == "go":
                self._extract_go_info(rel, content, repo_map, frameworks)
            elif lang == "java":
                self._extract_java_info(rel, content, repo_map)
            elif lang == "sql":
                for match in SQL_TABLE_RE.finditer(content):
                    repo_map.database_tables.append({"table": match.group(1), "file": rel})

        repo_map.total_files = scanned
        repo_map.frameworks = sorted(frameworks)
        repo_map.dependencies = sorted(deps)[:100]
        return repo_map

    def _extract_manifests(
        self, filename: str, content: str, deps: set[str], frameworks: set[str]
    ) -> None:
        if filename == "package.json":
            try:
                pkg = json.loads(content)
                for key in ("dependencies", "devDependencies"):
                    for dep in (pkg.get(key) or {}).keys():
                        deps.add(dep)
                        low = dep.lower()
                        if "react" in low:
                            frameworks.add("React")
                        if "tauri" in low:
                            frameworks.add("Tauri")
                        if "vite" in low:
                            frameworks.add("Vite")
                        if "next" in low:
                            frameworks.add("Next.js")
                        if "express" in low:
                            frameworks.add("Express")
                        if "vitest" in low or "jest" in low:
                            frameworks.add("JS-Test")
            except json.JSONDecodeError:
                pass
        elif filename == "pyproject.toml":
            for line in content.splitlines():
                low = line.lower()
                if "fastapi" in low:
                    frameworks.add("FastAPI")
                if "pytest" in low:
                    frameworks.add("pytest")
                if "pydantic" in low:
                    deps.add("pydantic")
                if "uvicorn" in low:
                    deps.add("uvicorn")
                if "django" in low:
                    frameworks.add("Django")
                if "flask" in low:
                    frameworks.add("Flask")
        elif filename == "requirements.txt":
            for line in content.splitlines():
                clean = line.strip().split("==")[0].split(">=")[0]
                if clean and not clean.startswith("#"):
                    deps.add(clean)
        elif filename == "Cargo.toml":
            frameworks.add("Cargo")
            for line in content.splitlines():
                if "=" in line and not line.strip().startswith(("#", "[")):
                    deps.add(line.split("=", 1)[0].strip())
        elif filename == "go.mod":
            frameworks.add("Go Modules")

    def _extract_python_info(
        self, rel: str, content: str, repo_map: RepositoryMap, frameworks: set[str]
    ) -> None:
        for match in ENDPOINT_RE.finditer(content):
            repo_map.api_endpoints.append(
                {"method": match.group(1).upper(), "path": match.group(2), "file": rel}
            )
            frameworks.add("FastAPI")
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    repo_map.import_edges.append({"from": rel, "to": alias.name})
            elif isinstance(node, ast.ImportFrom) and node.module:
                repo_map.import_edges.append({"from": rel, "to": node.module})
            elif isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases if hasattr(ast, "unparse")]
                repo_map.classes.append({"name": node.name, "file": rel, "bases": bases, "line": node.lineno})
                for b in bases:
                    repo_map.inheritance_edges.append({"child": node.name, "parent": b, "file": rel})
                if "BaseModel" in bases:
                    repo_map.database_tables.append({"table": f"model:{node.name}", "file": rel})
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                repo_map.functions.append({"name": node.name, "file": rel, "line": node.lineno})
                for inner in ast.walk(node):
                    if isinstance(inner, ast.Call) and isinstance(inner.func, ast.Name):
                        repo_map.call_edges.append({"caller": f"{rel}:{node.name}", "callee": inner.func.id})

    def _extract_js_info(self, rel: str, content: str, repo_map: RepositoryMap) -> None:
        for match in JS_ENDPOINT_RE.finditer(content):
            repo_map.api_endpoints.append(
                {"method": match.group(1).upper(), "path": match.group(2), "file": rel}
            )
        for match in JS_IMPORT_RE.finditer(content):
            repo_map.import_edges.append({"from": rel, "to": match.group(1)})
        for match in JS_EXPORT_RE.finditer(content):
            repo_map.exports.append({"name": match.group(1), "file": rel})

    def _extract_rust_info(
        self, rel: str, content: str, repo_map: RepositoryMap, frameworks: set[str]
    ) -> None:
        if "tauri::" in content:
            frameworks.add("Tauri")
        for match in RUST_USE_RE.finditer(content):
            repo_map.import_edges.append({"from": rel, "to": match.group(1)})
        for match in RUST_STRUCT_RE.finditer(content):
            repo_map.classes.append({"name": match.group(1), "file": rel, "bases": []})
        for match in RUST_FN_RE.finditer(content):
            repo_map.functions.append({"name": match.group(1), "file": rel})

    def _extract_go_info(
        self, rel: str, content: str, repo_map: RepositoryMap, frameworks: set[str]
    ) -> None:
        for match in GO_IMPORT_RE.finditer(content):
            repo_map.import_edges.append({"from": rel, "to": match.group(1)})
        for match in GO_TYPE_RE.finditer(content):
            repo_map.classes.append({"name": match.group(1), "file": rel, "bases": []})
        for match in GO_FUNC_RE.finditer(content):
            repo_map.functions.append({"name": match.group(1), "file": rel})

    def _extract_java_info(self, rel: str, content: str, repo_map: RepositoryMap) -> None:
        for match in JAVA_IMPORT_RE.finditer(content):
            repo_map.import_edges.append({"from": rel, "to": match.group(1)})
        for match in JAVA_CLASS_RE.finditer(content):
            bases = [match.group(2)] if match.group(2) else []
            repo_map.classes.append({"name": match.group(1), "file": rel, "bases": bases})
            if match.group(2):
                repo_map.inheritance_edges.append({"child": match.group(1), "parent": match.group(2), "file": rel})

    def build_dependency_graph(
        self, project_id: str, repo_map: RepositoryMap | None = None
    ) -> dict[str, Any]:
        """Persist file, module, class, function, API, DB & package dependencies in KnowledgeGraphEngine."""
        if self.graph_engine is None:
            return {"synced": False, "reason": "KnowledgeGraphEngine not attached."}
        rmap = repo_map or self.analyze_repository(project_id)

        nodes_created = 0
        edges_created = 0
        file_nodes: dict[str, str] = {}

        def _ensure_file(rel_path: str) -> str:
            nonlocal nodes_created
            if rel_path not in file_nodes:
                node = self.graph_engine.upsert_node(  # type: ignore[union-attr]
                    name=rel_path,
                    entity_type="File",
                    project_id=project_id,
                    canonical_key=f"{project_id}:File:{rel_path}",
                    source_ref=rel_path,
                )
                file_nodes[rel_path] = node["id"]
                nodes_created += 1
            return file_nodes[rel_path]

        for edge in rmap.import_edges[:150]:
            src_id = _ensure_file(edge["from"])
            mod_name = edge["to"]
            tgt_node = self.graph_engine.upsert_node(
                name=mod_name,
                entity_type="Module",
                project_id=project_id,
                canonical_key=f"{project_id}:Module:{mod_name}",
                source_ref=edge["from"],
            )
            nodes_created += 1
            self.graph_engine.upsert_edge(
                src_id, tgt_node["id"], "IMPORTS", source_evidence=edge["from"]
            )
            edges_created += 1

        for cls in rmap.classes[:80]:
            f_id = _ensure_file(cls["file"])
            c_node = self.graph_engine.upsert_node(
                name=cls["name"],
                entity_type="Class",
                project_id=project_id,
                canonical_key=f"{project_id}:Class:{cls['file']}:{cls['name']}",
                source_ref=cls["file"],
            )
            nodes_created += 1
            self.graph_engine.upsert_edge(f_id, c_node["id"], "CONTAINS", source_evidence=cls["file"])
            edges_created += 1

        for dep in rmap.dependencies[:50]:
            d_node = self.graph_engine.upsert_node(
                name=dep,
                entity_type="Dependency",
                project_id=project_id,
                canonical_key=f"{project_id}:Dependency:{dep}",
                source_ref="manifest",
            )
            nodes_created += 1
            if rmap.entry_points:
                ep_id = _ensure_file(rmap.entry_points[0])
                self.graph_engine.upsert_edge(ep_id, d_node["id"], "DEPENDS_ON", source_evidence="manifest")
                edges_created += 1

        return {"synced": True, "nodes_upserted": nodes_created, "edges_upserted": edges_created}

    def semantic_search(
        self,
        project_id: str,
        query: str,
        search_type: str = "all",
        limit: int = 15,
    ) -> dict[str, Any]:
        """Lightweight FTS5 + symbol + graph + memory semantic search (zero local embeddings)."""
        tokens = [w.strip(".,:;!?()[]{}\"'") for w in query.split() if len(w.strip()) >= 2]
        file_hits: list[dict[str, Any]] = []
        seen_files: set[str] = set()
        symbol_hits: list[dict[str, Any]] = []
        memory_hits: list[dict[str, Any]] = []

        if search_type in ("all", "natural", "architecture", "dependency", "error"):
            for tok in tokens[:6]:
                for hit in self.indexing_pipeline.search_files(tok, project_id=project_id, limit=8):
                    rp = hit.get("relative_path")
                    if rp and rp not in seen_files:
                        seen_files.add(rp)
                        file_hits.append(hit)

        if search_type in ("all", "symbol", "function", "natural"):
            with self.db_manager.connection() as conn:
                for tok in tokens[:6]:
                    like = f"%{tok.lower()}%"
                    rows = conn.execute(
                        """
                        SELECT cs.name, cs.qualified_name, cs.symbol_type, cs.start_line, cs.end_line, f.relative_path
                        FROM code_symbols cs
                        JOIN files f ON f.id = cs.file_id
                        WHERE cs.project_id = ? AND (LOWER(cs.name) LIKE ? OR LOWER(cs.qualified_name) LIKE ?)
                        LIMIT 15;
                        """,
                        (project_id, like, like),
                    ).fetchall()
                    for r in rows:
                        symbol_hits.append(dict(r))

        if search_type in ("all", "error", "architecture"):
            with self.db_manager.connection() as conn:
                for tok in tokens[:4]:
                    like = f"%{tok.lower()}%"
                    mrows = conn.execute(
                        """
                        SELECT id, title, category, content
                        FROM memories
                        WHERE project_id = ? AND lifecycle_status = 'active'
                          AND (LOWER(title) LIKE ? OR LOWER(content) LIKE ?)
                        LIMIT 10;
                        """,
                        (project_id, like, like),
                    ).fetchall()
                    for r in mrows:
                        memory_hits.append(dict(r))

        return {
            "project_id": project_id,
            "query": query,
            "search_type": search_type,
            "files": file_hits[:limit],
            "symbols": symbol_hits[:limit],
            "memories": memory_hits[:limit],
        }

    def build_dynamic_context(
        self,
        *,
        project_id: str,
        query: str,
        target_files: list[str] | None = None,
        token_budget: int = 6000,
    ) -> dict[str, Any]:
        """Build a cross-file, dependency-aware, secret-screened context package within budget."""
        project = self.project_manager.get_project(project_id)
        root = Path(project["root_path"]).resolve()
        exclusions = ExclusionEngine(root, ExclusionConfig())

        candidate_paths: list[str] = list(target_files or [])

        # Semantic / FTS5 search for relevant files
        search_res = self.semantic_search(project_id, query, search_type="all", limit=10)
        for h in search_res["files"]:
            rp = h.get("relative_path")
            if rp and rp not in candidate_paths:
                candidate_paths.append(rp)
        for s in search_res["symbols"]:
            rp = s.get("relative_path")
            if rp and rp not in candidate_paths:
                candidate_paths.append(rp)

        # Trace cross-file importers from file_imports
        if candidate_paths:
            with self.db_manager.connection() as conn:
                for rp in list(candidate_paths)[:5]:
                    stem = Path(rp).stem
                    dep_rows = conn.execute(
                        """
                        SELECT DISTINCT f.relative_path
                        FROM file_imports fi
                        JOIN files f ON f.id = fi.file_id
                        WHERE fi.project_id = ? AND fi.module_name LIKE ?
                        LIMIT 5;
                        """,
                        (project_id, f"%{stem}%"),
                    ).fetchall()
                    for dr in dep_rows:
                        if dr["relative_path"] not in candidate_paths:
                            candidate_paths.append(dr["relative_path"])

        if not candidate_paths:
            for p in sorted(root.rglob("*")):
                if len(candidate_paths) >= 10:
                    break
                if p.is_file():
                    rel = p.relative_to(root).as_posix()
                    if not exclusions.is_file_excluded(rel, p)[0] and not is_sensitive_filename(p):
                        if p.suffix.lower() in SUPPORTED_EXTENSIONS:
                            candidate_paths.append(rel)

        included_files: list[dict[str, Any]] = []
        excluded_files: list[dict[str, str]] = []
        used_tokens = 0

        for rel in candidate_paths:
            try:
                resolved = resolve_workspace_path(root, rel)
            except Exception:
                excluded_files.append({"path": rel, "reason": "outside_workspace"})
                continue

            if not resolved.is_file():
                continue
            if exclusions.is_file_excluded(rel, resolved)[0] or is_sensitive_filename(resolved):
                excluded_files.append({"path": rel, "reason": "sensitive_or_excluded"})
                continue

            is_bin, enc = detect_binary_and_encoding(resolved)
            if is_bin or not enc:
                excluded_files.append({"path": rel, "reason": "binary_or_unreadable"})
                continue

            content = resolved.read_text(encoding=enc, errors="replace")
            scan = self.secret_detector.scan_text(content)
            if scan.has_secret:
                excluded_files.append(
                    {"path": rel, "reason": f"secret_detected:{','.join(scan.categories)}"}
                )
                continue

            snippet = content[:8000]
            cost = estimate_tokens(snippet) + 30
            if used_tokens + cost > token_budget:
                excluded_files.append({"path": rel, "reason": "token_budget_exceeded"})
                continue

            included_files.append(
                {
                    "relative_path": rel,
                    "content": snippet,
                    "tokens": cost,
                }
            )
            used_tokens += cost

        return {
            "project_id": project_id,
            "files": included_files,
            "excluded": excluded_files,
            "used_tokens": used_tokens,
            "token_budget": token_budget,
        }
