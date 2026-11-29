from __future__ import annotations

import ast
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

SUPPORTED_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx"}
IMPORT_RE = re.compile(r"(?:import\s+(?:[\w{},*\s]+\s+from\s+)?|require\()['\"]([^'\"]+)['\"]")
EXPORT_RE = re.compile(r"export\s+(?:default\s+)?(?:class|function|const|interface|type)\s+(\w+)")


@dataclass(slots=True)
class SymbolEvidence:
    name: str
    kind: str
    line: int


@dataclass(slots=True)
class FileEvidence:
    path: str
    module: str
    imports: list[tuple[str, int]] = field(default_factory=list)
    symbols: list[SymbolEvidence] = field(default_factory=list)


def stable_id(*parts: str) -> str:
    digest = hashlib.sha1("|".join(parts).encode(), usedforsecurity=False).hexdigest()[:12]
    return f"{parts[0]}:{digest}"


def module_name(root: Path, path: Path) -> str:
    relative = path.relative_to(root)
    parts = list(relative.with_suffix("").parts)
    if parts[-1] in {"__init__", "index"}:
        parts.pop()
    return ".".join(parts) or relative.parent.name


def parse_python(root: Path, path: Path) -> FileEvidence:
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text, filename=str(path))
    evidence = FileEvidence(path=str(path.relative_to(root)), module=module_name(root, path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            evidence.imports.extend((alias.name, node.lineno) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            evidence.imports.append((prefix + (node.module or ""), node.lineno))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            evidence.symbols.append(SymbolEvidence(node.name, "function", node.lineno))
        elif isinstance(node, ast.ClassDef):
            evidence.symbols.append(SymbolEvidence(node.name, "class", node.lineno))
    return evidence


def parse_javascript(root: Path, path: Path) -> FileEvidence:
    text = path.read_text(encoding="utf-8")
    evidence = FileEvidence(path=str(path.relative_to(root)), module=module_name(root, path))
    for match in IMPORT_RE.finditer(text):
        evidence.imports.append((match.group(1), text.count("\n", 0, match.start()) + 1))
    for match in EXPORT_RE.finditer(text):
        evidence.symbols.append(SymbolEvidence(match.group(1), "export", text.count("\n", 0, match.start()) + 1))
    return evidence


def analyze_repository(root: Path, max_files: int = 5_000) -> list[FileEvidence]:
    root = root.resolve(strict=True)
    results: list[FileEvidence] = []
    for path in sorted(root.rglob("*")):
        if len(results) >= max_files:
            raise ValueError(f"Repository exceeds the {max_files} supported source-file limit")
        if path.is_symlink() or not path.is_file() or path.suffix not in SUPPORTED_SUFFIXES:
            continue
        if any(part in {".git", "node_modules", ".venv", "dist", "build"} for part in path.parts):
            continue
        resolved = path.resolve()
        if not resolved.is_relative_to(root):
            raise ValueError(f"Unsafe path outside repository: {path}")
        parser = parse_python if path.suffix == ".py" else parse_javascript
        results.append(parser(root, path))
    return results
