"""PI item 3b: GHCN-Daily stations as an independent reference for ERA5-Land, NEX and ISIMIP (DJF 1986-2014).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\station_compare.py --region finger_lakes

Day definitions are matched, not assumed:
  1. Each station's reading hour is found per decade from its TMAX day-to-day changes against hourly
     ERA5-Land at the nearest cell (vitigaps.stations.window_scores); NOAA HOMR times are reported alongside.
  2. ERA5-Land is aggregated on that same window ("ERA5-Land matched"): station vs matched is a like-for-like
     test of whether the reanalysis damps variability or extremes at this point.
  3. delta = ERA5-Land(UTC days) - ERA5-Land(matched) estimates the day-definition effect on each metric;
     "station on UTC days" = station + delta. NEX/ISIMIP (native UTC model days, the model cell containing
     the station) are compared with that.
Regions without pilot model data (data/raw/pilot/nex_<region>) get the station and ERA5-Land parts only.
Outputs: docs/phase3/stations_<region>_windows.csv, docs/phase3/stations_<region>_metrics.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from vitigaps.config import load_config
from vitigaps.era5land import open_variable
from vitigaps.stations import nearest_land_cell, read_ghcnd_csv, station_daily, window_scores, windowed
from vitigaps.winter import winter_metrics

ROOT = Path(__file__).resolve().parents[1]
DECADES = [(1985, 1994), (1995, 2004), (2005, 2014)]
Y0, Y1 = 1985, 2014


def frame(tx: pd.Series, tn: pd.Series) -> pd.DataFrame:
    d = pd.concat([tx.rename("tasmax"), tn.rename("tasmin")], axis=1).dropna()
    d = d[(d.index.year >= Y0) & (d.index.year <= Y1)]
    return pd.DataFrame({"year": d.index.year, "month": d.index.month, "day": d.index.day,
                         "tasmax": d.tasmax.values, "tasmin": d.tasmin.values})


def gcm_cell(path_glob: str, var: str, lat: float, lon: float, lon360=False) -> pd.DataFrame:
    """Daily series (year/month/day labels, any calendar) at the model cell nearest the station."""
    files = sorted(ROOT.glob(path_glob))
    ds = xr.open_mfdataset([str(f) for f in files], combine="by_coords")[var]
    s = ds.sel(lat=lat, lon=lon % 360 if lon360 else lon, method="nearest").load() - 273.15
    t = s["time"]
    return pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values, var: s.values})


def isimip_cell(model: str, var: str, lat: float, lon: float, region: str) -> pd.DataFrame:
    import zipfile
    parts = []
    for z in sorted((ROOT / "data" / "raw" / "pilot" / f"isimip_{region}" / model.lower()).glob(f"*_{var}_*.zip")):
        zz = zipfile.ZipFile(z)
        nc = [n for n in zz.namelist() if n.endswith(".nc")][0]
        dest = z.parent / "_nc" / f"{z.stem}.nc"
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(zz.read(nc))
        s = xr.open_dataset(dest)[var].sel(lat=lat, lon=lon, method="nearest") - 273.15
        t = s["time"]
        parts.append(pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values,
                                   var: s.values}))
    return pd.concat(parts, ignore_index=True)


def summarise(df: pd.DataFrame) -> pd.Series:
    m = winter_metrics(df)
    return m[(m.winter > Y0) & (m.winter <= Y1)].drop(columns="winter").mean()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", required=True)
    a = ap.parse_args(argv)
    reg = load_config(ROOT / "configs" / "regions.yaml", "regions")[a.region]
    sts = load_config(ROOT / "configs" / "stations.yaml", "stations")[a.region]
    models = load_config(ROOT / "configs" / "pilot_finger_lakes.yaml", "gcm")["models"]
    meta = pd.read_fwf(ROOT / "data/raw/ghcnd/ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30), (31, 37)],
                       names=["id", "lat", "lon", "elev"]).set_index("id")
    tiles = [z for z in sorted((ROOT / "data/raw/era5land_ts" / a.region).glob("tile*.zip")) if "_t2m" in z.name]
    h = open_variable(tiles, "t2m")
    off = reg["utc_offset_h"]
    win_rows, met_rows = [], []
    for sid, m in sts.items():
        lat, lon = meta.loc[sid, "lat"], meta.loc[sid, "lon"]
        d = station_daily(read_ghcnd_csv(ROOT / f"data/raw/ghcnd/by_station/{sid}.csv.gz"))
        clat, clon = nearest_land_cell(h.isel(valid_time=0), lat, lon)   # nearest cell may be sea (missing)
        cell = h.sel(latitude=clat, longitude=clon).load()
        hs = pd.Series(cell.values - 273.15, index=pd.DatetimeIndex(cell.valid_time.values))
        mx, mn = [], []
        for d0, d1 in DECADES:
            sl = slice(f"{d0}-01-01", f"{d1}-12-31")
            hwin = hs.loc[f"{d0 - 1}-12-30":f"{d1 + 1}-01-02"]
            sc = window_scores(d.loc[sl, "tasmax"], hwin, off, "max")
            if sc.notna().sum() == 0:
                continue
            r = int(sc.idxmax())
            obs = d.loc[sl, "obs_time"].dropna()
            win_rows.append({"station": m["name"], "id": sid, "decade": f"{d0}-{d1}", "reading_hour_tmax": r,
                             "corr": round(sc.max(), 3), "corr_calendar_day": round(sc.get(23, np.nan), 3),
                             "homr_obs_time": obs.mode().iloc[0] if len(obs) else "-"})
            mx.append(windowed(hwin, off, r, "max").loc[sl]); mn.append(windowed(hwin, off, r, "min").loc[sl])
        if not mx:
            continue
        station = frame(d.tasmax, d.tasmin)
        matched = frame(pd.concat(mx), pd.concat(mn))
        utc = frame(windowed(hs, 0, 23, "max"), windowed(hs, 0, 23, "min"))
        S, E, U = summarise(station), summarise(matched), summarise(utc)
        rows = {"station (own window)": S, "ERA5-Land matched window": E, "ERA5-Land UTC days": U,
                "station on UTC days (S + U - E)": S + (U - E)}
        have_pilot = (ROOT / "data" / "raw" / "pilot" / f"nex_{a.region}").exists()
        for model, run in (models.items() if have_pilot else []):   # model part only where the pilot was run
            nx = gcm_cell(f"data/raw/pilot/nex_{a.region}/{model}/tasmax_historical_*.nc", "tasmax", lat, lon, True).merge(
                 gcm_cell(f"data/raw/pilot/nex_{a.region}/{model}/tasmin_historical_*.nc", "tasmin", lat, lon, True),
                 on=["year", "month", "day"])
            rows[f"NEX {model}"] = summarise(nx)
            ii = isimip_cell(model, "tasmax", lat, lon, a.region).merge(isimip_cell(model, "tasmin", lat, lon, a.region),
                                                                       on=["year", "month", "day"])
            rows[f"ISIMIP {model}"] = summarise(ii)
        for k, v in rows.items():
            met_rows.append({"station": m["name"], "id": sid, "elev_m": meta.loc[sid, "elev"],
                             "era5land_cell": f"{float(cell.latitude):.1f},{float(cell.longitude):.1f}", "source": k, **v})
        print(f"{m['name']}: done", flush=True)
    out = ROOT / "docs" / "phase3"
    pd.DataFrame(win_rows).to_csv(out / f"stations_{a.region}_windows.csv", index=False)
    met = pd.DataFrame(met_rows); met.to_csv(out / f"stations_{a.region}_metrics.csv", index=False)
    pd.set_option("display.width", 230)
    print(pd.DataFrame(win_rows).to_string(index=False))
    key = ["sd_dtmin", "sd_tmin", "coldest_night", "days_tmax_gt_warm", "mean_tmin"]
    met["group"] = met.source.str.extract(r"^(NEX|ISIMIP)")[0].fillna(met.source)
    print(met.groupby(["station", "group"], sort=False)[key].mean().round(2).to_string())


if __name__ == "__main__":
    main()
