"""Winter (DJF) temperature-variability metrics for daily series on any calendar.

Input: a DataFrame with integer columns year, month, day and float columns tasmax, tasmin (degC), one row
per day in time order. Month/year labels (not datetimes) are used, so 365_day and 360_day model calendars
work. A winter is Dec-Jan-Feb labelled by its January year (Dec 1984 - Feb 1985 = 1985).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WARM_THRESHOLD_C = 5.0      # "midwinter warm day": Tmax above this (a working definition for the pilot)
SPELL_MIN_DAYS = 3
THAW_THRESHOLD_C = 0.0      # thaw day: Tmax above 0 degC (PI 2026-09-26: secondary Project A metric)


def run_lengths(mask) -> np.ndarray:
    """Lengths of consecutive True runs, e.g. [T,T,F,T] -> [2, 1]."""
    m = np.asarray(mask, dtype=int)
    edges = np.flatnonzero(np.diff(np.r_[0, m, 0]))
    return edges[1::2] - edges[0::2]


def winter_metrics(df: pd.DataFrame, warm_c: float = WARM_THRESHOLD_C, spell_days: int = SPELL_MIN_DAYS) -> pd.DataFrame:
    """One row per complete DJF winter: means, day-to-day variability, thaw days, warm days/spells, coldest night."""
    d = df.assign(winter=np.where(df.month == 12, df.year + 1, df.year))
    d = d[d.month.isin([12, 1, 2])]
    rows = []
    for w, g in d.groupby("winter", sort=True):
        if g.month.nunique() < 3:
            continue
        g = g.assign(order=g.month.map({12: 0, 1: 1, 2: 2})).sort_values(["order", "day"])
        tn, tx = g.tasmin.to_numpy(float), g.tasmax.to_numpy(float)
        warm = tx > warm_c
        anom = tn - pd.Series(tn).rolling(15, center=True, min_periods=5).mean().to_numpy()
        rows.append({"winter": w, "mean_tmin": tn.mean(), "mean_tmax": tx.mean(), "sd_tmin": tn.std(ddof=1),
                     "sd_dtmin": np.diff(tn).std(ddof=1), "sd_dtmax": np.diff(tx).std(ddof=1),
                     "lag1_ac_tmin_anom": pd.Series(anom).autocorr(1) if np.nanstd(anom) > 0 else np.nan,
                     "thaw_days": int((tx > THAW_THRESHOLD_C).sum()), "days_tmax_gt_warm": int(warm.sum()),
                     "warm_spells": int((run_lengths(warm) >= spell_days).sum()), "coldest_night": tn.min()})
    return pd.DataFrame(rows)
