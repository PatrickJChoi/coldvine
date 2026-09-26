"""Empirical day definition of the future products' reference datasets (GMFD for NEX, W5E5 for ISIMIP3b).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\reference_day_definition.py --ref gmfd
    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\reference_day_definition.py --ref w5e5

For every reference cell inside a region box that is fully covered by ERA5-Land land cells, the ERA5-Land
hourly 2 m temperature (mean of the 0.1 deg cells inside the reference cell) is aggregated to daily max/min
on calendar days of UTC offset h = -12..+12, and h is scored by the correlation of day-to-day changes with
the reference (vitigaps.daydef.offset_scores). UTC days predict h = 0 in every region; local days predict
h = the region's UTC offset (configs/regions.yaml), which ranges from -8 to +10 across our regions.
Outputs: docs/phase3/<ref>_day_definition_test.csv (mean over cells per region, variable, offset) and
docs/phase3/<ref>_day_definition_summary.csv.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from vitigaps.config import load_config
from vitigaps.daydef import offset_scores
from vitigaps.era5land import open_variable, region_tiles

ROOT = Path(__file__).resolve().parents[1]
REFS = {
    # name: (files per variable, variable names, half cell width in degrees, longitudes 0..360?)
    "gmfd": ({"tasmax": "data/raw/gmfd/tmax_daily_*.nc", "tasmin": "data/raw/gmfd/tmin_daily_*.nc"},
             {"tasmax": "tmax", "tasmin": "tmin"}, 0.125, True),
    "w5e5": ({"tasmax": "data/raw/pilot/w5e5_{region}/_nc/tasmax_W5E5*.nc",
              "tasmin": "data/raw/pilot/w5e5_{region}/_nc/tasmin_W5E5*.nc"},
             {"tasmax": "tasmax", "tasmin": "tasmin"}, 0.25, False),
}
STAT = {"tasmax": "max", "tasmin": "min"}


def open_ref(ref: str, var: str, region: str, box) -> xr.DataArray | None:
    pats, names, _, lon360 = REFS[ref]
    files = sorted(ROOT.glob(pats[var].format(region=region)))
    if not files:
        return None
    da = xr.open_mfdataset([str(f) for f in files], combine="by_coords")[names[var]]
    n, w, s, e = box
    lo = slice(w % 360, e % 360) if lon360 else slice(w, e)
    da = da.sel(lat=slice(s, n) if da.lat[0] < da.lat[-1] else slice(n, s), lon=lo).load() - 273.15
    return da.assign_coords(lon=((da.lon + 180) % 360) - 180)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", choices=REFS, required=True)
    ap.add_argument("--regions", nargs="*", help="default: all regions in configs/regions.yaml")
    a = ap.parse_args(argv)
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    half = REFS[a.ref][2]
    rows = []
    for name in a.regions or regions:
        reg = regions[name]
        tx = open_ref(a.ref, "tasmax", name, reg["box"])
        if tx is None:
            print(f"{name}: no {a.ref} data, skipped"); continue
        t0, t1 = pd.Timestamp(tx.time.values[0]), pd.Timestamp(tx.time.values[-1])
        t2m = open_variable([z for z in region_tiles(name, ROOT) if "t2m" in z.name], "t2m")
        t2m = t2m.sel(valid_time=slice(t0 - pd.Timedelta(days=1), t1 + pd.Timedelta(days=2))).load() - 273.15
        la, lo = t2m.latitude.values, t2m.longitude.values
        n_cells = 0
        for var in ("tasmax", "tasmin"):
            ref = tx if var == "tasmax" else open_ref(a.ref, var, name, reg["box"])
            for lat in ref.lat.values:
                for lon in ref.lon.values:
                    if (lat - half < la.min() - 0.05 or lat + half > la.max() + 0.05
                            or lon - half < lo.min() - 0.05 or lon + half > lo.max() + 0.05):
                        continue                                  # reference cell not fully inside the download
                    inside = t2m.isel(latitude=np.flatnonzero(abs(la - lat) < half - 1e-6),
                                      longitude=np.flatnonzero(abs(lo - lon) < half - 1e-6))
                    land = inside.isel(valid_time=0).notnull()
                    if land.size == 0 or not bool(land.all()):
                        continue                                  # partly sea
                    r = ref.sel(lat=lat, lon=lon).to_series()
                    if r.isna().mean() > 0.1:
                        continue
                    h = inside.mean(["latitude", "longitude"])
                    hs = pd.Series(h.values, index=pd.DatetimeIndex(h.valid_time.values))
                    sc = offset_scores(pd.Series(r.values, index=pd.DatetimeIndex(r.index).normalize()), hs, STAT[var])
                    rows += [{"region": name, "utc_offset_h": reg["utc_offset_h"], "var": var, "lat": lat, "lon": lon,
                              **row} for row in sc.to_dict("records")]
                    n_cells += var == "tasmax"
        print(f"{name}: {n_cells} {a.ref} cells, {t0.date()}..{t1.date()}", flush=True)
    cells = pd.DataFrame(rows)
    out = ROOT / "docs" / "phase3"
    mean = (cells.groupby(["region", "utc_offset_h", "var", "offset_h"], as_index=False)
                 .agg(n_cells=("corr", "size"), corr=("corr", "mean"), rmse=("rmse", "mean")))
    mean.to_csv(out / f"{a.ref}_day_definition_test.csv", index=False, float_format="%.4f")
    summ = []
    for (region, var), g in mean.groupby(["region", "var"], sort=False):
        g = g.set_index("offset_h"); off = int(g.utc_offset_h.iloc[0])
        best_cell = (cells[(cells.region == region) & (cells["var"] == var)]
                     .loc[lambda d: d.groupby(["lat", "lon"])["corr"].idxmax()].offset_h)
        summ.append({"region": region, "var": var, "local_offset_h": off, "best_offset_h": int(g["corr"].idxmax()),
                     "corr_best": g["corr"].max(), "corr_utc": g.loc[0, "corr"], "corr_local": g.loc[off, "corr"],
                     "n_cells": int(g.n_cells.iloc[0]),
                     "cells_best_within_2h_of_utc": int((best_cell.abs() <= 2).sum()),
                     "cells_best_within_2h_of_local": int(((best_cell - off).abs() <= 2).sum())})
    summ = pd.DataFrame(summ)
    summ.to_csv(out / f"{a.ref}_day_definition_summary.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 200)
    print(summ.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
