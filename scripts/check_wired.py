#!/usr/bin/env python3
"""Wired-or-removed enforcement (auditor Phase B / §4.1).

Builds the static import graph of `backend/app` and verifies that every
application module is reachable from an entry point (`app.main`, console
script `app.cli`). Dead modules — the "compliance theater" failure mode —
fail the check by name. Test directories are excluded (they are executed by
pytest, not imported by the app).

Usage:
    python scripts/check_wired.py [--root backend/app] [--entry app.main,app.cli]

Exit 0 = every app module reachable; exit 1 lists unreachable modules.
`find_unreachable(root, entries)` is importable for tests.
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path


def _module_name(path: Path, root: Path) -> str:
    rel = path.relative_to(root.parent)
    parts = list(rel.parts)
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = parts[-1][:-3]  # strip .py
    return ".".join(parts)


def _resolve_imports(tree: ast.AST, current_module: str, is_package_init: bool) -> set[str]:
    # Relative-import base: a package __init__ IS the package; any other module
    # resolves against its parent package.
    package = current_module if is_package_init else (
        current_module.rsplit(".", 1)[0] if "." in current_module else "")
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "app" or alias.name.startswith("app."):
                    out.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base_parts = package.split(".") if package else []
                keep = len(base_parts) - (node.level - 1)
                base = ".".join(base_parts[:keep]) if keep > 0 else ""
                target = f"{base}.{node.module}" if node.module else base
            else:
                target = node.module or ""
            if target == "app" or target.startswith("app."):
                out.add(target)
                # `from app.x import y` also imports app.x.y if y is a submodule;
                # record candidate child too (harmless if it is just an attribute).
                for alias in node.names:
                    out.add(f"{target}.{alias.name}")
    return out


def find_unreachable(app_root: Path, entries: set[str]) -> set[str]:
    modules: dict[str, Path] = {}
    for path in sorted(app_root.rglob("*.py")):
        if "tests" in path.parts:
            continue
        modules[_module_name(path, app_root)] = path
    graph: dict[str, set[str]] = {}
    for mod, path in modules.items():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        graph[mod] = _resolve_imports(tree, mod, is_package_init=(path.name == "__init__.py"))
    reachable: set[str] = set()
    stack = list(entries)
    while stack:
        cur = stack.pop()
        if cur in reachable:
            continue
        reachable.add(cur)
        for dep in graph.get(cur, set()):
            # a dep is relevant if it is a known module or a parent package of one
            if dep in modules or any(m.startswith(dep + ".") for m in modules):
                stack.append(dep)
        # importing a submodule also imports its parent packages
        parent = cur.rsplit(".", 1)[0] if "." in cur else ""
        if parent:
            stack.append(parent)
    return set(modules) - reachable


def main(argv: list[str] | None = None) -> int:
    repo = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(repo / "backend" / "app"))
    parser.add_argument("--entry", default="app.main,app.cli",
                        help="comma-separated entry-point modules (default: app.main,app.cli)")
    args = parser.parse_args(argv)
    entries = {e.strip() for e in args.entry.split(",") if e.strip()}
    root = Path(args.root)
    unreachable = find_unreachable(root, entries)
    if unreachable:
        print("FAIL: unreachable (dead) modules under", root)
        for mod in sorted(unreachable):
            print(f"  - {mod}")
        print("Wire them into the application or remove them (wired-or-removed rule).")
        return 1
    print(f"PASS: all app modules reachable from {sorted(entries)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
