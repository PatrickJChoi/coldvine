"""PI item 6: how much do key indices change if daily Tmax/Tmin use UTC days instead of local standard days?

    .venv\\Scripts\\python scripts\\utc_vs_local_days.py

Hourly ERA5-Land 2 m temperature, 1985-2014, one grid cell per region (the cell nearest each site),
from the Open-Meteo archive API (models=era5_land, timezone=GMT). Daily max/min are built twice from the
same hours: UTC days, and local-standard-time days (fixed offset from configs/regions.yaml).
Indices per year, both ways, then the difference local - UTC.
Outputs: docs/phase3/utc_vs_local_by_year.csv, docs/phase3/utc_vs_local_summary.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import xarray as xr
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coldvine.climate import add_season_coords, season_indices  # noqa: E402

RAW = ROOT / "data" / "raw" / "openmeteo_hourly"
Y0, Y1 = 1985, 2014


def hourly(region: str, site: dict) -> pd.Series:
    f = RAW / f"{region}_t2m_{Y0}_{Y1}.json"
    if not f.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=600, params={
            "latitude": site["lat"], "longitude": site["lon"], "start_date": f"{Y0 - 1}-12-31",
            "end_date": f"{Y1 + 1}-01-01", "hourly": "temperature_2m", "models": "era5_land", "timezone": "GMT"})
        r.raise_for_status()
        f.write_text(r.text, encoding="utf-8")
    j = json.loads(f.read_text(encoding="utf-8"))
    return pd.Series(j["hourly"]["temperature_2m"], index=pd.to_datetime(j["hourly"]["time"]), dtype=float), \
        (j["latitude"], j["longitude"])


def daily(h: pd.Series, offset_h: int) -> pd.DataFrame:
    """Daily max/min over the 24 hours of each day in UTC+offset (offset 0 = UTC days)."""
    loc = h.copy(); loc.index = loc.index + pd.Timedelta(hours=offset_h)
    g = loc.groupby(loc.index.normalize())
    d = pd.DataFrame({"tmax": g.max(), "tmin": g.min(), "n": g.count()})
    d = d[d.n == 24]
    return d.loc[f"{Y0}-01-01":f"{Y1}-12-31"]


def indices(d: pd.DataFrame, lat: float) -> pd.DataFrame:
    ds = xr.Dataset({"tmax": (("time", "lat", "lon"), d.tmax.values[:, None, None]),
                     "tmin": (("time", "lat", "lon"), d.tmin.values[:, None, None])},
                    coords={"time": d.index.values, "lat": [lat], "lon": [0.0]})
    ds["tmean"] = (ds.tmax + ds.tmin) / 2
    idx = season_indices(add_season_coords(ds), {}).isel(lat=0, lon=0).to_dataframe()[["GST", "GDD", "HI"]]
    yr = d.index.year
    # Winter / spring metrics (northern hemisphere; all six sites are northern)
    wy = np.where(d.index.month >= 7, yr + 1, yr)                  # winter labelled by its Jan year
    w = d.assign(wy=wy)
    djf = w[w.index.month.isin([12, 1, 2])]
    per = pd.DataFrame(index=idx.index)
    per["abs_min_tmin"] = w.groupby("wy").tmin.min()                # coldest night of the winter
    per["days_tmin_le_m20"] = w.groupby("wy").tmin.apply(lambda s: (s <= -20).sum())
    per["djf_sd_dtmin"] = djf.groupby("wy").tmin.apply(lambda s: s.diff().std())   # day-to-day variability
    per["djf_days_tmax_gt5"] = djf.groupby("wy").tmax.apply(lambda s: (s > 5).sum())   # midwinter warm days
    spring = d[(d.index.month >= 1) & (d.index.month <= 6)]
    per["last_spring_frost_doy"] = spring[spring.tmin <= 0].groupby(spring[spring.tmin <= 0].index.year) \
        .apply(lambda s: s.index.max().dayofyear)
    per["frost_days_apr_may"] = d[d.index.month.isin([4, 5])].groupby(d[d.index.month.isin([4, 5])].index.year) \
        .tmin.apply(lambda s: (s <= 0).sum())
    return idx.join(per)


def main():
    regions = yaml.safe_load(open(ROOT / "configs" / "regions.yaml", encoding="utf-8"))["regions"]
    rows, summ = [], []
    for name, reg in regions.items():
        h, cell = hourly(name, reg["site"])
        loc, utc = indices(daily(h, reg["utc_offset_h"]), cell[0]), indices(daily(h, 0), cell[0])
        diff = (loc - utc)
        for yr in diff.index:
            rows.append({"region": name, "year": yr, **{f"{k}_local": loc.loc[yr, k] for k in loc},
                         **{f"{k}_utc": utc.loc[yr, k] for k in utc}})
        for k in loc.columns:
            dk = diff[k].dropna()
            summ.append({"region": name, "utc_offset_h": reg["utc_offset_h"], "cell": f"{cell[0]:.2f},{cell[1]:.2f}",
                         "index": k, "mean_local": loc[k].mean(), "mean_utc": utc[k].mean(),
                         "mean_diff": dk.mean(), "mean_abs_diff": dk.abs().mean(), "max_abs_diff": dk.abs().max(),
                         "n_years": len(dk)})
        print(f"{name}: cell {cell}, offset {reg['utc_offset_h']:+d} h, {len(h)} hours", flush=True)
    out = ROOT / "docs" / "phase3"; out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "utc_vs_local_by_year.csv", index=False)
    s = pd.DataFrame(summ); s.to_csv(out / "utc_vs_local_summary.csv", index=False)
    pd.set_option("display.width", 220)
    print(s.pivot(index="index", columns="region", values="mean_diff").round(2).to_string())
    print("\nmean |diff| per year:")
    print(s.pivot(index="index", columns="region", values="mean_abs_diff").round(2).to_string())
    print("\nmean of index (local days):")
    print(s.pivot(index="index", columns="region", values="mean_local").round(1).to_string())


if __name__ == "__main__":
    main()
