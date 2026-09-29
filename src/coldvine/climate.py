"""Grape climate indices and cultivar-suitability scenarios (adaptation vs none).

Usage:
    python -m coldvine.climate --config config.yaml

Input: daily max/min temperature on (time, lat, lon), one NetCDF per scenario or a glob/list of
files per scenario (e.g. CMIP6 split by decade). Handles any CF calendar (standard, noleap,
360_day, ...), K or degC (from the units attribute), and the ERA5 names valid_time/latitude/longitude.
Data are opened lazily with dask (`chunks` in the config) so large grids need not fit in memory.

Per season-year and grid cell it computes:
    GST      mean growing-season temperature (Apr-Oct N / Oct-Apr S)
    GDD      Winkler degree-days, base 10 C, same window
    HI       Huglin index with latitude coefficient (Apr-Sep N / Oct-Mar S)
    heat     days with Tmax above threshold in the growing season
    ver_doy  predicted veraison day (GFV-style thermal time, base 0 C from Mar 1 N / Sep 1 S)
Windows are defined by calendar month, so they are identical in every calendar. A cell gets NaN
(not 0) when more than `tol_missing_days` days of a window are missing, e.g. sea cells in ERA5-Land.

A cultivar is suitable in a cell if, in >= suitable_year_fraction of years:
    gst_min <= GST <= gst_max, veraison occurs by latest_veraison_doy, heat <= max_heat_days.

Then it compares, for each future scenario, the share of today's viable area that stays
viable (a) with the incumbent cultivars only, and (b) with any cultivar in the portfolio.
This mirrors the no-adaptation vs cultivar-diversity framing in the literature.
"""
from __future__ import annotations

import argparse
import glob
import warnings
from pathlib import Path

import cftime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from coldvine.config import load_config

# Windows in season months (northern calendar; southern data are shifted by 6 months).
GS_MONTHS = (4, 10)            # Apr 1 .. Oct 31
HI_MONTHS = (4, 9)             # Apr 1 .. Sep 30
GFV_START_MONTH = 3            # Mar 1 (season DOY 60)
# First day-of-year of each month, and month lengths, in a 365-day year. Used to report season
# day-of-year on one scale in every calendar (Feb 29 / Feb 30 fold onto Feb 28 = day 59).
_CUM365 = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])
_DAYS365 = np.array([31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31])
_RENAME = {"latitude": "lat", "longitude": "lon", "valid_time": "time"}
_KELVIN = {"k", "kelvin", "degk", "deg_k"}
_CELSIUS = {"degc", "°c", "c", "celsius", "deg_c", "degrees_celsius", "degree_celsius"}


# ---------------------------------------------------------------- loading
def open_climate(path, chunks: dict | None = None) -> xr.Dataset:
    """Open one file, a glob pattern or a list of files lazily (dask-backed)."""
    if isinstance(path, str) and any(c in path for c in "*?["):
        path = sorted(glob.glob(path))
        if not path:
            raise FileNotFoundError(f"No files match {path!r}")
    # Chunks must be given at open time: rechunking afterwards would first read each (often
    # unchunked, i.e. whole-variable) on-disk block into memory. Translate to the file's own names.
    back = {v: k for k, v in _RENAME.items()}
    file_chunks = {} if not chunks else {n: c for k, c in chunks.items() for n in (k, back.get(k)) if n}
    if isinstance(path, (list, tuple)):
        ds = xr.open_mfdataset([str(p) for p in path], combine="by_coords", chunks=file_chunks)
    else:
        ds = xr.open_dataset(path, chunks=file_chunks)
    return ds.rename({k: v for k, v in _RENAME.items() if k in ds.dims or k in ds.coords})


def to_celsius(da: xr.DataArray) -> xr.DataArray:
    """Convert to degC using the CF units attribute; fall back to a one-time-step check."""
    units = str(da.attrs.get("units", "")).strip().lower()
    if units in _KELVIN:
        return (da - 273.15).assign_attrs(da.attrs, units="degC")
    if units in _CELSIUS:
        return da
    sample = float(da.isel(time=0).mean())       # cheap even for huge dask arrays
    warnings.warn(f"{da.name}: units {units or 'missing'!r}; guessed "
                  f"{'K' if sample > 150 else 'degC'} from first time step (mean {sample:.1f})")
    return (da - 273.15).assign_attrs(da.attrs, units="degC") if sample > 150 else da


def load_scenario(path, tmax_var="tasmax", tmin_var="tasmin", chunks: dict | None = None) -> xr.Dataset:
    ds = open_climate(path, chunks)
    out = xr.Dataset({"tmax": to_celsius(ds[tmax_var]), "tmin": to_celsius(ds[tmin_var])})
    # Drop ERA5 extras (number, expver, ...) that would otherwise ride along as coordinates.
    out = out.drop_vars([c for c in out.coords if c not in ("time", "lat", "lon")])
    out["tmean"] = (out["tmax"] + out["tmin"]) / 2
    return out


def add_season_coords(ds: xr.Dataset, hemisphere: str = "N") -> xr.Dataset:
    """Season year, season month and season day-of-year, built from month/day so they work for
    every CF calendar. Southern data are shifted by 6 months (Oct -> season month 4, Jul-Dec ->
    next season year) so an Oct-Apr season is not split across calendar years."""
    t = ds["time"].dt
    year, month, day = t.year.values, t.month.values, t.day.values
    if hemisphere.upper().startswith("S"):
        year = year + (month >= 7)
        month = (month + 5) % 12 + 1
    doy = _CUM365[month - 1] + np.minimum(day, _DAYS365[month - 1])
    return ds.assign_coords(syear=("time", year), smonth=("time", month), sdoy=("time", doy))


def window_days(calendar: str, months: tuple[int, int], hemisphere: str = "N") -> int:
    """Days in season months months[0]..months[1] for a non-leap year of this calendar."""
    south = hemisphere.upper().startswith("S")
    total = 0
    for sm in range(months[0], months[1] + 1):
        m = (sm + 5) % 12 + 1 if south else sm              # back to the real calendar month
        total += cftime.datetime(2001, m, 1, calendar=calendar).daysinmonth
    return total


def huglin_k(lat: xr.DataArray) -> xr.DataArray:
    """Day-length coefficient for the Huglin index by absolute latitude band.
    Huglin's table stops at 50 deg; above that we hold the last value, 1.06 (PI decision
    2026-09-24; affects Minusinsk, ~53.7 N). See PARAM_SOURCES.md."""
    a = np.abs(lat)
    return xr.where(a <= 40, 1.00,
           xr.where(a <= 42, 1.02,
           xr.where(a <= 44, 1.03,
           xr.where(a <= 46, 1.04,
           xr.where(a <= 48, 1.05, 1.06)))))


# ---------------------------------------------------------------- indices
def season_indices(ds: xr.Dataset, fstar: dict[str, float], heat_thr=35.0,
                   hemisphere: str = "N", tol_missing_days: int = 2) -> xr.Dataset:
    """Indices per season-year, computed one season-year at a time (dask-backed input is read
    chunk by chunk). Season-years whose time axis lacks more than `tol_missing_days`
    growing-season days are dropped; cells with more than that many missing values get NaN."""
    cal = ds["time"].dt.calendar
    need = {name: window_days(cal, mo, hemisphere) - tol_missing_days
            for name, mo in (("gs", GS_MONTHS), ("hi", HI_MONTHS), ("gfv", (GFV_START_MONTH, 12)))}
    out = []
    for yr, g in ds.groupby("syear"):
        sm = g["smonth"]
        gs = (sm >= GS_MONTHS[0]) & (sm <= GS_MONTHS[1])
        hi = (sm >= HI_MONTHS[0]) & (sm <= HI_MONTHS[1])
        gfv = sm >= GFV_START_MONTH
        if int(gs.sum()) < need["gs"]:
            continue
        tm, tx = g["tmean"], g["tmax"]
        ok_gs = tm.where(gs).count("time") >= need["gs"]
        ok_hi = tm.where(hi).count("time") >= need["hi"]
        ok_gfv = tm.where(gfv).count("time") >= need["gfv"]
        rec = {
            "GST": tm.where(gs).mean("time").where(ok_gs),
            "GDD": (tm - 10).clip(min=0).where(gs).sum("time").where(ok_gs),
            "HI": ((((tm - 10) + (tx - 10)) / 2).clip(min=0).where(hi).sum("time")
                   * huglin_k(g["lat"])).where(ok_hi),
            "heat": (tx > heat_thr).where(gs & tx.notnull()).sum("time").where(ok_gs),
        }
        tt = tm.clip(min=0).where(gfv, 0).cumsum("time")
        for cv, F in fstar.items():
            first = g["sdoy"].where(tt >= F).min("time")        # NaN if never reached
            rec[f"ver_doy|{cv}"] = first.where(ok_gfv)
        # Finish each season-year before the next: memory then scales with one year of the grid,
        # not the whole record (computing all years in one dask graph held many years at once).
        out.append(xr.Dataset(rec).compute().expand_dims(syear=[yr]))
    if not out:
        raise ValueError("No complete growing seasons found; check time coverage and hemisphere.")
    return xr.concat(out, "syear")


# ---------------------------------------------------------------- suitability
def suitability(idx: xr.Dataset, params: pd.DataFrame, frac: float) -> xr.DataArray:
    """Boolean (cultivar, lat, lon): suitable in >= frac of season-years."""
    layers = []
    for _, p in params.iterrows():
        ver = idx[f"ver_doy|{p.cultivar}"]
        ok = (idx["GST"] >= p.gst_min) & (idx["GST"] <= p.gst_max) \
             & ver.notnull() & (ver <= p.latest_veraison_doy) & (idx["heat"] <= p.max_heat_days)
        layers.append((ok.mean("syear") >= frac).expand_dims(cultivar=[p.cultivar]))
    return xr.concat(layers, "cultivar")


def area_weights(da: xr.DataArray) -> xr.DataArray:
    return np.cos(np.deg2rad(da["lat"])).broadcast_like(da.isel(cultivar=0, drop=True))


def compare(base: xr.DataArray, fut: xr.DataArray, incumbents: list[str]) -> dict:
    w = area_weights(base)
    viable_now = base.sel(cultivar=incumbents).any("cultivar")
    A = float(w.where(viable_now).sum())
    if A == 0:
        return {"viable_area_now": 0.0, "retained_no_adapt": np.nan, "retained_adapt": np.nan,
                "new_area_relative": np.nan}
    keep_no = fut.sel(cultivar=incumbents).any("cultivar") & viable_now
    keep_ad = fut.any("cultivar") & viable_now
    gained = fut.any("cultivar") & ~viable_now
    return {
        "viable_area_now": A,
        "retained_no_adapt": float(w.where(keep_no).sum()) / A,
        "retained_adapt": float(w.where(keep_ad).sum()) / A,
        "new_area_relative": float(w.where(gained).sum()) / A,
    }


def plot_maps(base, fut, incumbents, title, path):
    now = base.sel(cultivar=incumbents).any("cultivar")
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, da, t in zip(axs,
                         [now, fut.sel(cultivar=incumbents).any("cultivar"), fut.any("cultivar")],
                         ["Viable now (incumbents)", "Future: no adaptation", "Future: any cultivar"]):
        da.astype(int).plot(ax=ax, x="lon", y="lat", add_colorbar=False, cmap="Greens", vmin=0, vmax=1)
        ax.set_title(t, fontsize=9)
    fig.suptitle(title, fontsize=10); fig.tight_layout(); fig.savefig(path, dpi=180); plt.close(fig)


# ---------------------------------------------------------------- driver
def run(cfg: dict) -> pd.DataFrame:
    out = Path(cfg["out_dir"]); out.mkdir(parents=True, exist_ok=True)
    params = pd.read_csv(cfg["cultivar_params"], comment="#")
    fstar = dict(zip(params.cultivar, params.fstar_veraison))
    missing = set(cfg["incumbent_cultivars"]) - set(params.cultivar)
    if missing:
        raise ValueError(f"Incumbent cultivars not in params file: {missing}")

    suit, clim = {}, []
    for name, path in cfg["scenarios"].items():
        ds = add_season_coords(load_scenario(path, cfg["tmax_var"], cfg["tmin_var"], cfg.get("chunks")),
                               cfg["hemisphere"])
        idx = season_indices(ds, fstar, cfg["heat_day_threshold_c"], cfg["hemisphere"],
                             cfg.get("tol_missing_days", 2))
        idx.to_netcdf(out / f"indices_{name}.nc")
        suit[name] = suitability(idx, params, cfg["suitable_year_fraction"])
        w = np.cos(np.deg2rad(idx["lat"]))
        row = {"scenario": name, "n_seasons": idx.sizes["syear"]}
        for v in ("GST", "GDD", "HI", "heat"):
            row[v] = float(idx[v].mean("syear").weighted(w).mean())
        for cv in params.cultivar:
            row[f"ver_doy|{cv}"] = float(idx[f"ver_doy|{cv}"].mean("syear").weighted(w).mean())
        clim.append(row)
    pd.DataFrame(clim).to_csv(out / "climate_summary.csv", index=False)

    names = list(cfg["scenarios"])
    base_name, rows = names[0], []
    for name in names[1:]:
        r = compare(suit[base_name], suit[name], cfg["incumbent_cultivars"])
        rows.append({"scenario": name, **r})
        plot_maps(suit[base_name], suit[name], cfg["incumbent_cultivars"], name, out / f"map_{name}.png")
    # Per-cultivar suitable-area share for every scenario
    per = []
    for name, s in suit.items():
        w = area_weights(s)
        for cv in s.cultivar.values:
            per.append({"scenario": name, "cultivar": cv,
                        "suitable_share": float(w.where(s.sel(cultivar=cv)).sum() / w.sum())})
    pd.DataFrame(per).to_csv(out / "cultivar_suitability.csv", index=False)
    res = pd.DataFrame(rows)
    res.to_csv(out / "adaptation_comparison.csv", index=False)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    a = ap.parse_args(argv)
    res = run(load_config(a.config, "climate"))
    print(res.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
