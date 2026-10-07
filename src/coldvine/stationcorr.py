"""Station-corrected daily series (PREREGISTRATION section 4).

At an anchor station, hourly ERA5-Land at the nearest land cell is aggregated on the station's detected
observation window (per decade; coldvine.stations.windowed). For each calendar month an empirical quantile mapping
from those values to the station's daily Tmax (and Tmin) is fitted over 1985-2014, and applied to that cell's
local-standard-time ERA5-Land daily series for 1950-2025.

Implementation choices (the registration does not spell them out; logged as interpretations):
- the mapping uses the days on which both the station value and the windowed ERA5-Land value exist;
- quantiles at 0.5%, 1.5%, ..., 99.5% (100 points), linear interpolation between them; beyond the outermost
  quantiles the correction at that end is applied as a constant shift;
- if a corrected Tmin exceeds the corrected Tmax on a day, Tmin is set to Tmax (counted and reported).
The hourly values used for chill (section 5b) are each day's ERA5-Land hourly trace rescaled to the corrected
Tmin/Tmax (coldvine.hourly.rescale_hourly).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from coldvine.stations import windowed

PROBS = (np.arange(100) + 0.5) / 100


def fit_qm(model: pd.Series, obs: pd.Series, years=(1985, 2014)) -> dict:
    """Per calendar month: (model quantiles, observed quantiles) on the days both exist in `years`."""
    d = pd.concat([model.rename("m"), obs.rename("o")], axis=1).dropna()
    d = d[(d.index.year >= years[0]) & (d.index.year <= years[1])]
    out = {}
    for month, g in d.groupby(d.index.month):
        out[month] = (np.quantile(g.m.to_numpy(), PROBS), np.quantile(g.o.to_numpy(), PROBS))
    return out


def apply_qm(series: pd.Series, qm: dict) -> pd.Series:
    """Map each value through its month's transfer function (constant shift beyond the end quantiles)."""
    out = pd.Series(np.nan, index=series.index)
    for month, (mq, oq) in qm.items():
        sel = series.index.month == month
        v = series.to_numpy()[sel]
        y = np.interp(v, mq, oq)
        y = np.where(v < mq[0], v + (oq[0] - mq[0]), y)
        y = np.where(v > mq[-1], v + (oq[-1] - mq[-1]), y)
        out[sel] = y
    return out


def windowed_by_decade(hourly_utc: pd.Series, offset_h: int, reading_hours: dict, stat: str) -> pd.Series:
    """ERA5-Land aggregated on the station's window, with the detected reading hour of each decade
    (reading_hours: {(first_year, last_year): hour})."""
    parts = []
    for (y0, y1), h in reading_hours.items():
        w = windowed(hourly_utc, offset_h, int(h), stat)
        parts.append(w[(w.index.year >= y0) & (w.index.year <= y1)])
    return pd.concat(parts).sort_index()


def correct_daily(daily_lst: pd.DataFrame, qm_max: dict, qm_min: dict) -> tuple[pd.DataFrame, int]:
    """Corrected daily Tmax/Tmin (columns tasmax, tasmin) and the number of days where Tmin was capped at Tmax."""
    tx = apply_qm(daily_lst.tasmax, qm_max)
    tn = apply_qm(daily_lst.tasmin, qm_min)
    bad = tn > tx
    return pd.DataFrame({"tasmax": tx, "tasmin": tn.where(~bad, tx)}), int(bad.sum())
