"""Trend test for H-A2a (PREREGISTRATION section 6): Sen's slope with the modified Mann-Kendall test of Hamed & Rao
(1998, doi:10.1016/S0022-1694(97)00125-X) for autocorrelated series.

Modified test, as in Hamed & Rao (1998) and pymannkendall's hamed_rao_modification_test: the series is detrended
with Sen's slope, the autocorrelations of its ranks at all lags are computed, only those significant at 5%
(|r_k| > 1.96 / sqrt(n)) are kept, and the variance of S is inflated by
n/n* = 1 + 2 / (n (n-1) (n-2)) * sum_k (n-k) (n-k-1) (n-k-2) r_k. Ties are handled in var(S).
Confidence interval of Sen's slope: the rank-based interval of Gilbert (1987), with the modified var(S).
"""
from __future__ import annotations

import numpy as np
from scipy import stats


def sen_slope(x, y) -> float:
    x, y = np.asarray(x, float), np.asarray(y, float)
    i, j = np.triu_indices(len(x), 1)
    return float(np.median((y[j] - y[i]) / (x[j] - x[i])))


def _pair_slopes(x, y) -> np.ndarray:
    i, j = np.triu_indices(len(x), 1)
    return np.sort((y[j] - y[i]) / (x[j] - x[i]))


def _var_s(y) -> float:
    n = len(y)
    _, t = np.unique(y, return_counts=True)
    return (n * (n - 1) * (2 * n + 5) - (t * (t - 1) * (2 * t + 5)).sum()) / 18


def modified_mk(x, y, alpha: float = 0.05) -> dict:
    """Sen's slope, S, the Hamed-Rao corrected variance, z, two-sided p, and the slope's (1 - alpha) CI."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(y)
    i, j = np.triu_indices(n, 1)
    s = float(np.sign(y[j] - y[i]).sum())
    slope = sen_slope(x, y)
    detr = np.round(y - slope * x, 10)              # pairs that define the slope are exact ties: keep them tied
    r = stats.rankdata(detr)
    r = r - r.mean()
    denom = (r ** 2).sum()
    acf = np.array([(r[:-k] * r[k:]).sum() / denom for k in range(1, n)])
    lim = stats.norm.ppf(0.975) / np.sqrt(n)
    k = np.arange(1, n)
    sig = np.abs(acf) > lim
    ratio = 1 + 2 / (n * (n - 1) * (n - 2)) * ((n - k) * (n - k - 1) * (n - k - 2) * acf)[sig].sum()
    var = _var_s(y) * ratio
    z = (s - np.sign(s)) / np.sqrt(var) if s != 0 else 0.0
    p = float(2 * (1 - stats.norm.cdf(abs(z))))
    sl = _pair_slopes(x, y)
    c = stats.norm.ppf(1 - alpha / 2) * np.sqrt(var)
    m1, m2 = (len(sl) - c) / 2, (len(sl) + c) / 2
    lo = float(np.interp(m1 - 1, np.arange(len(sl)), sl)) if m1 >= 1 else float(sl[0])
    hi = float(np.interp(m2, np.arange(len(sl)), sl)) if m2 <= len(sl) - 1 else float(sl[-1])
    return {"n": n, "slope": slope, "s": s, "var_s": float(var), "n_over_nstar": float(ratio), "z": float(z),
            "p": p, "slope_lo": lo, "slope_hi": hi}
