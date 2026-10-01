"""Observed bud cold hardiness (LT50) tables used to check hardiness models.

- NYUS.2.3 standardized table (Wang et al. 2024, Hortic Res 11:uhad286; github.com/imbaterry11/NYUS.2, MIT licence): one row per cultivar,
  site (lat/lon) and date, with the data source of each row.
- NYUS.1 data (Kovaleski et al. 2023; github.com/apkovaleski/NYUS.1_CHmodel): individual low-temperature
  exotherms (LTE) at Geneva, NY; NYUS.1 was fitted to per-date means across labs.

Dormant seasons are labelled by the year of their spring (Aug 2014 - Jul 2015 = 2015), as in the NYUS.1 code.
"""
from __future__ import annotations

import pandas as pd

# approximate site groups (degrees); used to separate calibration sites from independent ones
REGIONS = [
    ("Geneva NY", lambda la, lo: abs(la - 42.88) < 0.05 and abs(lo + 77.03) < 0.05),
    ("Prosser WA", lambda la, lo: abs(la - 46.25) < 0.05 and abs(lo + 119.74) < 0.05),
    ("Madison WI", lambda la, lo: abs(la - 43.06) < 0.05 and abs(lo + 89.53) < 0.05),
    ("Portland NY (Lake Erie)", lambda la, lo: abs(la - 42.37) < 0.05 and abs(lo + 79.49) < 0.05),
    ("Niagara ON", lambda la, lo: 43.0 < la < 43.3 and -79.6 < lo < -79.0),
    ("Lake Erie North Shore ON", lambda la, lo: 41.9 < la < 42.1 and -83.0 < lo < -82.6),
    ("Prince Edward County ON", lambda la, lo: 43.9 < la < 44.0 and -77.5 < lo < -77.0),
    ("Quebec", lambda la, lo: 45.0 < la < 46.3 and -74.2 < lo < -72.9),
    ("Okanagan BC", lambda la, lo: 49.0 < la < 50.1 and -119.8 < lo < -119.3),
    ("Nova Scotia", lambda la, lo: 44.8 < la < 45.2 and -64.6 < lo < -64.2),
    ("Michigan", lambda la, lo: 42.0 < la < 45.0 and -86.5 < lo < -85.4),
]


def season(dates: pd.Series, first_month: int = 8) -> pd.Series:
    """Dormant-season label: year of the spring (months >= first_month belong to the next year's season)."""
    d = pd.to_datetime(dates)
    return d.dt.year + (d.dt.month >= first_month).astype(int)


def region(lat: float, lon: float) -> str:
    for name, test in REGIONS:
        if test(lat, lon):
            return name
    return "other"


def read_nyus23(path) -> pd.DataFrame:
    d = pd.read_csv(path)
    d["Date"] = pd.to_datetime(d["Date"])
    d["season"] = season(d["Date"])
    d["region"] = [region(la, lo) for la, lo in zip(d.lat, d.lon)]
    return d


def read_nyus1(path) -> pd.DataFrame:
    """NYUS.1 LTE data as per-date means over labs (what the model was fitted to)."""
    d = pd.read_csv(path)
    d["Date"] = pd.to_datetime(d["Date"], format="%m/%d/%y")
    d["Cultivar"] = d["Cultivar"].str.replace("_", " ")
    m = d.groupby(["Cultivar", "Date"], as_index=False).agg(LTE=("LTE", "mean"), n_buds=("LTE", "size"))
    m["season"] = season(m["Date"])
    return m


def match_dates(a: pd.DataFrame, b: pd.DataFrame, value_a: str, value_b: str, tol: float = 3.0) -> pd.DataFrame:
    """Rows of `a` with a same-cultivar, same-date row in `b`; `same_value` if the values agree within tol degC."""
    j = a.merge(b[["Cultivar", "Date", value_b]], on=["Cultivar", "Date"], how="left", suffixes=("", "_b"))
    j["in_b"] = j[value_b].notna()
    j["same_value"] = (j[value_a] - j[value_b]).abs() <= tol
    return j
