#!/usr/bin/env python3
"""Inventory top-level definitions, free-name references, and side effects in Chess.orig.py."""

import ast
import json
import pathlib
import sys
from typing import Dict, List, Set, Tuple


DEFAULT_SOURCE = pathlib.Path(__file__).resolve().parent / "Chess.orig.py"


def _extract_target_names(target: ast.AST) -> Set[str]:
    names: Set[str] = set()
    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List, ast.Starred)):
        for elt in getattr(target, "elts", []):
            names |= _extract_target_names(elt)
        if isinstance(target, ast.Starred):
            names |= _extract_target_names(target.value)
    return names


def _parse_string_annotation(node: ast.AST) -> Set[str]:
    refs: Set[str] = set()
    if node is None:
        return refs
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            try:
                expr = ast.parse(sub.value, mode="eval")
            except SyntaxError:
                continue
            for inner in ast.walk(expr):
                if isinstance(inner, ast.Name):
                    refs.add(inner.id)
        elif isinstance(sub, ast.Name):
            refs.add(sub.id)
    return refs


def _collect_local_bindings(stmts: List[ast.stmt]) -> Tuple[Set[str], Set[str]]:
    """Return (bound_locals, explicit_globals) directly in a function/class block."""
    bound: Set[str] = set()
    globals_: Set[str] = set()

    def walk_block(node: ast.AST) -> None:
        # Do not descend into nested FunctionDef/AsyncFunctionDef/ClassDef/Lambda bodies
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(node.name)
            return
        if isinstance(node, ast.Lambda):
            return
        if isinstance(node, ast.Global):
            globals_.update(node.names)
            return
        if isinstance(node, ast.Nonlocal):
            return
        if isinstance(node, ast.Assign):
            for t in node.targets:
                bound.update(_extract_target_names(t))
        elif isinstance(node, ast.AugAssign):
            bound.update(_extract_target_names(node.target))
        elif isinstance(node, ast.AnnAssign):
            bound.update(_extract_target_names(node.target))
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            bound.update(_extract_target_names(node.target))
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                if item.optional_vars is not None:
                    bound.update(_extract_target_names(item.optional_vars))
        elif isinstance(node, ast.ExceptHandler):
            if node.name:
                bound.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.NamedExpr):
            bound.add(node.target.id)

        for child in ast.iter_child_nodes(node):
            walk_block(child)

    for s in stmts:
        walk_block(s)
    return bound - globals_, globals_


class _RefCollector(ast.NodeVisitor):
    """Collect free name references within a top-level AST node."""

    def __init__(self) -> None:
        self.scope_stack: List[Set[str]] = []
        self.global_stack: List[Set[str]] = []
        self.refs: Set[str] = set()

    def _is_bound(self, name: str) -> bool:
        for locals_set, globals_set in zip(reversed(self.scope_stack), reversed(self.global_stack)):
            if name in globals_set:
                return False
            if name in locals_set:
                return True
        return False

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            if not self._is_bound(node.id):
                self.refs.add(node.id)

    def _visit_annotation(self, ann: ast.AST) -> None:
        if ann is None:
            return
        for name in _parse_string_annotation(ann):
            if not self._is_bound(name):
                self.refs.add(name)

    def _visit_args(self, args: ast.arguments) -> Set[str]:
        param_names: Set[str] = set()
        for arg in args.posonlyargs + args.args + args.kwonlyargs:
            param_names.add(arg.arg)
            self._visit_annotation(arg.annotation)
        if args.vararg:
            param_names.add(args.vararg.arg)
            self._visit_annotation(args.vararg.annotation)
        if args.kwarg:
            param_names.add(args.kwarg.arg)
            self._visit_annotation(args.kwarg.annotation)
        for d in args.defaults + args.kw_defaults:
            if d is not None:
                self.visit(d)
        return param_names

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_func(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_func(node)

    def _visit_func(self, node: ast.AST) -> None:
        for dec in node.decorator_list:
            self.visit(dec)
        self._visit_annotation(node.returns)
        param_names = self._visit_args(node.args)
        bound, globals_ = _collect_local_bindings(node.body)
        self.scope_stack.append((param_names | bound) - globals_)
        self.global_stack.append(globals_)
        for stmt in node.body:
            self.visit(stmt)
        self.scope_stack.pop()
        self.global_stack.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for dec in node.decorator_list:
            self.visit(dec)
        for base in node.bases:
            self.visit(base)
        for kw in node.keywords:
            self.visit(kw.value)
        # Note: in Python, methods inside a class body do NOT close over class-scope names,
        # only statements executed directly in the class body see class-level bindings.
        # For top-level dependency analysis, class-level constants/methods referencing
        # module-level names are still caught if we push class bindings only for non-def stmts,
        # OR push nothing for nested defs. Let's handle class body accurately:
        class_bound: Set[str] = set()
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                class_bound.add(stmt.name)
                self.visit(stmt)
            else:
                self.scope_stack.append(class_bound)
                self.global_stack.append(set())
                if isinstance(stmt, ast.Assign):
                    self.visit(stmt.value)
                    for t in stmt.targets:
                        class_bound.update(_extract_target_names(t))
                elif isinstance(stmt, ast.AnnAssign):
                    self._visit_annotation(stmt.annotation)
                    if stmt.value is not None:
                        self.visit(stmt.value)
                    class_bound.update(_extract_target_names(stmt.target))
                else:
                    self.visit(stmt)
                self.scope_stack.pop()
                self.global_stack.pop()
        # Note: if a class-body expr referenced a previously-defined class attr, remove those
        # We approximate cleanly by checking direct class-body refs against class_bound? No,
        # sequential evaluation handles class_bound accurately if we track it during loop,
        # but let's remove any class_bound names only if referenced directly in class body.
        # Since self.refs already ran sequentially, let's refine if needed.

    def visit_Lambda(self, node: ast.Lambda) -> None:
        param_names = self._visit_args(node.args)
        self.scope_stack.append(param_names)
        self.global_stack.append(set())
        self.visit(node.body)
        self.scope_stack.pop()
        self.global_stack.pop()

    def _visit_comp(self, elt_nodes: List[ast.AST], generators: List[ast.comprehension]) -> None:
        comp_locals: Set[str] = set()
        self.scope_stack.append(comp_locals)
        self.global_stack.append(set())
        for gen in generators:
            self.visit(gen.iter)
            comp_locals |= _extract_target_names(gen.target)
            for cond in gen.ifs:
                self.visit(cond)
        for e in elt_nodes:
            self.visit(e)
        self.scope_stack.pop()
        self.global_stack.pop()

    def visit_ListComp(self, node: ast.ListComp) -> None:
        self._visit_comp([node.elt], node.generators)

    def visit_SetComp(self, node: ast.SetComp) -> None:
        self._visit_comp([node.elt], node.generators)

    def visit_GeneratorExp(self, node: ast.GeneratorExp) -> None:
        self._visit_comp([node.elt], node.generators)

    def visit_DictComp(self, node: ast.DictComp) -> None:
        self._visit_comp([node.key, node.value], node.generators)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._visit_annotation(node.annotation)
        if node.value is not None:
            self.visit(node.value)


def _node_free_refs(node: ast.AST) -> Set[str]:
    collector = _RefCollector()
    if isinstance(node, ast.Assign):
        collector.visit(node.value)
    elif isinstance(node, ast.AnnAssign):
        collector._visit_annotation(node.annotation)
        if node.value is not None:
            collector.visit(node.value)
    else:
        collector.visit(node)
    return collector.refs


def analyze(source_path: pathlib.Path) -> Dict:
    src = source_path.read_text(encoding="utf-8")
    tree = ast.parse(src)

    # Pass 1: collect all top-level defined names and imported names
    top_defs: Dict[str, int] = {}
    imported_names: Set[str] = set()
    entries: List[Dict] = []
    side_effects: List[Dict] = []

    for idx, node in enumerate(tree.body):
        kind = type(node).__name__
        if kind in ("Import", "ImportFrom"):
            for alias in node.names:
                imported_names.add(alias.asname or alias.name.split(".")[0])
            continue
        if kind == "Expr" and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue

        if kind in ("FunctionDef", "AsyncFunctionDef", "ClassDef"):
            names = [node.name]
        elif kind == "Assign":
            names = [ast.unparse(t) for t in node.targets]
        elif kind == "AnnAssign":
            names = [ast.unparse(node.target)]
        else:
            names = [f"<{kind}>"]

        for n in names:
            if not n.startswith("<"):
                top_defs[n] = idx

        entries.append({
            "index": idx,
            "kind": kind,
            "names": names,
            "lineno": node.lineno,
            "end_lineno": node.end_lineno,
            "node": node,
        })

    # Pass 2: resolve references to other top-level names, imported names, and side effects
    top_def_set = set(top_defs.keys())
    definitions_out = []
    for entry in entries:
        node = entry["node"]
        raw_refs = _node_free_refs(node)
        own_names = set(entry["names"])
        tl_refs = sorted((raw_refs & top_def_set) - own_names)
        imp_refs = sorted(raw_refs & imported_names)

        # Detect import-time side effects
        is_side_effect = False
        se_reason = ""
        if entry["kind"] == "If":
            is_side_effect = True
            se_reason = f"top-level conditional: {ast.unparse(node.test)}"
        elif entry["kind"] == "Assign":
            # Check if RHS contains a Call (e.g. Config(), EngineRegistry(...), logging.getLogger(...), QColor(...), threading.Lock())
            calls = [ast.unparse(c.func) for c in ast.walk(node.value) if isinstance(c, ast.Call)]
            if calls:
                is_side_effect = True
                se_reason = f"assign with call(s): {', '.join(calls[:4])}"
            elif any(n.startswith("os.") or "os.path" in ast.unparse(node.value) for n in [ast.unparse(node.value)]):
                if "os.environ" in ast.unparse(node.value):
                    is_side_effect = True
                    se_reason = "reads os.environ"

        rec = {
            "index": entry["index"],
            "kind": entry["kind"],
            "names": entry["names"],
            "lineno": entry["lineno"],
            "end_lineno": entry["end_lineno"],
            "refs_toplevel": tl_refs,
            "refs_imports": imp_refs,
        }
        definitions_out.append(rec)
        if is_side_effect:
            side_effects.append({
                "index": entry["index"],
                "names": entry["names"],
                "lineno": entry["lineno"],
                "end_lineno": entry["end_lineno"],
                "reason": se_reason,
                "refs_toplevel": tl_refs,
            })

    return {
        "source": str(source_path),
        "top_level_names": sorted(top_def_set),
        "imported_names": sorted(imported_names),
        "definitions": definitions_out,
        "side_effects": side_effects,
    }


def main() -> int:
    args = sys.argv[1:]
    as_json = "--json" in args
    paths = [a for a in args if not a.startswith("-")]
    src = pathlib.Path(paths[0]) if paths else DEFAULT_SOURCE
    report = analyze(src)
    if as_json:
        print(json.dumps(report, indent=2))
        return 0

    print(f"=== Top-level definitions ({len(report['definitions'])}) in {src.name} ===")
    for d in report["definitions"]:
        name_str = ", ".join(d["names"])
        refs = ", ".join(d["refs_toplevel"]) or "-"
        print(f"L{d['lineno']:4d}-L{d['end_lineno']:4d}  {d['kind']:11s}  {name_str:28s}  refs: {refs}")

    print(f"\n=== Module-level side effects / calls ({len(report['side_effects'])}) ===")
    for se in report["side_effects"]:
        name_str = ", ".join(se["names"])
        print(f"L{se['lineno']:4d}-L{se['end_lineno']:4d}  {name_str:28s}  {se['reason']}  (refs: {', '.join(se['refs_toplevel']) or '-'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
