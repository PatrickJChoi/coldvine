"""POST HOC (not registered; decides nothing; H-A1 stays as registered): H-A1 leave-one-region-out refits, and how the
registered fit handles Primorsky, where every outcome is 0 (perfect separation for its region fixed effect).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\posthoc_ha1_loro.py

Same data and model as the registered primary (scripts/historical_analyses.py: ame_logit; station-corrected sites,
local days, Concord NYUS.1 LT50). Leaving a region out re-standardizes WVI and MDST over the remaining data, as the
registered function does for any input.
Output: docs/phase6/posthoc_ha1_loro.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from historical_analyses import SESOI_FS, ame_logit, verdict_effect

ROOT = Path(__file__).resolve().parents[1]
Y = "fs|NYUS.1 Concord LT50"


def fit(d: pd.DataFrame):
    d = d[[Y, "wvi", "mdst", "region", "season"]].dropna().copy()
    d["y"] = d[Y].astype(float)
    d["zw"] = (d.wvi - d.wvi.mean()) / d.wvi.std(ddof=1)
    d["zm"] = (d.mdst - d.mdst.mean()) / d.mdst.std(ddof=1)
    groups = pd.factorize(d.region.astype(str) + "|" + d.season.astype(str))[0]
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        res = smf.logit("y ~ zw + zm + C(region)", d).fit(cov_type="cluster", cov_kwds={"groups": groups}, disp=0)
    return d, res, [str(x.message)[:90] for x in w]


def main():
    site = pd.read_pickle(ROOT / "outputs/phase6/outcomes_site.pkl")
    d = site[(site.series == "station-corrected") & (site.daydef == "local")]
    rows = []
    for left_out in [None, "finger_lakes", "minusinsk", "mountain_grove", "primorsky"]:
        sub = d if left_out is None else d[d.region != left_out]
        r = ame_logit(sub, Y)
        rows.append({"analysis": "registered primary (all regions)" if left_out is None else f"without {left_out}",
                     **r, "rule_applied_for_reference": verdict_effect(r["ame_per_sd_wvi"], r["ci_lo"], r["ci_hi"], SESOI_FS)})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "docs/phase6/posthoc_ha1_loro.csv", index=False, float_format="%.4f")
    print(out[["analysis", "n", "events", "ame_per_sd_wvi", "ci_lo", "ci_hi", "beta_wvi", "rule_applied_for_reference"]].to_string())

    # Primorsky in the registered fit
    dd, res, warn = fit(d)
    print("\nconverged:", res.mle_retvals.get("converged"), "iterations:", res.mle_retvals.get("iterations"))
    print("warnings:", warn)
    print(pd.DataFrame({"coef": res.params, "se": res.bse}).round(3).to_string())
    p = res.predict(dd)
    print("max fitted p, Primorsky:", float(p[dd.region == "primorsky"].max()))
    me_all = res.get_margeff(at="overall", method="dydx").summary_frame().loc["zw"]
    keep = (dd.region != "primorsky").to_numpy()
    b = res.params["zw"]
    pp = p.to_numpy()
    print("AME over all obs:", round(me_all["dy/dx"], 4), " same fit, averaged over non-Primorsky obs only:",
          round(float(np.mean(b * pp[keep] * (1 - pp[keep]))), 4), " share of obs that are Primorsky:", round(1 - keep.mean(), 3))


if __name__ == "__main__":
    main()
