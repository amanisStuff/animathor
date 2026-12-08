#!/usr/bin/env python3
"""Score every Python file in the repository for coupling on a 0-10 scale.

Coupling is measured from the static import graph between Python modules in the
scanned tree. Only imports that resolve to another scanned file count as
internal coupling; third-party and standard-library imports are ignored.

Metrics reported per file:
  Ce      Efferent coupling (fan-out): number of other project files this file imports.
  Ca      Afferent coupling (fan-in): number of other project files that import this file.
  I       Instability = Ce / (Ca + Ce), 0 = stable/depended-on, 1 = unstable/dependent.
  Score   0 (loosely coupled) to 10 (highly coupled / risky hub).

Usage (from the repo root):
    python tools/coupling_score.py
    python tools/coupling_score.py --root src
    python tools/coupling_score.py --top 20
    python tools/coupling_score.py --threshold 7

Exit codes: 0 = ok, 1 = a file exceeded --threshold, 2 = bad usage.
"""

from __future__ import annotations

import argparse
import ast
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "env",
    "node_modules",
    "venv",
}

# Normalisation caps for the 0-10 score. A file at/above a cap on an axis
# gets the maximum contribution from that axis.
CE_CAP = 20.0  # fan-out
CA_CAP = 20.0  # fan-in
HUB_CAP = 100.0  # ca * ce product (penalises files that are both highly depended-on and dependent)


@dataclass
class FileCoupling:
    path: Path
    ce: int = 0  # fan-out
    ca: int = 0  # fan-in
    instability: float = 0.0
    score: int = 0
    imports_out: list[Path] = field(default_factory=list)  # resolved internal targets
    imports_in: list[Path] = field(default_factory=list)
    error: str | None = None


# ---------------------------------------------------------------------------
# Reading and parsing
# ---------------------------------------------------------------------------


def read_source(path: Path) -> str:
    """Read a Python source file, tolerating BOMs and non-UTF-8 encodings."""
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def iter_python_files(root: Path):
    for path in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            yield path


def module_name_for_path(path: Path, root: Path) -> str:
    """Dotted module name for a file relative to root."""
    rel = path.resolve().relative_to(root.resolve())
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


# ---------------------------------------------------------------------------
# Import extraction / resolution
# ---------------------------------------------------------------------------


def _imported_names(source: str) -> list[tuple[int, str | None, str]]:
    """Return (level, module, name) tuples for each import in source.

    For `import a.b, c` emits (0, None, 'a.b') and (0, None, 'c').
    For `from .x import y` emits (1, 'x', 'y').
    For `from x import y` emits (0, 'x', 'y').
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out: list[tuple[int, str | None, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out.append((0, None, alias.name))
        elif isinstance(node, ast.ImportFrom):
            level = int(getattr(node, "level", 0) or 0)
            module = node.module  # may be None: `from . import foo`
            for alias in node.names:
                out.append((level, module, alias.name))
    return out


def build_module_index(files: list[Path], root: Path) -> dict[str, Path]:
    """Map dotted module names to file paths.

    Includes the full name relative to root and, when files live under a common
    source container (e.g. `src/`), a version without that leading prefix so
    imports written as `controllers.x` resolve in a repo scanned from its root.
    """
    index: dict[str, Path] = {}
    for path in files:
        name = module_name_for_path(path, root)
        if not name:
            continue
        index.setdefault(name, path)

        parts = name.split(".")
        # Without a leading source-container package (e.g. src.controllers.x -> controllers.x).
        if len(parts) > 1 and parts[0] in {"src", "lib", "source"}:
            index.setdefault(".".join(parts[1:]), path)

    # Index unambiguous short names (e.g. config -> src/config.py) only when unique.
    short_counts: dict[str, int] = {}
    short_target: dict[str, Path] = {}
    for path in files:
        name = module_name_for_path(path, root)
        parts = name.split(".") if name else []
        if not parts:
            continue
        short = parts[-1]
        if short == "__init__":
            continue
        short_counts[short] = short_counts.get(short, 0) + 1
        short_target.setdefault(short, path)
    for short, count in short_counts.items():
        if count == 1:
            index.setdefault(short, short_target[short])

    return index


def _resolve_absolute(name: str, index: dict[str, Path]) -> Path | None:
    """Resolve an absolute dotted module name to a scanned file, if known."""
    if name in index:
        return index[name]
    # Try progressively shorter prefixes? No: `import controllers.commands.context` should
    # resolve to the module itself. Also try adding `src.` prefix.
    src_name = f"src.{name}"
    if src_name in index:
        return index[src_name]
    # If importing a package symbol (from pkg import mod), the module may be pkg.mod
    # but we can only know that from context; handled by caller.
    return None


def _resolve_relative(level: int, module: str | None, importer: Path, root: Path, index: dict[str, Path]) -> Path | None:
    """Resolve a relative import based on the importer's location."""
    try:
        importer_mod = module_name_for_path(importer, root)
    except ValueError:
        return None
    parts = importer_mod.split(".") if importer_mod else []
    # For a module file (not __init__), level=1 means the package containing it.
    if importer.resolve().name != "__init__.py":
        # Drop the module itself to get its package.
        base_parts = parts[:-1]
    else:
        base_parts = parts
    # level 1 = current package, level 2 = parent, etc.
    up = level - 1
    if up > len(base_parts):
        return None
    target_parts = base_parts[: len(base_parts) - up] if up else base_parts
    if module:
        target_parts = target_parts + module.split(".")
    target = ".".join(target_parts)
    if not target:
        return None
    return _resolve_absolute(target, index)


def resolve_import_targets(
    source: str,
    importer: Path,
    root: Path,
    index: dict[str, Path],
) -> tuple[set[Path], str | None]:
    """Return the set of scanned files imported by `importer`."""
    targets: set[Path] = set()
    try:
        ast.parse(source)
    except SyntaxError as exc:
        return targets, f"SyntaxError: {exc.msg} (line {exc.lineno})"

    for level, module, name in _imported_names(source):
        resolved: Path | None = None
        if level > 0:
            # Relative import. Try module.name as submodule first, then module.
            if module:
                sub = _resolve_relative(level, f"{module}.{name}", importer, root, index)
                mod = _resolve_relative(level, module, importer, root, index)
                if sub is not None:
                    targets.add(sub.resolve())
                if mod is not None and sub is None:
                    resolved = mod
            else:
                # `from . import foo` where foo may be a submodule.
                sub = _resolve_relative(level, name, importer, root, index)
                if sub is not None:
                    resolved = sub
                else:
                    # fall back to the package itself
                    resolved = _resolve_relative(level, None, importer, root, index)
        else:
            if module is None:
                # `import x.y`
                resolved = _resolve_absolute(name, index)
                if resolved is None:
                    # Maybe importing a top-level package; try first component.
                    resolved = _resolve_absolute(name.split(".")[0], index)
            else:
                # `from module import name` - target could be module or module.name (submodule).
                sub = _resolve_absolute(f"{module}.{name}", index)
                mod = _resolve_absolute(module, index)
                if sub is not None:
                    targets.add(sub.resolve())
                    # If the name is actually a submodule, don't also count the package just
                    # because it was imported; count the package only when no submodule match.
                if mod is not None and sub is None:
                    resolved = mod
                elif mod is not None and sub is not None:
                    # submodule import implies the package is loaded, but counting both
                    # inflates fan-out. Keep only the specific submodule.
                    resolved = None
                else:
                    resolved = None

        if resolved is not None:
            targets.add(resolved.resolve())

    # Never count a file as importing itself.
    targets.discard(importer.resolve())
    return targets, None
# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------


def compute_instability(ce: int, ca: int) -> float:
    total = ce + ca
    if total == 0:
        return 0.0
    return ce / total


def score_metrics(ce: int, ca: int) -> int:
    """Return a 0-10 coupling score (higher = more coupled / riskier)."""
    ce_norm = min(ce / CE_CAP, 1.0)
    ca_norm = min(ca / CA_CAP, 1.0)
    hub = min((ce * ca) / HUB_CAP, 1.0)
    raw = 0.50 * ce_norm + 0.30 * ca_norm + 0.20 * hub
    return max(0, min(10, int(round(raw * 10))))


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------


def analyze_files(files: list[Path], root: Path) -> list[FileCoupling]:
    index = build_module_index(files, root)
    resolved_paths = {p.resolve() for p in files}

    # Map resolved path -> FileCoupling
    by_path: dict[Path, FileCoupling] = {}
    for path in files:
        by_path[path.resolve()] = FileCoupling(path=path)

    # First pass: resolve outgoing imports.
    outgoing: dict[Path, set[Path]] = {}
    for path in files:
        rp = path.resolve()
        source = read_source(path)
        targets, error = resolve_import_targets(source, path, root, index)
        # Only keep targets that are in the scanned set.
        targets = {t for t in targets if t in resolved_paths}
        outgoing[rp] = targets
        item = by_path[rp]
        item.imports_out = sorted(targets)
        item.error = error

    # Second pass: fan-in.
    incoming: dict[Path, set[Path]] = {p.resolve(): set() for p in files}
    for src, targets in outgoing.items():
        for tgt in targets:
            if tgt in incoming:
                incoming[tgt].add(src)

    # Finalize metrics.
    for path in files:
        rp = path.resolve()
        item = by_path[rp]
        item.ce = len(outgoing.get(rp, set()))
        item.ca = len(incoming.get(rp, set()))
        item.imports_in = sorted(incoming.get(rp, set()))
        item.instability = compute_instability(item.ce, item.ca)
        item.score = score_metrics(item.ce, item.ca)

    return [by_path[p.resolve()] for p in files]


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


def display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def print_report(
    shown: list[FileCoupling],
    root: Path,
    all_results: list[FileCoupling],
) -> None:
    if not all_results:
        print(f"No Python files found under {root}")
        return

    name_width = max(len(display_path(item.path, root)) for item in shown)
    name_width = max(name_width, len("File"))
    header = (
        f"{'Score':>5}  {'Ce':>4}  {'Ca':>4}  {'I':>5}  "
        f"{'File':<{name_width}}"
    )
    print(header)
    print("-" * len(header))

    for item in shown:
        marker = "!" if item.error else " "
        name = display_path(item.path, root)
        print(
            f"{item.score:>5}  {item.ce:>4}  {item.ca:>4}  {item.instability:>5.2f}  "
            f"{name:<{name_width}}{marker}"
        )

    scores = [item.score for item in all_results]
    print()
    if len(shown) != len(all_results):
        print(f"Showing {len(shown)} of {len(all_results)} Python files (highest scores first).")
    print(
        f"Scanned {len(all_results)} Python files: "
        f"mean {statistics.mean(scores):.1f}, median {statistics.median(scores):.1f}, "
        f"max {max(scores)}."
    )
    print("Scale: 0 = loosely coupled, 10 = highly coupled. '!' marks files that did not parse.")
    print("Ce=fan-out (imports), Ca=fan-in (imported by), I=Ce/(Ce+Ca) instability.")
    for item in all_results:
        if item.error:
            print(f"  ! {display_path(item.path, root)}: {item.error}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args(argv: list[str]) -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Score every Python file in the repo for coupling (0-10).",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=repo_root,
        help=f"directory to scan (default: repo root, {repo_root})",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        metavar="N",
        help="exit with status 1 if any file scores above N (useful in CI)",
    )
    parser.add_argument(
        "--top",
        type=int,
        metavar="N",
        help="only show the N highest-scoring files",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    root = args.root.resolve()

    files = list(iter_python_files(root))
    results = analyze_files(files, root)
    results.sort(key=lambda item: (item.score, item.ce + item.ca, item.ce), reverse=True)

    shown = results
    if args.top is not None:
        if args.top < 1:
            print("--top must be at least 1", file=sys.stderr)
            return 2
        shown = results[: args.top]

    print_report(shown, root, results)

    if args.threshold is not None:
        over = [item for item in results if item.score > args.threshold]
        if over:
            print(
                f"\nFAIL: {len(over)} file(s) score above {args.threshold}.",
                file=sys.stderr,
            )
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
