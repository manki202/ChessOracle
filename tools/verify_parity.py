#!/usr/bin/env python3
"""Snapshot top-level definition AST hashes and compare against a previous batch snapshot."""

import ast
import hashlib
import json
import pathlib
import sys
from typing import Dict, List, Optional, Tuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG_DIR = ROOT / "chesscoach"
SNAP_DIR = ROOT / "tools" / "snapshots"


def _current_app_version() -> str:
    const_path = PKG_DIR / "constants.py"
    tree = ast.parse(const_path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "APP_VERSION":
                    return str(ast.literal_eval(node.value))
    return "unknown"


def collect_snapshot() -> Dict[str, Dict]:
    defs: Dict[str, Dict] = {}
    for mod_path in sorted(PKG_DIR.glob("*.py")):
        if mod_path.name == "__init__.py":
            continue
        mod = mod_path.stem
        tree = ast.parse(mod_path.read_text(encoding="utf-8"), filename=str(mod_path))
        for node in tree.body:
            t = type(node).__name__
            if t in ("Import", "ImportFrom"):
                continue
            if t == "Expr" and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            if t == "If" and ast.unparse(node.test) == "__name__ == '__main__'":
                continue
            if t in ("FunctionDef", "AsyncFunctionDef", "ClassDef"):
                name = node.name
            elif t == "Assign":
                name = ast.unparse(node.targets[0])
                if name == "__all__":
                    continue
            elif t == "AnnAssign":
                name = ast.unparse(node.target)
            else:
                name = f"{mod}.<{t}>"

            dumped = ast.dump(node, annotate_fields=True, include_attributes=False)
            h = hashlib.sha256(dumped.encode("utf-8")).hexdigest()
            defs[f"{mod}.{name}"] = {
                "module": mod,
                "name": name,
                "kind": t,
                "lineno": node.lineno,
                "end_lineno": node.end_lineno,
                "ast_sha256": h,
            }
    return defs


def _latest_snapshot(exclude_ver: Optional[str] = None) -> Optional[pathlib.Path]:
    if not SNAP_DIR.exists():
        return None
    snaps = sorted(SNAP_DIR.glob("v*.json"))
    if exclude_ver:
        snaps = [s for s in snaps if s.stem != f"v{exclude_ver}"]
    return snaps[-1] if snaps else None


def main() -> int:
    args = sys.argv[1:]
    save_ver: Optional[str] = None
    base_ver: Optional[str] = None

    i = 0
    while i < len(args):
        if args[i] == "--save" and i + 1 < len(args):
            save_ver = args[i + 1].lstrip("v")
            i += 2
        elif args[i] == "--base" and i + 1 < len(args):
            base_ver = args[i + 1].lstrip("v")
            i += 2
        else:
            i += 1

    cur_ver = _current_app_version()
    cur_defs = collect_snapshot()

    base_path: Optional[pathlib.Path] = None
    if base_ver:
        base_path = SNAP_DIR / f"v{base_ver}.json"
        if not base_path.exists():
            print(f"ERROR: base snapshot not found: {base_path}", file=sys.stderr)
            return 1
    else:
        base_path = _latest_snapshot(exclude_ver=save_ver or cur_ver)
        if base_path is None:
            base_path = _latest_snapshot()

    if base_path is not None and base_path.exists():
        base_data = json.loads(base_path.read_text(encoding="utf-8"))
        base_defs = base_data["definitions"]
        changed: List[Tuple[str, str]] = []
        for k in sorted(set(base_defs) | set(cur_defs)):
            if k not in base_defs:
                changed.append((k, "ADDED"))
            elif k not in cur_defs:
                changed.append((k, "REMOVED"))
            elif base_defs[k]["ast_sha256"] != cur_defs[k]["ast_sha256"]:
                changed.append((k, "MODIFIED"))

        print(f"Parity comparison: {base_path.name} -> current (v{cur_ver})")
        print(f"  Total definitions: {len(cur_defs)} | Unchanged: {len(cur_defs) - sum(1 for _, s in changed if s != 'REMOVED')} | Changed/Added/Removed: {len(changed)}")
        if changed:
            print("\n| Definition | Status |")
            print("|---|---|")
            for k, status in changed:
                print(f"| `{k}` | {status} |")
        else:
            print("  0 definition changes.")
    else:
        print(f"No prior snapshot found; current v{cur_ver} has {len(cur_defs)} definitions.")

    if save_ver is not None:
        SNAP_DIR.mkdir(parents=True, exist_ok=True)
        out_path = SNAP_DIR / f"v{save_ver}.json"
        payload = {"version": save_ver, "definitions": cur_defs}
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Saved snapshot: {out_path.relative_to(ROOT)} ({len(cur_defs)} definitions)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
