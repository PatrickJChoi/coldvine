"""GHCN-Daily station data: read, quality-filter, and find each station's effective observation day.

GHCN-Daily TMAX/TMIN are for the station's observation day, which differs by network: US Weather Service
stations use calendar days in local standard time, US cooperative (COOP) stations the 24 h ending at the
observer's reading time (which can change over the record), and other networks their own conventions.
`window_scores` finds the effective day empirically: it aggregates hourly ERA5-Land at the station to
24 h windows ending at each local-standard hour and correlates their day-to-day changes with the station's.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

BY_STATION = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/by_station/{id}.csv.gz"
COLS = ["id", "date", "element", "value", "mflag", "qflag", "sflag", "obs_time"]


def read_ghcnd_csv(path) -> pd.DataFrame:
    """One station's by_station CSV (optionally gzipped) -> long DataFrame."""
    df = pd.read_csv(path, header=None, names=COLS, dtype={"obs_time": str, "mflag": str, "qflag": str,
                                                           "sflag": str, "element": str})
    df["date"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d")
    return df


def station_daily(raw: pd.DataFrame) -> pd.DataFrame:
    """Daily TMAX/TMIN in degC, dropping values with any GHCN quality flag (Q-FLAG not blank)."""
    t = raw[raw.element.isin(["TMAX", "TMIN"]) & raw.qflag.isna()]
    wide = t.pivot_table(index="date", columns="element", values="value", aggfunc="first") / 10.0
    obs = raw[raw.element == "TMAX"].set_index("date")["obs_time"]
    out = pd.DataFrame({"tasmax": wide.get("TMAX"), "tasmin": wide.get("TMIN")})
    out["obs_time"] = obs.reindex(out.index)
    return out.sort_index()


def windowed(hourly_utc: pd.Series, utc_offset_h: int, reading_hour: int, stat: str) -> pd.Series:
    """Daily max or min of the 24 hourly values in (R-24 h, R] local standard time, where R is the reading
    hour (a max/min thermometer read and reset at R includes the value at R), labelled by the reading date.
    reading_hour=24 means a midnight reading at the end of the day (the NWS "2400" convention)."""
    s = hourly_utc.copy()
    s.index = s.index + pd.Timedelta(hours=utc_offset_h + 23 - reading_hour)
    g = s.groupby(s.index.normalize())
    agg = g.max() if stat == "max" else g.min()
    return agg[g.count() == 24]


def window_scores(station: pd.Series, hourly_utc: pd.Series, utc_offset_h: int, stat: str,
                  reading_hours=range(1, 25)) -> pd.Series:
    """Correlation of day-to-day changes (station vs windowed ERA5-Land) for each candidate reading hour."""
    st = station.asfreq("D")                     # complete daily index: differences never jump a gap
    out = {}
    for h in reading_hours:
        w = windowed(hourly_utc, utc_offset_h, h, stat).reindex(st.index)
        d = pd.concat([st.diff(), w.diff()], axis=1).dropna()
        out[h] = d.iloc[:, 0].corr(d.iloc[:, 1]) if len(d) > 30 else np.nan
    return pd.Series(out, name=f"corr_{stat}")
