"""Phase 3 pilot: do NEX-GDDP-CMIP6 and ISIMIP3b historical runs reproduce ERA5-Land's winter variability?

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\pilot_compare.py --config configs/pilot_finger_lakes.yaml

All sources are averaged over grid cells whose centres lie inside the region box, 1985-2014. Winter = DJF,
labelled by its January year (Dec 1984 - Feb 1985 = 1985), using month/year labels so 365_day and 360_day
calendars work. GCM runs have their own weather, so only 30-winter statistics are compared, not days.
ERA5-Land daily max/min are built from hourly data both in local standard time and in UTC days.
Outputs: docs/phase3/pilot_winter_metrics.csv (per source) and docs/phase3/pilot_winter_summary.csv
"""
from __future__ import annotations

import argparse
import glob
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from vitigaps.config import load_config
from vitigaps.winter import winter_metrics

ROOT = Path(__file__).resolve().parents[1]


def inside(ds: xr.Dataset, box, lon360=False):
    n, w, s, e = box
    if lon360:
        w, e = w % 360, e % 360
    lat = ds["lat"] if "lat" in ds.coords else ds["latitude"]
    lon = ds["lon"] if "lon" in ds.coords else ds["longitude"]
    return ds.where((lat >= s) & (lat <= n) & (lon >= w) & (lon <= e), drop=True)


def unzip_nc(z: Path) -> Path:
    """Extract the single NetCDF inside a zip once, into a sibling _nc/ cache; return its path."""
    zz = zipfile.ZipFile(z)
    nc = [n for n in zz.namelist() if n.endswith(".nc")][0]
    dest = z.parent / "_nc" / f"{z.stem}.nc"
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(zz.read(nc))
    return dest


def load_era5land_hourly(tile_zips: list[Path]) -> xr.DataArray:
    """Combine the time-series tiles (adjacent, non-overlapping) into one hourly t2m array."""
    return xr.combine_by_coords([xr.open_dataset(unzip_nc(z)) for z in tile_zips])["t2m"]


def to_frame(da: xr.DataArray, name: str) -> pd.DataFrame:
    """Box-mean daily series -> DataFrame with year/month/day labels (any calendar), degC."""
    spatial = [d for d in da.dims if d not in ("time", "valid_time")]
    tdim = "time" if "time" in da.dims else "valid_time"
    m = da.mean(spatial)
    if m.attrs.get("units", "K") == "K" or float(m.mean()) > 150:
        m = m - 273.15
    t = m[tdim]
    return pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values,
                         name: m.values})


def load_nex(model, var, root: Path, box, y0, y1) -> pd.DataFrame:
    files = [root / model / f"{var}_historical_{y}.nc" for y in range(y0, y1 + 1)]
    ds = xr.open_mfdataset([str(f) for f in files], combine="by_coords")
    return to_frame(inside(ds, box, lon360=True)[var].load(), var)


def load_isimip(model, var, root: Path, box, y0, y1) -> pd.DataFrame:
    parts = []
    for z in sorted(glob.glob(str(root / model.lower() / f"*_{var}_*_cutout.zip"))):
        ds = xr.open_dataset(unzip_nc(Path(z)))
        parts.append(to_frame(inside(ds, box)[var].load(), var))
    df = pd.concat(parts, ignore_index=True)
    return df[(df.year >= y0) & (df.year <= y1)]


def era5land_daily(hourly: xr.DataArray, offset_h: int, box, y0, y1) -> pd.DataFrame:
    """Daily box-mean Tmax/Tmin from hourly 2 m temperature in UTC+offset days."""
    tdim = "valid_time" if "valid_time" in hourly.dims else "time"
    h = inside(hourly.to_dataset(name="t2m"), box)["t2m"]
    spatial = [d for d in h.dims if d != tdim]
    t = pd.DatetimeIndex(h[tdim].values) + pd.Timedelta(hours=offset_h)
    s = pd.Series(h.mean(spatial).values - 273.15, index=t)
    g = s.groupby(s.index.normalize())
    d = pd.DataFrame({"tasmax": g.max(), "tasmin": g.min(), "n": g.count()})
    d = d[(d.n == 24) & (d.index.year >= y0) & (d.index.year <= y1)]
    return pd.DataFrame({"year": d.index.year, "month": d.index.month, "day": d.index.day,
                         "tasmax": d.tasmax.values, "tasmin": d.tasmin.values})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--era5land", nargs="*", default=[], help="time-series tile zips with hourly t2m")
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    reg = load_config(ROOT / "configs" / "regions.yaml", "regions")[cfg["region"]]
    box, (y0, y1) = reg["box"], cfg["years"]
    raw = ROOT / cfg["out_dir"]
    series = {}
    if a.era5land:
        hourly = load_era5land_hourly([Path(z) for z in a.era5land])
        series["ERA5-Land local"] = era5land_daily(hourly, reg["utc_offset_h"], box, y0 - 1, y1)
        series["ERA5-Land UTC"] = era5land_daily(hourly, 0, box, y0 - 1, y1)
    for model in cfg["gcm"]["models"]:
        for src, loader, root in (("NEX", load_nex, raw / f"nex_{cfg['region']}"),
                                  ("ISIMIP", load_isimip, raw / f"isimip_{cfg['region']}")):
            tx, tn = (loader(model, v, root, box, y0 - 1 if src == "ISIMIP" else y0, y1) for v in ("tasmax", "tasmin"))
            series[f"{src} {model}"] = tx.merge(tn, on=["year", "month", "day"])
    per = pd.concat([winter_metrics(df).assign(source=k) for k, df in series.items()], ignore_index=True)
    per = per[(per.winter > y0) & (per.winter <= y1)]          # complete DJF winters inside the period
    out = ROOT / "docs" / "phase3"; out.mkdir(parents=True, exist_ok=True)
    per.to_csv(out / "pilot_winter_metrics.csv", index=False)
    summ = per.drop(columns="winter").groupby("source").mean()
    summ.to_csv(out / "pilot_winter_summary.csv")
    pd.set_option("display.width", 220)
    print(summ.round(2).to_string())


if __name__ == "__main__":
    main()
