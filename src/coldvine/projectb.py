"""Project B (H-B1) components: B3 soil-temperature transfer, root-zone exposure and the S2 degree-day snow model.

Specifications fixed by the PI on 2026-10-09 (before any future output; RESEARCH_LOG.md):
- B3: OLS per region and calendar month (Nov-Apr) on ERA5-Land cell-days 1985-2014. Target: daily minimum soil
  temperature (layer 2, 7-28 cm; layer 3 as sensitivity). Predictors: 7-day and 30-day mean air temperature (daily
  mean = (Tmax + Tmin) / 2, trailing means ending on the day), L = log(1 + SWE[kg m-2]), and T7 x L, T30 x L.
  Validation: hold out whole winters; train on snowy winters (region-mean Nov-Apr SWE above the median), test on
  low-snow winters.
- Exposure (PREREGISTRATION section 3): winter (Nov-Apr) days with daily minimum soil temperature below the root
  threshold (primary -5.8 degC), per cell and winter.
- S2: snowfall = precipitation on days with Tmean < 1 degC; melt = DDF x max(Tmean - 0 degC, 0), limited to the
  snowpack; DDF (kg m-2 degC-1 day-1) calibrated per region by driving S2 with ERA5-Land's own temperature and
  precipitation, minimising the RMSE against ERA5-Land SWE (1985-2014) over a grid of DDF values.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MONTHS = [11, 12, 1, 2, 3, 4]
ROOT_LT50 = -5.8
DDF_GRID = np.round(np.arange(0.5, 8.01, 0.25), 2)


def features(tmean: np.ndarray, swe: np.ndarray) -> np.ndarray:
    """Design matrix (days x cells x 6): 1, T7, T30, L, T7*L, T30*L; NaN where a trailing window is incomplete."""
    t = np.asarray(tmean, float)
    c = np.cumsum(np.vstack([np.zeros((1,) + t.shape[1:]), t]), axis=0)
    def trailing(k):
        out = np.full_like(t, np.nan)
        out[k - 1:] = (c[k:] - c[:-k]) / k
        return out
    t7, t30 = trailing(7), trailing(30)
    L = np.log1p(np.maximum(np.asarray(swe, float), 0))
    return np.stack([np.ones_like(t), t7, t30, L, t7 * L, t30 * L], axis=-1)


def fit_b3(X: np.ndarray, y: np.ndarray, months: np.ndarray, train: np.ndarray | None = None) -> dict:
    """OLS coefficients per calendar month. X: days x cells x 6; y: days x cells; months: days; train: days bool."""
    coef = {}
    for m in MONTHS:
        sel = (months == m) if train is None else (months == m) & train
        A = X[sel].reshape(-1, X.shape[-1])
        b = y[sel].ravel()
        ok = np.isfinite(A).all(axis=1) & np.isfinite(b)
        coef[m] = np.linalg.lstsq(A[ok], b[ok], rcond=None)[0]
    return coef


def predict_b3(coef: dict, X: np.ndarray, months: np.ndarray) -> np.ndarray:
    out = np.full(X.shape[:-1], np.nan)
    for m, c in coef.items():
        sel = months == m
        out[sel] = X[sel] @ c
    return out


def exposure(soil_min: np.ndarray, months: np.ndarray, winters: np.ndarray, threshold: float = ROOT_LT50,
             offset: float = 0.0) -> pd.DataFrame:
    """Days per winter (Nov-Apr) with soil_min + offset < threshold, per cell (columns); rows = winters."""
    sel = np.isin(months, MONTHS)
    below = (np.asarray(soil_min, float) + offset < threshold) & sel[:, None]
    df = pd.DataFrame(below.astype(int))
    df["winter"] = winters
    return df[sel].groupby("winter").sum()


def degree_day_snow(tmean: np.ndarray, precip: np.ndarray, ddf: float, t_snow: float = 1.0, t_melt: float = 0.0) -> np.ndarray:
    """Daily SWE (kg m-2) from daily mean temperature and precipitation (mm = kg m-2); time on axis 0."""
    t, p = np.asarray(tmean, float), np.asarray(precip, float)
    swe = np.zeros_like(t)
    s = np.zeros(t.shape[1:])
    for i in range(t.shape[0]):
        s = s + np.where(t[i] < t_snow, p[i], 0.0)
        s = np.maximum(s - ddf * np.maximum(t[i] - t_melt, 0.0), 0.0)
        swe[i] = s
    return swe


def calibrate_ddf(tmean, precip, swe_ref, grid=DDF_GRID) -> tuple[float, float]:
    """DDF minimising the RMSE of S2 SWE against the reference SWE (all cells and days with a reference value)."""
    ref = np.asarray(swe_ref, float)
    best = (np.nan, np.inf)
    for d in grid:
        e = degree_day_snow(tmean, precip, d) - ref
        r = float(np.sqrt(np.nanmean(e ** 2)))
        if r < best[1]:
            best = (float(d), r)
    return best
