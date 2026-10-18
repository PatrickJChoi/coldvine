"""POST HOC audit (2026-10-17): for every logit fit in scripts/historical_analyses.py that stops without converging,
record which terms diverge and whether the other estimates change when the same fit is run to a much larger
iteration limit. Reported numbers come from the non-diverging terms (WVI slope, cultivar interactions, MDST), so if
those do not move, non-convergence does not affect them.

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\posthoc_convergence_check.py

Runs historical_analyses.main() unchanged (its outputs are rewritten identically) with Logit.fit wrapped.
Output: docs/audit/convergence_historical_analyses.csv
"""
from __future__ import annotations

import inspect
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.discrete.discrete_model import Logit

import historical_analyses

ROOT = Path(__file__).resolve().parents[1]
ROWS = []
_fit = Logit.fit


def _context() -> dict:
    for fr in inspect.stack()[2:]:
        if fr.filename.endswith("historical_analyses.py") and fr.function == "main":
            return {k: fr.frame.f_locals.get(k) for k in ("level", "name")}
    return {}


def fit(self, *a, **k):
    res = _fit(self, *a, **k)
    if res.mle_retvals.get("converged", True):
        return res
    k2 = dict(k, maxiter=5000)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        long = _fit(self, *a, **k2)
    p0, p1, s0, s1 = res.params, long.params, res.bse, long.bse
    div = p1.abs() > 15
    y = pd.Series(self.endog)
    ROWS.append({**_context(), "formula": self.formula if hasattr(self, "formula") else "",
                 "n": len(y), "events": int(y.sum()),
                 "converged_at_5000": long.mle_retvals.get("converged"),
                 "diverging_terms": "; ".join(f"{t} ({p0[t]:.1f} -> {p1[t]:.1f})" for t in p1.index[div]),
                 "max_abs_change_other_coefs": float((p1[~div] - p0[~div]).abs().max()),
                 "max_abs_change_other_se": float((s1[~div] - s0[~div]).abs().max())})
    return res


def main():
    Logit.fit = fit
    warnings.simplefilter("ignore")
    historical_analyses.main()
    out = pd.DataFrame(ROWS)
    out.to_csv(ROOT / "docs/audit/convergence_historical_analyses.csv", index=False, float_format="%.3g")
    print(out.to_string())


if __name__ == "__main__":
    main()
