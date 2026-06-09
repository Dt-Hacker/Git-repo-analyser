import ast
import hashlib
import re
from pathlib import Path
from typing import Iterable


IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".next",
    ".vite",
}

TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cs",
    ".go",
    ".rs",
    ".php",
    ".rb",
    ".swift",
    ".kt",
    ".html",
    ".css",
    ".scss",
    ".json",
    ".md",
    ".yml",
    ".yaml",
}

IMPORT_PATTERNS = [
    re.compile(r"^\s*import\s+(?:.+?\s+from\s+)?['\"]([^'\"]+)['\"]", re.MULTILINE),
    re.compile(r"^\s*const\s+.+?=\s+require\(['\"]([^'\"]+)['\"]\)", re.MULTILINE),
    re.compile(r"^\s*#include\s+[<\"]([^>\"]+)[>\"]", re.MULTILINE),
]


def analyze_repository(root: Path) -> dict:
    files = list(_iter_files(root))
    file_by_rel = {file.relative_to(root).as_posix(): file for file in files}
    nodes = [_folder_node(root, root)]
    edges = []

    for folder in _iter_folders(root):
        nodes.append(_folder_node(root, folder))
        if folder != root:
            parent_id = _node_id(root, folder.parent)
            edges.append(_edge(parent_id, _node_id(root, folder), "contains"))

    for file in files:
        rel = file.relative_to(root).as_posix()
        content = _read_text(file)
        metrics = _metrics(content)
        nodes.append(
            {
                "id": _node_id(root, file),
                "type": "repoNode",
                "data": {
                    "label": file.name,
                    "path": str(file),
                    "relativePath": rel,
                    "kind": "file",
                    "extension": file.suffix.lower() or "no extension",
                    "metrics": metrics,
                },
                "position": {"x": 0, "y": 0},
            }
        )
        edges.append(_edge(_node_id(root, file.parent), _node_id(root, file), "contains"))

        for dependency in _dependencies(file, content, file_by_rel):
            edges.append(_edge(_node_id(root, file), _node_id(root, dependency), "imports"))

    return {
        "root": str(root),
        "nodes": nodes,
        "edges": _dedupe_edges(edges),
        "stats": {
            "files": len(files),
            "folders": len(list(_iter_folders(root))),
            "linesOfCode": sum(node["data"].get("metrics", {}).get("loc", 0) for node in nodes),
        },
    }


def _iter_folders(root: Path) -> Iterable[Path]:
    yield root
    for path in root.rglob("*"):
        if path.is_dir() and not _is_ignored(path):
            yield path


def _iter_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in TEXT_EXTENSIONS and not _is_ignored(path):
            yield path


def _is_ignored(path: Path) -> bool:
    return any(part in IGNORED_DIRS for part in path.parts)


def _node_id(root: Path, path: Path) -> str:
    rel = "." if path == root else path.relative_to(root).as_posix()
    digest = hashlib.sha1(rel.encode("utf-8")).hexdigest()[:10]
    return f"node-{digest}"


def _folder_node(root: Path, folder: Path) -> dict:
    rel = "." if folder == root else folder.relative_to(root).as_posix()
    return {
        "id": _node_id(root, folder),
        "type": "repoNode",
        "data": {
            "label": folder.name if folder != root else root.name,
            "path": str(folder),
            "relativePath": rel,
            "kind": "folder",
            "metrics": {"loc": 0, "imports": 0, "complexity": 0},
        },
        "position": {"x": 0, "y": 0},
    }


def _edge(source: str, target: str, relation: str) -> dict[str, str]:
    return {
        "id": f"{source}-{relation}-{target}",
        "source": source,
        "target": target,
        "label": relation,
        "animated": relation == "imports",
    }


def _dedupe_edges(edges: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for edge in edges:
        if edge["id"] not in seen:
            seen.add(edge["id"])
            unique.append(edge)
    return unique


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _metrics(content: str) -> dict[str, int]:
    lines = content.splitlines()
    loc = sum(1 for line in lines if line.strip() and not line.strip().startswith(("#", "//", "/*", "*")))
    complexity = 1 + len(re.findall(r"\b(if|for|while|case|catch|except|elif|switch)\b|&&|\|\|", content))
    imports = sum(len(pattern.findall(content)) for pattern in IMPORT_PATTERNS)
    return {"loc": loc, "imports": imports, "complexity": complexity}


def _dependencies(file: Path, content: str, file_by_rel: dict[str, Path]) -> list[Path]:
    if file.suffix == ".py":
        return _python_dependencies(file, content, file_by_rel)

    matches: list[str] = []
    for pattern in IMPORT_PATTERNS:
        matches.extend(pattern.findall(content))

    dependencies = []
    for specifier in matches:
        resolved = _resolve_relative_import(file, specifier, file_by_rel)
        if resolved:
            dependencies.append(resolved)
    return dependencies


def _python_dependencies(file: Path, content: str, file_by_rel: dict[str, Path]) -> list[Path]:
    dependencies: list[Path] = []
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return dependencies

    for node in ast.walk(tree):
        module = None
        if isinstance(node, ast.Import):
            for alias in node.names:
                module = alias.name
                resolved = _resolve_python_module(module, file_by_rel)
                if resolved:
                    dependencies.append(resolved)
        elif isinstance(node, ast.ImportFrom) and node.module:
            module = node.module
            resolved = _resolve_python_module(module, file_by_rel)
            if resolved:
                dependencies.append(resolved)
    return dependencies


def _resolve_python_module(module: str, file_by_rel: dict[str, Path]) -> Path | None:
    module_path = module.replace(".", "/")
    candidates = [f"{module_path}.py", f"{module_path}/__init__.py"]
    for candidate in candidates:
        if candidate in file_by_rel:
            return file_by_rel[candidate]
    return None


def _resolve_relative_import(file: Path, specifier: str, file_by_rel: dict[str, Path]) -> Path | None:
    if not specifier.startswith("."):
        candidate = specifier.lstrip("/")
        for rel in (candidate, f"{candidate}.js", f"{candidate}.ts", f"{candidate}.tsx", f"{candidate}.jsx"):
            if rel in file_by_rel:
                return file_by_rel[rel]
        return None

    base = file.parent
    guessed = (base / specifier).resolve()
    for rel_path, absolute in file_by_rel.items():
        possible = absolute.resolve()
        if possible == guessed or str(possible).startswith(str(guessed)):
            return absolute
    return None
