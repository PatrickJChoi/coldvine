"""Quantile delta mapping applied to the historical (reference) series (PREREGISTRATION section 5; Cannon, Sobie &
Murdock 2015, doi:10.1175/JCLI-D-14-00754.1).

The registered primary route keeps the historical day-to-day sequence: each day's reference value x, at its
non-exceedance probability tau within its calendar month (reference climatology, 1985-2014), receives the model's
change at that quantile:
- additive (temperature):        x' = x + [F_fut^-1(tau) - F_hist^-1(tau)]
- multiplicative (snow, precip): x' = x * F_fut^-1(tau) / F_hist^-1(tau), with singularity stochastic removal (Vrac
  et al. 2016): zeros (values below th, the smallest positive value in the three series) become uniform random values
  in (0, th) before the quantiles are taken, and results below th are set back to zero; so changes in how often there
  is snow or rain are carried through.
F_hist and F_fut are the model's empirical quantile functions per calendar month over its 1985-2014 run and the future
period, on the model's own days. Quantiles are evaluated at tau by linear interpolation of the sorted values.
"""
from __future__ import annotations

import numpy as np


def _tau(x: np.ndarray) -> np.ndarray:
    """Non-exceedance probability of each value within its own sample (mid-rank / n)."""
    r = np.argsort(np.argsort(x, kind="mergesort"), kind="mergesort")
    return (r + 0.5) / len(x)


def delta_additive(ref, hist, fut) -> np.ndarray:
    ref, hist, fut = (np.asarray(a, float) for a in (ref, hist, fut))
    t = _tau(ref)
    return ref + (np.quantile(fut, t) - np.quantile(hist, t))


def delta_multiplicative(ref, hist, fut, rng=None) -> np.ndarray:
    rng = rng or np.random.default_rng(0)
    ref, hist, fut = (np.asarray(a, float) for a in (ref, hist, fut))
    pos = np.r_[ref[ref > 0], hist[hist > 0], fut[fut > 0]]
    if pos.size == 0:
        return np.zeros_like(ref)
    th = pos.min()
    r, h, f = (np.where(a < th, rng.uniform(0, th, a.size), a) for a in (ref, hist, fut))
    t = _tau(r)
    out = r * np.quantile(f, t) / np.quantile(h, t)
    return np.where(out < th, 0.0, out)


def apply_by_month(ref_values, ref_months, hist_values, hist_months, fut_values, fut_months, kind="additive", rng=None):
    """Apply the model's month-by-month quantile changes to a reference series (arrays of values and month labels)."""
    rng = rng or np.random.default_rng(0)
    ref_values = np.asarray(ref_values, float)
    out = np.full_like(ref_values, np.nan)
    for m in range(1, 13):
        rs = np.asarray(ref_months) == m
        if not rs.any():
            continue
        h = np.asarray(hist_values, float)[np.asarray(hist_months) == m]
        f = np.asarray(fut_values, float)[np.asarray(fut_months) == m]
        h, f = h[np.isfinite(h)], f[np.isfinite(f)]
        if kind == "additive":
            out[rs] = delta_additive(ref_values[rs], h, f)
        else:
            out[rs] = delta_multiplicative(ref_values[rs], h, f, rng)
    return out
