#!/usr/bin/env python3
"""Build a standalone single-file Chess_single.py from chesscoach/*.py and Chess.py."""

import ast
import pathlib
import sys
from typing import Dict, List, Set

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG_DIR = ROOT / "chesscoach"
OUT_PATH = ROOT / "Chess_single.py"

sys.path.insert(0, str(ROOT / "tools"))
import check_imports  # noqa: E402


def _is_internal_import(node: ast.stmt) -> bool:
    if isinstance(node, ast.ImportFrom):
        if node.level > 0:
            return True
        if node.module and (node.module == "chesscoach" or node.module.startswith("chesscoach.")):
            return True
    elif isinstance(node, ast.Import):
        if all(a.name == "chesscoach" or a.name.startswith("chesscoach.") for a in node.names):
            return True
    return False


def main() -> int:
    pkg_files = [p for p in sorted(PKG_DIR.glob("*.py")) if p.name != "__init__.py"]
    graph = check_imports.build_import_graph(pkg_files)
    topo = check_imports.check_dag(graph)
    file_map: Dict[str, pathlib.Path] = {p.stem: p for p in pkg_files}

    # Gather external imports (deduplicated) and module bodies in topological order
    ext_imports: List[str] = []
    seen_ext: Set[str] = set()
    body_sections: List[str] = []

    for mod in topo:
        p = file_map[mod]
        src = p.read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src, filename=str(p))

        # Collect external import statements verbatim
        last_import_end = 0
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                last_import_end = max(last_import_end, node.end_lineno)
                if not _is_internal_import(node):
                    stmt_text = "\n".join(lines[node.lineno - 1 : node.end_lineno])
                    norm = ast.unparse(node)
                    if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                        continue
                    if norm not in seen_ext:
                        seen_ext.add(norm)
                        ext_imports.append(stmt_text)
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                last_import_end = max(last_import_end, node.end_lineno)
            else:
                break

        # Collect module body excluding top-level imports, module docstring, and `if __name__ == "__main__":`
        # Keep lines after the import block, skipping any standalone `if __name__ == "__main__":` at the end
        mod_lines: List[str] = []
        skip_ranges: List[tuple] = []
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                skip_ranges.append((node.lineno, node.end_lineno))
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                skip_ranges.append((node.lineno, node.end_lineno))
            elif isinstance(node, ast.If) and ast.unparse(node.test) == "__name__ == '__main__'":
                skip_ranges.append((node.lineno, node.end_lineno))

        for lineno in range(1, len(lines) + 1):
            if any(s <= lineno <= e for s, e in skip_ranges):
                continue
            mod_lines.append(lines[lineno - 1])

        body_text = "\n".join(mod_lines).strip()
        if body_text:
            body_sections.append(f"# {'═' * 75}\n# Module: chesscoach.{mod}\n# {'═' * 75}\n{body_text}")

    # Single-file entry point dispatches directly to main() (which handles --selftest / --replay / GUI)
    # Also check Chess.py for any CLI flags before main()
    entry_block = (
        '\n\nif __name__ == "__main__":\n'
        '    sys.exit(main())\n'
    )

    out_parts = [
        '"""Chess_single.py — standalone single-file build of ChessOracle."""\n',
        "\n".join(ext_imports),
        "\n\n",
        "\n\n\n".join(body_sections),
        entry_block,
    ]
    OUT_PATH.write_text("\n".join(out_parts), encoding="utf-8")
    print(f"Built {OUT_PATH.name} ({len(OUT_PATH.read_text(encoding='utf-8').splitlines())} lines) from {len(topo)} modules.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
