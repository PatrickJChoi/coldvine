"""Snow-season metrics and the S1 historical adjustment for screening Rule B (PREREGISTRATION section 7; DATA_PLAN 4b).

Definitions fixed by the PI on 2026-10-08, before any model snow was opened:
- snow-covered day: SWE >= 3 kg m-2 (station snow depth: >= 1 cm);
- continuous winter snow cover in a season (1 Aug - 31 Jul): a run of >= 30 consecutive snow-covered days;
- onset / melt date: first / last day of the season's longest snow-covered run (day of season, 1 Aug = 0);
  duration: its length; peak SWE: the season's maximum.
S1 adjustment, historical period: quantile delta mapping (Cannon et al. 2015) with singularity stochastic removal
(Vrac et al. 2016). Over the calibration period itself QDM's delta is 1, so it reduces to empirical quantile mapping of
the model's values onto the reference's, per calendar month and reference cell; SSR replaces zeros (values below a
threshold th, the smallest positive value in either series) by uniform random values in (0, th) before mapping and
sets mapped values below th back to zero.
"""
from __future__ import annotations

import numpy as np

SNOW_DAY_SWE = 3.0          # kg m-2
SNOW_DAY_DEPTH_MM = 10.0    # station SNWD, mm
CONTINUOUS_DAYS = 30


def longest_run(mask) -> tuple[int, int, int]:
    """(start, end, length) of the longest run of True (first one if tied); (-1, -1, 0) if none."""
    m = np.asarray(mask, bool)
    if not m.any():
        return -1, -1, 0
    edges = np.flatnonzero(np.diff(np.r_[0, m.astype(int), 0]))
    starts, ends = edges[::2], edges[1::2]
    k = int(np.argmax(ends - starts))
    return int(starts[k]), int(ends[k] - 1), int(ends[k] - starts[k])


def season_metrics(values, threshold: float = SNOW_DAY_SWE) -> dict:
    """Metrics of one season's daily series (from 1 August). NaN days count as not snow-covered."""
    v = np.asarray(values, float)
    s, e, n = longest_run(np.nan_to_num(v, nan=-1.0) >= threshold)
    return {"continuous": n >= CONTINUOUS_DAYS, "onset": s if n else np.nan, "melt": e if n else np.nan,
            "duration": n, "peak": float(np.nanmax(v)) if np.isfinite(v).any() else np.nan}


def ssr_qm(model, ref, rng=None) -> np.ndarray:
    """Historical S1 adjustment of one cell-month: SSR + empirical quantile mapping of model onto ref."""
    rng = rng or np.random.default_rng(0)
    x, y = np.asarray(model, float), np.asarray(ref, float)
    pos = np.r_[x[x > 0], y[y > 0]]
    if pos.size == 0:
        return np.zeros_like(x)
    th = pos.min()
    xs = np.where(x < th, rng.uniform(0, th, x.size), x)
    ys = np.where(y < th, rng.uniform(0, th, y.size), y)
    ranks = (np.argsort(np.argsort(xs)) + 0.5) / xs.size
    out = np.quantile(ys, ranks)
    return np.where(out < th, 0.0, out)
