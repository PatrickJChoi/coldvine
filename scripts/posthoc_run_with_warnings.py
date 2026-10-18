"""POST HOC audit (2026-10-17): rerun an analysis script with its warning filters disabled and count every warning.

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\posthoc_run_with_warnings.py scripts\\historical_analyses.py

Calls to warnings.simplefilter / filterwarnings with action "ignore" made by the script are dropped; every warning is
shown ("always") and counted by category, message (first 160 characters), source line and innermost project caller.
The script itself runs
unchanged and writes its usual outputs (compare them with git afterwards). Local numpy errstate blocks in
src/coldvine are not affected (they silence floating-point warnings only; reviewed separately).
Output: docs/audit/warnings_<script>.csv
"""
from __future__ import annotations

import collections
import runpy
import sys
import warnings
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COUNT: collections.Counter = collections.Counter()
_simplefilter, _filterwarnings = warnings.simplefilter, warnings.filterwarnings


def _sf(action, *a, **k):
    if action != "ignore":
        _simplefilter(action, *a, **k)


def _fw(action, *a, **k):
    if action != "ignore":
        _filterwarnings(action, *a, **k)


def _caller() -> str:
    """Innermost project frame (scripts/ or src/coldvine/, not this file) and its loop labels, if any."""
    f = sys._getframe(2)
    while f is not None:
        path = Path(f.f_code.co_filename)
        if ROOT in path.parents and ".venv" not in path.parts and path.name != Path(__file__).name:
            ctx = {k: f.f_locals[k] for k in ("name", "level", "region", "hypothesis", "outcome", "product")
                   if k in f.f_locals and isinstance(f.f_locals[k], str)}
            return f"{path.name}:{f.f_lineno}" + (f" {ctx}" if ctx else "")
        f = f.f_back
    return "-"


def _show(message, category, filename, lineno, file=None, line=None):
    COUNT[(category.__name__, " ".join(str(message).split())[:160], f"{Path(filename).name}:{lineno}", _caller())] += 1


def main():
    script = Path(sys.argv[1]).resolve()
    sys.argv = [str(script)] + sys.argv[2:]
    _simplefilter("always")
    warnings.simplefilter, warnings.filterwarnings, warnings.showwarning = _sf, _fw, _show
    try:
        runpy.run_path(str(script), run_name="__main__")
    finally:
        out = ROOT / "docs/audit"
        out.mkdir(parents=True, exist_ok=True)
        rows = [{"category": c, "message": m, "source": s, "project_caller": pc, "count": n}
                for (c, m, s, pc), n in COUNT.most_common()]
        pd.DataFrame(rows, columns=["category", "message", "source", "project_caller", "count"]).to_csv(
            out / f"warnings_{script.stem}.csv", index=False)
        print(f"[audit] {script.name}: {sum(COUNT.values())} warnings, {len(COUNT)} distinct", file=sys.stderr)


if __name__ == "__main__":
    main()
