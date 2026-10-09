"""Decision criteria for the future hypotheses (PREREGISTRATION section 8).

Within one product (IPCC AR6, Approach C, adapted to 30-year periods):
- a model's change d is significant if |d| > gamma = sqrt(2/30) * 1.645 * sigma, sigma = interannual SD of the metric
  in the model's linearly detrended 1985-2014 run;
- robust increase / decrease: >= 66% of models significant and >= 80% of models agree on the sign;
  conflicting: >= 66% significant but < 80% agree (not robust); no robust change: < 66% significant.
  "Agree on the sign" is read as: the share of models whose change has the sign of the ensemble median.
Tiers per hypothesis and region, primary scenario and period (hypothesised direction +1 or -1):
- (a) supported: robust change in the hypothesised direction in both products, and ensemble medians >= SESOI in
  that direction in both;
- (b) product-dependent: robust in the hypothesised direction in only one product, or in both without the SESOI in
  both; "(b), contrary": a robust contrary change in only one product;
- (c) no robust change: no robust change in either product;
- refuted: robust contrary change in both products, or tier (c) with both ensemble medians within +-SESOI.
"""
from __future__ import annotations

import numpy as np

SIG_SHARE, AGREE_SHARE = 0.66, 0.80


def gamma(sigma: float) -> float:
    return float(np.sqrt(2 / 30) * 1.645 * sigma)


def detrended_sd(values) -> float:
    y = np.asarray(values, float)
    y = y[np.isfinite(y)]
    if len(y) < 3:
        return float("nan")
    x = np.arange(len(y), dtype=float)
    res = y - np.polyval(np.polyfit(x, y, 1), x)
    return float(res.std(ddof=1))


def product_class(changes, sigmas) -> dict:
    d, s = np.asarray(changes, float), np.asarray(sigmas, float)
    ok = np.isfinite(d) & np.isfinite(s)
    d, s = d[ok], s[ok]
    n = len(d)
    if n == 0:
        return {"n": 0, "median": np.nan, "share_significant": np.nan, "share_agree": np.nan, "class": "no data"}
    sig = np.abs(d) > np.sqrt(2 / 30) * 1.645 * s
    med = float(np.median(d))
    agree = float(np.mean(np.sign(d) == np.sign(med))) if med != 0 else 0.0
    share_sig = float(sig.mean())
    if share_sig >= SIG_SHARE and agree >= AGREE_SHARE:
        cls = "robust increase" if med > 0 else "robust decrease"
    elif share_sig >= SIG_SHARE:
        cls = "conflicting"
    else:
        cls = "no robust change"
    return {"n": n, "median": med, "share_significant": share_sig, "share_agree": agree, "class": cls,
            "n_significant": int(sig.sum())}


def tier(nex: dict, isimip: dict, direction: int, sesoi: float) -> str:
    want = "robust increase" if direction > 0 else "robust decrease"
    contra = "robust decrease" if direction > 0 else "robust increase"
    prods = [nex, isimip]
    robust_dir = [p["class"] == want for p in prods]
    robust_con = [p["class"] == contra for p in prods]
    meets = [direction * p["median"] >= sesoi for p in prods]
    if all(robust_con):
        return "refuted"
    if all(robust_dir) and all(meets):
        return "(a) supported"
    if any(robust_dir):
        return "(b) product-dependent"
    if any(robust_con):
        return "(b) product-dependent, contrary"
    if all(abs(p["median"]) <= sesoi for p in prods):
        return "refuted"
    return "(c) no robust change"
