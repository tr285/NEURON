"""Code and document parsing engine using Python AST, Tree-sitter, and structured parsers."""

from __future__ import annotations

import ast
import json
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import tree_sitter_java as ts_java
import tree_sitter_javascript as ts_javascript
import tree_sitter_typescript as ts_typescript
import yaml
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from tree_sitter import Language, Node, Parser


@dataclass(frozen=True)
class ExtractedSymbol:
    """Represents a code symbol or document section extracted from a file."""

    name: str
    qualified_name: str
    symbol_type: str  # function, method, class, interface, struct, enum, variable, module, type
    signature: str | None
    start_line: int
    end_line: int
    docstring: str | None = None


@dataclass(frozen=True)
class ExtractedImport:
    """Represents a module import or dependency reference."""

    module_name: str
    imported_names: list[str]
    line_number: int
    is_relative: bool = False


@dataclass
class ParseResult:
    """Structured output from parsing a single file."""

    symbols: list[ExtractedSymbol] = field(default_factory=list)
    imports: list[ExtractedImport] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
    summary: str = ""
    content_excerpt: str = ""
    parse_error: str | None = None


_JS_LANGUAGE = Language(ts_javascript.language())
_TS_LANGUAGE = Language(ts_typescript.language_typescript())
_TSX_LANGUAGE = Language(ts_typescript.language_tsx())
_JAVA_LANGUAGE = Language(ts_java.language())

_MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_MD_FENCE_RE = re.compile(r"^```([A-Za-z0-9_+-]*)")


def _node_text(node: Node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def parse_python(source: str) -> ParseResult:
    """Parse Python source with the native AST module."""
    result = ParseResult()
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        result.parse_error = f"Python SyntaxError at line {exc.lineno}: {exc.msg}"
        result.summary = "Python file with syntax error"
        return result

    module_doc = ast.get_docstring(tree)
    if module_doc:
        result.metadata["module_docstring"] = module_doc[:400]

    def _visit_body(stmts: list[ast.stmt], class_prefix: str | None = None) -> None:
        for node in stmts:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result.imports.append(
                        ExtractedImport(
                            module_name=alias.name,
                            imported_names=[alias.asname or alias.name],
                            line_number=node.lineno,
                            is_relative=False,
                        )
                    )
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                names = [a.name for a in node.names]
                result.imports.append(
                    ExtractedImport(
                        module_name=mod or ".",
                        imported_names=names,
                        line_number=node.lineno,
                        is_relative=(node.level or 0) > 0,
                    )
                )
            elif isinstance(node, ast.ClassDef):
                decorators = [ast.unparse(d) for d in node.decorator_list]
                doc = ast.get_docstring(node)
                qname = f"{class_prefix}.{node.name}" if class_prefix else node.name
                sig = f"class {node.name}"
                if decorators:
                    sig = f"@{', @'.join(decorators)} | {sig}"
                result.symbols.append(
                    ExtractedSymbol(
                        name=node.name,
                        qualified_name=qname,
                        symbol_type="class",
                        signature=sig,
                        start_line=node.lineno,
                        end_line=node.end_lineno or node.lineno,
                        docstring=doc[:400] if doc else None,
                    )
                )
                _visit_body(node.body, class_prefix=qname)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                decorators = [ast.unparse(d) for d in node.decorator_list]
                doc = ast.get_docstring(node)
                args = [a.arg for a in node.args.args]
                prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
                sig = f"{prefix} {node.name}({', '.join(args)})"
                if decorators:
                    sig = f"@{', @'.join(decorators)} | {sig}"
                sym_type = "method" if class_prefix else "function"
                qname = f"{class_prefix}.{node.name}" if class_prefix else node.name
                result.symbols.append(
                    ExtractedSymbol(
                        name=node.name,
                        qualified_name=qname,
                        symbol_type=sym_type,
                        signature=sig,
                        start_line=node.lineno,
                        end_line=node.end_lineno or node.lineno,
                        docstring=doc[:400] if doc else None,
                    )
                )

    _visit_body(tree.body)
    classes = sum(1 for s in result.symbols if s.symbol_type == "class")
    funcs = sum(1 for s in result.symbols if s.symbol_type in {"function", "method"})
    result.summary = f"Python module: {classes} classes, {funcs} functions/methods, {len(result.imports)} imports"
    result.content_excerpt = source[:4000]
    return result


def parse_js_ts(source: str, extension: str) -> ParseResult:
    """Parse JavaScript, JSX, TypeScript, or TSX using Tree-sitter."""
    result = ParseResult()
    lang = _JS_LANGUAGE
    if extension in {".ts", ".mts"}:
        lang = _TS_LANGUAGE
    elif extension == ".tsx":
        lang = _TSX_LANGUAGE

    parser = Parser(lang)
    src_bytes = source.encode("utf-8", errors="replace")
    tree = parser.parse(src_bytes)

    if tree.root_node.has_error:
        result.parse_error = f"Tree-sitter detected syntax error(s) in {extension} file"

    exports: list[str] = []

    def _walk(node: Node, class_name: str | None = None) -> None:
        ntype = node.type
        start_line = node.start_point[0] + 1
        end_line = max(start_line, node.end_point[0] + 1)

        if ntype == "import_statement":
            src_node = node.child_by_field_name("source")
            mod_name = _node_text(src_node, src_bytes).strip("'\"") if src_node else "unknown"
            result.imports.append(
                ExtractedImport(
                    module_name=mod_name,
                    imported_names=[],
                    line_number=start_line,
                    is_relative=mod_name.startswith("."),
                )
            )
        elif ntype == "export_statement":
            decl = node.child_by_field_name("declaration")
            if decl:
                name_node = decl.child_by_field_name("name")
                if name_node:
                    exports.append(_node_text(name_node, src_bytes))
            else:
                exports.append(_node_text(node, src_bytes).splitlines()[0][:80])
        elif ntype in {"class_declaration", "abstract_class_declaration"}:
            name_node = node.child_by_field_name("name")
            cname = _node_text(name_node, src_bytes) if name_node else "AnonymousClass"
            result.symbols.append(
                ExtractedSymbol(
                    name=cname,
                    qualified_name=cname,
                    symbol_type="class",
                    signature=f"class {cname}",
                    start_line=start_line,
                    end_line=end_line,
                )
            )
            for child in node.children:
                _walk(child, class_name=cname)
            return
        elif ntype == "interface_declaration":
            name_node = node.child_by_field_name("name")
            iname = _node_text(name_node, src_bytes) if name_node else "AnonymousInterface"
            result.symbols.append(
                ExtractedSymbol(
                    name=iname,
                    qualified_name=iname,
                    symbol_type="interface",
                    signature=f"interface {iname}",
                    start_line=start_line,
                    end_line=end_line,
                )
            )
        elif ntype == "type_alias_declaration":
            name_node = node.child_by_field_name("name")
            tname = _node_text(name_node, src_bytes) if name_node else "AnonymousType"
            result.symbols.append(
                ExtractedSymbol(
                    name=tname,
                    qualified_name=tname,
                    symbol_type="type",
                    signature=f"type {tname}",
                    start_line=start_line,
                    end_line=end_line,
                )
            )
        elif ntype in {"function_declaration", "generator_function_declaration"}:
            name_node = node.child_by_field_name("name")
            fname = _node_text(name_node, src_bytes) if name_node else "anonymous"
            result.symbols.append(
                ExtractedSymbol(
                    name=fname,
                    qualified_name=fname,
                    symbol_type="function",
                    signature=f"function {fname}()",
                    start_line=start_line,
                    end_line=end_line,
                )
            )
        elif ntype == "method_definition":
            name_node = node.child_by_field_name("name")
            mname = _node_text(name_node, src_bytes) if name_node else "method"
            qname = f"{class_name}.{mname}" if class_name else mname
            result.symbols.append(
                ExtractedSymbol(
                    name=mname,
                    qualified_name=qname,
                    symbol_type="method",
                    signature=f"{mname}()",
                    start_line=start_line,
                    end_line=end_line,
                )
            )
        elif ntype == "variable_declarator":
            name_node = node.child_by_field_name("name")
            val_node = node.child_by_field_name("value")
            if name_node and val_node and val_node.type in {"arrow_function", "function_expression"}:
                vname = _node_text(name_node, src_bytes)
                result.symbols.append(
                    ExtractedSymbol(
                        name=vname,
                        qualified_name=vname,
                        symbol_type="function",
                        signature=f"const {vname} = () => ...",
                        start_line=start_line,
                        end_line=end_line,
                    )
                )

        for child in node.children:
            _walk(child, class_name=class_name)

    _walk(tree.root_node)
    if exports:
        result.metadata["exports"] = json.dumps(exports[:30])
    result.summary = (
        f"{extension.lstrip('.').upper()} module: {len(result.symbols)} symbols, "
        f"{len(result.imports)} imports, {len(exports)} exports"
    )
    result.content_excerpt = source[:4000]
    return result


def parse_java(source: str) -> ParseResult:
    """Parse Java source using Tree-sitter."""
    result = ParseResult()
    parser = Parser(_JAVA_LANGUAGE)
    src_bytes = source.encode("utf-8", errors="replace")
    tree = parser.parse(src_bytes)

    if tree.root_node.has_error:
        result.parse_error = "Tree-sitter detected syntax error(s) in Java file"

    def _walk(node: Node, class_name: str | None = None) -> None:
        ntype = node.type
        start_line = node.start_point[0] + 1
        end_line = max(start_line, node.end_point[0] + 1)

        if ntype == "import_declaration":
            raw = _node_text(node, src_bytes).replace("import", "").replace(";", "").strip()
            result.imports.append(
                ExtractedImport(
                    module_name=raw,
                    imported_names=[],
                    line_number=start_line,
                    is_relative=False,
                )
            )
        elif ntype in {"class_declaration", "interface_declaration", "enum_declaration"}:
            name_node = node.child_by_field_name("name")
            cname = _node_text(name_node, src_bytes) if name_node else "Anonymous"
            sym_type = "interface" if ntype == "interface_declaration" else "enum" if ntype == "enum_declaration" else "class"
            result.symbols.append(
                ExtractedSymbol(
                    name=cname,
                    qualified_name=cname,
                    symbol_type=sym_type,
                    signature=f"{sym_type} {cname}",
                    start_line=start_line,
                    end_line=end_line,
                )
            )
            for child in node.children:
                _walk(child, class_name=cname)
            return
        elif ntype == "method_declaration":
            name_node = node.child_by_field_name("name")
            mname = _node_text(name_node, src_bytes) if name_node else "method"
            qname = f"{class_name}.{mname}" if class_name else mname
            result.symbols.append(
                ExtractedSymbol(
                    name=mname,
                    qualified_name=qname,
                    symbol_type="method",
                    signature=f"{mname}()",
                    start_line=start_line,
                    end_line=end_line,
                )
            )

        for child in node.children:
            _walk(child, class_name=class_name)

    _walk(tree.root_node)
    result.summary = f"Java file: {len(result.symbols)} symbols, {len(result.imports)} imports"
    result.content_excerpt = source[:4000]
    return result


def parse_structured_config(source: str, extension: str) -> ParseResult:
    """Parse JSON, YAML, or TOML documents and detect malformed syntax."""
    result = ParseResult()
    try:
        if extension == ".json":
            data = json.loads(source)
        elif extension in {".yaml", ".yml"}:
            data = yaml.safe_load(source)
        elif extension == ".toml":
            data = tomllib.loads(source)
        else:
            data = None
    except json.JSONDecodeError as exc:
        result.parse_error = f"JSONDecodeError at line {exc.lineno}, col {exc.colno}: {exc.msg}"
        result.summary = "Malformed JSON document"
        return result
    except yaml.YAMLError as exc:
        result.parse_error = f"YAMLError: {exc}"
        result.summary = "Malformed YAML document"
        return result
    except tomllib.TOMLDecodeError as exc:
        result.parse_error = f"TOMLDecodeError: {exc}"
        result.summary = "Malformed TOML document"
        return result

    if isinstance(data, dict):
        keys = [str(k) for k in list(data.keys())[:40]]
        result.metadata["top_level_keys"] = json.dumps(keys)
        result.summary = f"{extension.lstrip('.').upper()} config with {len(data)} top-level keys: {', '.join(keys[:8])}"
    elif isinstance(data, list):
        result.metadata["item_count"] = str(len(data))
        result.summary = f"{extension.lstrip('.').upper()} array with {len(data)} items"
    else:
        result.summary = f"{extension.lstrip('.').upper()} scalar/empty document"

    result.content_excerpt = source[:4000]
    return result


def parse_markdown(source: str) -> ParseResult:
    """Extract headings, sections, links, and fenced code blocks from Markdown."""
    result = ParseResult()
    headings: list[str] = []
    links: list[str] = []
    code_blocks: list[str] = []
    in_fence = False

    lines = source.splitlines()
    for idx, line in enumerate(lines, start=1):
        fence_match = _MD_FENCE_RE.match(line.strip())
        if fence_match:
            if not in_fence:
                in_fence = True
                code_blocks.append(fence_match.group(1) or "plain")
            else:
                in_fence = False
            continue
        if in_fence:
            continue

        h_match = _MD_HEADING_RE.match(line)
        if h_match:
            level = len(h_match.group(1))
            title = h_match.group(2).strip()
            headings.append(f"H{level}:{title}")
            result.symbols.append(
                ExtractedSymbol(
                    name=title[:120],
                    qualified_name=title[:120],
                    symbol_type="module",
                    signature=f"{'#' * level} {title[:80]}",
                    start_line=idx,
                    end_line=idx,
                )
            )
        for l_match in _MD_LINK_RE.finditer(line):
            links.append(l_match.group(2))

    result.metadata["heading_count"] = str(len(headings))
    result.metadata["link_count"] = str(len(links))
    result.metadata["code_block_languages"] = json.dumps(code_blocks[:30])
    result.summary = f"Markdown document: {len(headings)} headings, {len(links)} links, {len(code_blocks)} code blocks"
    result.content_excerpt = source[:4000]
    return result


def parse_pdf(path: Path) -> ParseResult:
    """Safely extract text and page references from a PDF without OCR."""
    result = ParseResult()
    try:
        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        result.metadata["page_count"] = str(page_count)
        extracted_pages: list[str] = []

        for idx, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                extracted_pages.append(f"[Page {idx}]\n{text}")
            if sum(len(p) for p in extracted_pages) >= 8000:
                break

        if not extracted_pages and page_count > 0:
            result.parse_error = (
                "scanned_pdf_unsupported_ocr: PDF contains no extractable text (OCR not supported in Phase 2)"
            )
            result.metadata["ocr_required"] = "true"
            result.summary = f"Scanned PDF ({page_count} pages) — OCR unsupported"
            return result

        combined = "\n\n".join(extracted_pages)
        result.content_excerpt = combined[:4000]
        result.summary = f"PDF document ({page_count} pages, {len(extracted_pages)} text pages extracted)"
        return result
    except (PdfReadError, OSError, ValueError) as exc:
        result.parse_error = f"PDF parse error: {exc}"
        result.summary = "Malformed or unreadable PDF"
        return result


def parse_file(path: Path, extension: str, encoding: str | None) -> ParseResult:
    """Dispatch file to the appropriate parser."""
    ext = extension.lower()
    if ext == ".pdf":
        return parse_pdf(path)

    try:
        source = path.read_text(encoding=encoding or "utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        return ParseResult(
            parse_error=f"Invalid encoding ({encoding or 'utf-8'}): {exc}",
            summary="File skipped due to invalid text encoding",
        )
    except OSError as exc:
        return ParseResult(
            parse_error=f"I/O error reading file: {exc}",
            summary="Unreadable file",
        )

    if ext in {".py", ".pyi"}:
        return parse_python(source)
    if ext in {".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".tsx"}:
        return parse_js_ts(source, ext)
    if ext == ".java":
        return parse_java(source)
    if ext in {".json", ".yaml", ".yml", ".toml"}:
        return parse_structured_config(source, ext)
    if ext in {".md", ".markdown"}:
        return parse_markdown(source)

    line_count = source.count("\n") + (1 if source else 0)
    return ParseResult(
        metadata={"line_count": str(line_count)},
        summary=f"{ext.lstrip('.').upper() or 'Text'} file ({line_count} lines)",
        content_excerpt=source[:4000],
    )
