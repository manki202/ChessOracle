#!/usr/bin/env python3
"""Mechanically split Chess.orig.py into the chesscoach package using tools/split_plan.json."""

import ast
import json
import pathlib
import sys
from typing import Dict, List, Set, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORIG_PATH = ROOT / "tools" / "Chess.orig.py"
PLAN_PATH = ROOT / "tools" / "split_plan.json"
PKG_DIR = ROOT / "chesscoach"

sys.path.insert(0, str(ROOT / "tools"))
import inventory  # noqa: E402


def _collect_dotted_chains(node: ast.AST) -> Set[str]:
    """Collect dotted attribute names (e.g. 'chess.engine') and string-annotation bases."""
    chains: Set[str] = set()

    def attr_chain(n: ast.AST) -> str:
        parts: List[str] = []
        cur = n
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
            return ".".join(reversed(parts))
        return ""

    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute):
            ch = attr_chain(sub)
            if ch:
                # Add all prefixes of length >= 2 (e.g. chess.engine.SimpleEngine -> chess.engine)
                segs = ch.split(".")
                for k in range(2, len(segs) + 1):
                    chains.add(".".join(segs[:k]))
        elif isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            # Check string annotations / eval expressions that might reference dotted modules
            try:
                expr = ast.parse(sub.value, mode="eval")
            except SyntaxError:
                continue
            for inner in ast.walk(expr):
                if isinstance(inner, ast.Attribute):
                    ch = attr_chain(inner)
                    if ch:
                        segs = ch.split(".")
                        for k in range(2, len(segs) + 1):
                            chains.add(".".join(segs[:k]))
    return chains


def _node_start_line(node: ast.AST, lines: List[str], min_line: int) -> int:
    """Return 1-based start line including decorators and contiguous leading # comments."""
    start = node.lineno
    for dec in getattr(node, "decorator_list", []):
        start = min(start, dec.lineno)
    # Walk upwards through contiguous comment lines immediately above start
    cur = start - 1
    while cur >= min_line:
        stripped = lines[cur - 1].lstrip()
        if stripped.startswith("#"):
            cur -= 1
        else:
            break
    return cur + 1


def _format_from_import(module: str, names: List[Tuple[str, str]]) -> str:
    items = [f"{n} as {a}" if a and a != n else n for n, a in names]
    one_line = f"from {module} import {', '.join(items)}"
    if len(one_line) <= 100 and len(items) <= 4:
        return one_line
    # Wrap cleanly at ~100 cols
    out = [f"from {module} import ("]
    buf = "    "
    for idx, item in enumerate(items):
        sep = ", " if idx < len(items) - 1 else ""
        piece = item + sep
        if len(buf) + len(piece) > 100 and buf.strip():
            out.append(buf.rstrip())
            buf = "    " + piece
        else:
            buf += piece
    if buf.strip():
        out.append(buf.rstrip())
    out.append(")")
    return "\n".join(out)


def main() -> int:
    src = ORIG_PATH.read_text(encoding="utf-8")
    lines = src.splitlines()
    tree = ast.parse(src)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))

    assignments: Dict[str, str] = plan["assignments"]
    module_order: List[str] = plan["modules"]
    reexports: Dict[str, List[str]] = plan.get("reexports", {})

    # Separate top-level imports from definitions/statements
    import_nodes: List[ast.stmt] = []
    mod_nodes: Dict[str, List[Tuple[int, str, ast.stmt]]] = {m: [] for m in module_order}

    for node in tree.body:
        kind = type(node).__name__
        if kind in ("Import", "ImportFrom"):
            import_nodes.append(node)
            continue
        if kind == "Expr" and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue
        if kind in ("FunctionDef", "AsyncFunctionDef", "ClassDef"):
            name = node.name
        elif kind == "Assign":
            name = ast.unparse(node.targets[0])
        elif kind == "AnnAssign":
            name = ast.unparse(node.target)
        else:
            name = f"<{kind}>"

        mod = assignments[name]
        mod_nodes[mod].append((node.lineno, name, node))

    # Compute exact line claims in original order to avoid double-claiming comments
    sorted_all = sorted(
        [(n.lineno, n, assignments[name]) for mod in module_order for (_, name, n) in mod_nodes[mod]],
        key=lambda x: x[0],
    )
    node_spans: Dict[int, Tuple[int, int]] = {}
    prev_end = 0
    for _, node, _ in sorted_all:
        # Never scan above line 360 (end of imports)
        min_line = max(prev_end + 1, 360)
        s = _node_start_line(node, lines, min_line)
        e = node.end_lineno
        node_spans[id(node)] = (s, e)
        prev_end = e

    # Precompute defined name -> module
    def_to_mod = dict(assignments)
    def_order = {name: idx for idx, name in enumerate(assignments.keys())}

    PKG_DIR.mkdir(parents=True, exist_ok=True)

    # Write chesscoach/__init__.py (minimal, nothing heavy re-exported)
    init_content = '"""Chess Coach package."""\n'
    (PKG_DIR / "__init__.py").write_text(init_content, encoding="utf-8")

    for mod in module_order:
        entries = mod_nodes[mod]
        # Gather all free references and dotted chains in this module
        free_refs: Set[str] = set()
        dotted_refs: Set[str] = set()
        own_names: Set[str] = set()
        for _, name, node in entries:
            own_names.add(name)
            free_refs |= inventory._node_free_refs(node)
            dotted_refs |= _collect_dotted_chains(node)

        # Include any re-exported symbols required by this module
        reexp_names = reexports.get(mod, [])
        free_refs |= set(reexp_names)

        # Determine required stdlib / third-party imports in original order
        imp_lines: List[str] = []
        for imp in import_nodes:
            if isinstance(imp, ast.Import):
                kept = []
                for alias in imp.names:
                    bound = alias.asname or alias.name.split(".")[0]
                    if "." in alias.name:
                        # e.g. import chess.engine / logging.handlers / urllib.request / importlib.util
                        if alias.name in dotted_refs:
                            kept.append(alias)
                    elif bound in free_refs:
                        kept.append(alias)
                if kept:
                    parts = [f"{a.name} as {a.asname}" if a.asname else a.name for a in kept]
                    imp_lines.append(f"import {', '.join(parts)}")
            elif isinstance(imp, ast.ImportFrom):
                kept_pairs = []
                for alias in imp.names:
                    bound = alias.asname or alias.name
                    if bound in free_refs:
                        kept_pairs.append((alias.name, alias.asname or ""))
                if kept_pairs:
                    imp_lines.append(_format_from_import(imp.module, kept_pairs))

        # Determine cross-module relative imports in module topological order
        needed_by_mod: Dict[str, List[str]] = {m: [] for m in module_order}
        for ref in sorted(free_refs - own_names):
            if ref in def_to_mod:
                src_m = def_to_mod[ref]
                if src_m != mod:
                    needed_by_mod[src_m].append(ref)

        rel_lines: List[str] = []
        for dep_m in module_order:
            syms = sorted(needed_by_mod[dep_m], key=lambda s: def_order.get(s, 0))
            if syms:
                rel_lines.append(_format_from_import(f".{dep_m}", [(s, "") for s in syms]))

        # Assemble module source
        chunks: List[str] = [f'"""chesscoach.{mod} — mechanically split from Chess.py."""\n']
        if imp_lines:
            chunks.append("\n".join(imp_lines) + "\n")
        if rel_lines:
            chunks.append("\n".join(rel_lines) + "\n")

        if mod == "app":
            # Wrap the `if __name__ == "__main__":` body into `def main():` verbatim
            assert len(entries) == 1
            _, _, if_node = entries[0]
            body_start = if_node.body[0].lineno
            body_end = if_node.end_lineno
            # Preserve any comment directly inside if_node before body[0]
            s_line, _ = node_spans[id(if_node)]
            body_lines = lines[if_node.lineno : body_end]  # lines immediately after `if __name__ == "__main__":`
            chunks.append("\ndef main():\n" + "\n".join(body_lines) + "\n")
            chunks.append('\n\nif __name__ == "__main__":\n    sys.exit(main())\n')
        else:
            for _, _, node in entries:
                s, e = node_spans[id(node)]
                seg = "\n".join(lines[s - 1 : e])
                chunks.append("\n\n" + seg)
            if reexp_names:
                pass
            chunks.append("\n")

        out_path = PKG_DIR / f"{mod}.py"
        out_path.write_text("\n".join(chunks).lstrip("\n"), encoding="utf-8")
        print(f"Wrote {out_path.relative_to(ROOT)} ({len(entries)} nodes)")

    # Write thin launcher Chess.py
    launcher = '''"""Thin launcher for Chess Coach."""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        from chesscoach.selftest import run_self_checks
        sys.exit(run_self_checks())
    from chesscoach.app import main
    sys.exit(main())
'''
    (ROOT / "Chess.py").write_text(launcher, encoding="utf-8")
    print("Wrote Chess.py launcher")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
