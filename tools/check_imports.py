#!/usr/bin/env python3
"""Check chesscoach package import graph for cycles and check all modules for undefined names."""

import ast
import builtins
import pathlib
import shutil
import subprocess
import sys
from collections import defaultdict
from typing import Dict, List, Set

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG_DIR = ROOT / "chesscoach"

sys.path.insert(0, str(ROOT / "tools"))
import inventory  # noqa: E402


def build_import_graph(py_files: List[pathlib.Path]) -> Dict[str, Set[str]]:
    mod_names = {p.stem for p in py_files}
    graph: Dict[str, Set[str]] = {m: set() for m in mod_names}
    for p in py_files:
        src = p.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(p))
        cur = p.stem
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level > 0 and node.module:
                    target = node.module.split(".")[0]
                    if target in mod_names and target != cur:
                        graph[cur].add(target)
                elif node.module and node.module.startswith("chesscoach."):
                    target = node.module.split(".")[1]
                    if target in mod_names and target != cur:
                        graph[cur].add(target)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("chesscoach."):
                        target = alias.name.split(".")[1]
                        if target in mod_names and target != cur:
                            graph[cur].add(target)
    return graph


def check_dag(graph: Dict[str, Set[str]]) -> List[str]:
    visiting: Set[str] = set()
    visited: Set[str] = set()
    topo: List[str] = []

    def dfs(node: str, path: List[str]) -> None:
        visiting.add(node)
        for dep in sorted(graph.get(node, ())):
            if dep in visiting:
                cycle = " -> ".join(path[path.index(dep):] + [dep])
                raise RuntimeError(f"Import cycle detected: {cycle}")
            if dep not in visited:
                dfs(dep, path + [dep])
        visiting.remove(node)
        visited.add(node)
        topo.append(node)

    for m in sorted(graph):
        if m not in visited:
            dfs(m, [m])
    return topo


def check_undefined_names(py_files: List[pathlib.Path]) -> List[str]:
    builtin_set = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__package__"}
    errors: List[str] = []
    for p in py_files:
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        bound: Set[str] = set()
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(node.name)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    bound |= inventory._extract_target_names(t)
            elif isinstance(node, ast.AnnAssign):
                bound |= inventory._extract_target_names(node.target)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for a in node.names:
                    bound.add(a.asname or a.name.split(".")[0])

        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            local_bound: Set[str] = set()
            if isinstance(node, ast.If):
                is_main_guard = ast.unparse(node.test) == "__name__ == '__main__'"
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.Import, ast.ImportFrom)):
                        for a in sub.names:
                            local_bound.add(a.asname or a.name.split(".")[0])
                    elif is_main_guard and isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                        local_bound.add(sub.id)
            refs = inventory._node_free_refs(node)
            undef = sorted(refs - bound - local_bound - builtin_set)
            if undef:
                errors.append(f"{p.relative_to(ROOT)}:{node.lineno}: undefined name(s): {', '.join(undef)}")
    return errors


def main() -> int:
    pkg_files = sorted(PKG_DIR.glob("*.py"))
    graph = build_import_graph(pkg_files)
    try:
        topo = check_dag(graph)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("Import DAG topological order:")
    print("  " + " -> ".join(topo))

    all_files = [ROOT / "Chess.py"] + pkg_files
    errors = check_undefined_names(all_files)

    ruff = shutil.which("ruff")
    if ruff:
        res = subprocess.run(
            [ruff, "check", "--select", "F821", str(ROOT / "Chess.py"), str(PKG_DIR)],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            errors.append(res.stdout.strip() or res.stderr.strip())

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"Undefined-name check passed for {len(all_files)} files (0 errors).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
