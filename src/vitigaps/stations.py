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


def nearest_land_cell(field, lat: float, lon: float, lat_name="latitude", lon_name="longitude") -> tuple[float, float]:
    """(lat, lon) of the grid cell nearest the station that has data (ERA5-Land is missing over sea).
    `field` is a 2-D DataArray (lat, lon), e.g. one time step. Distance on the sphere is approximated by
    scaling longitude differences with cos(latitude), which is adequate at these distances."""
    la, lo = np.meshgrid(field[lat_name].values, field[lon_name].values, indexing="ij")
    ok = np.asarray(field.transpose(lat_name, lon_name).notnull())
    if not ok.any():
        raise ValueError("no land cell in field")
    d2 = (la - lat) ** 2 + ((lo - lon) * np.cos(np.deg2rad(lat))) ** 2
    d2[~ok] = np.inf
    i, j = np.unravel_index(np.argmin(d2), d2.shape)
    return float(la[i, j]), float(lo[i, j])


def _hour(obs_time) -> float | None:
    """NOAA HOMR observation time ('0700', '1730', '2400') as hours; None if missing."""
    s = str(obs_time).strip()
    if not s.isdigit() or len(s) != 4:
        return None
    return int(s[:2]) + int(s[2:]) / 60


def _circ(a: float, b: float) -> float:
    """Distance between two clock hours (24 and 0 are the same)."""
    d = abs(a - b) % 24
    return min(d, 24 - d)


def anchor_eligible(windows: pd.DataFrame, tol_h: float = 2.0) -> tuple[bool, str]:
    """Can a station anchor a site? `windows`: one row per decade with reading_hour_tmax and homr_obs_time.
    Rule (PREREGISTRATION section 4): the detected reading hour agrees with the HOMR observation time within
    tol_h in every decade; where HOMR gives no time for some decade, the detected hour must instead be stable
    within tol_h across all decades."""
    det = windows.reading_hour_tmax.astype(float).tolist()
    homr = [_hour(x) for x in windows.homr_obs_time]
    if all(h is not None for h in homr):
        worst = max(_circ(d, h) for d, h in zip(det, homr))
        return worst <= tol_h, f"vs HOMR: max {worst:.1f} h"
    spread = max(_circ(a, b) for a in det for b in det)
    return spread <= tol_h, f"no HOMR time; spread {spread:.1f} h"
