"""Find the day definition of a gridded daily Tmax/Tmin product (e.g. GMFD for NEX, W5E5 for ISIMIP3b).

A daily product built on calendar days of a fixed UTC offset h takes the max/min over hours 00-24 of that
zone. Its day-to-day changes then track those of hourly data aggregated on the same window more closely
than on any other window, so scanning h and taking the best correlation of day-to-day changes identifies
the product's day boundary. UTC days predict h = 0 everywhere; local days predict each region's offset.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from coldvine.stations import windowed


def offset_scores(ref_daily: pd.Series, hourly_utc: pd.Series, stat: str,
                  offsets=range(-12, 13)) -> pd.DataFrame:
    """Correlation and RMSE of day-to-day changes: reference vs hourly data on zone-h calendar days, per h."""
    ref = ref_daily.asfreq("D")                  # complete daily index: differences never jump a gap
    rows = []
    for h in offsets:
        agg = windowed(hourly_utc, h, 23, stat).reindex(ref.index)
        d = pd.concat([ref.diff(), agg.diff()], axis=1).dropna()
        ok = len(d) > 30
        rows.append({"offset_h": h, "n_days": len(d),
                     "corr": d.iloc[:, 0].corr(d.iloc[:, 1]) if ok else np.nan,
                     "rmse": float(np.sqrt(((d.iloc[:, 0] - d.iloc[:, 1]) ** 2).mean())) if ok else np.nan})
    return pd.DataFrame(rows)
