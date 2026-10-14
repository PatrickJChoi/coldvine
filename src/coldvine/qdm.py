"""Quantile delta mapping applied to the historical (reference) series (PREREGISTRATION section 5; Cannon, Sobie &
Murdock 2015, doi:10.1175/JCLI-D-14-00754.1).

The registered primary route keeps the historical day-to-day sequence: each day's reference value x, at its
non-exceedance probability tau within its calendar month (reference climatology, 1985-2014), receives the model's
change at that quantile:
- additive (temperature):        x' = x + [F_fut^-1(tau) - F_hist^-1(tau)]
- multiplicative (snow, precip): x' = x * delta, delta = F_fut^-1(tau) / F_hist^-1(tau), with the trace handling of
  Cannon's QDM (MBC R package 0.10-8, MBC-QDM.R, function QDM): values below trace.calc = 0.5 * trace are replaced
  by uniform random values in (eps, trace.calc) in all three series; delta is capped at ratio.max = 2 where it exceeds
  2 and F_hist^-1(tau) < ratio.max.trace = 10 * trace; results below trace are set to zero.
  Trace (correction of 2026-10-14, published defaults): precipitation 0.1 mm/day (ISIMIP3BASD 3.0.2,
  application_example.sh: --lower-threshold .0000011574 kg m-2 s-1 for pr); snow water equivalent 0.05 kg m-2 (MBC's
  default trace; neither source sets one for snow). The first implementation used the smallest positive value as
  the threshold and no cap; ratios of near-zero quantiles then blew up (RESEARCH_LOG.md, 2026-10-14).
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


TRACE = {"pr": 0.1, "snw": 0.05}       # mm/day (ISIMIP3BASD), kg m-2 (MBC default)


def delta_multiplicative(ref, hist, fut, rng=None, trace: float = 0.05) -> np.ndarray:
    rng = rng or np.random.default_rng(0)
    ref, hist, fut = (np.asarray(a, float) for a in (ref, hist, fut))
    calc, eps = 0.5 * trace, np.finfo(float).eps
    r, h, f = (np.where(a < calc, rng.uniform(eps, calc, a.size), a) for a in (ref, hist, fut))
    t = _tau(r)
    qh = np.quantile(h, t)
    delta = np.quantile(f, t) / qh
    delta = np.where((delta > 2.0) & (qh < 10 * trace), 2.0, delta)
    out = r * delta
    return np.where(out < trace, 0.0, out)


def apply_by_month(ref_values, ref_months, hist_values, hist_months, fut_values, fut_months, kind="additive", rng=None,
                   trace: float = 0.05):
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
            out[rs] = delta_multiplicative(ref_values[rs], h, f, rng, trace)
    return out
