"""Grape climate indices and cultivar-suitability scenarios (adaptation vs none).

Usage:
    python -m vitigaps.climate --config config.yaml

Input: one NetCDF per scenario with daily max/min temperature on (time, lat, lon),
e.g. CHELSA-W5E5 or bias-adjusted CMIP6 (ISIMIP3b) subset to your region.

Per season-year and grid cell it computes:
    GST      mean growing-season temperature (Apr-Oct N / Oct-Apr S)
    GDD      Winkler degree-days, base 10 C, same window
    HI       Huglin index with latitude coefficient
    heat     days with Tmax above threshold in the growing season
    ver_doy  predicted veraison day (GFV-style thermal time, base 0 C from season DOY 60)

A cultivar is suitable in a cell if, in >= suitable_year_fraction of years:
    gst_min <= GST <= gst_max, veraison occurs by latest_veraison_doy, heat <= max_heat_days.

Then it compares, for each future scenario, the share of today's viable area that stays
viable (a) with the incumbent cultivars only, and (b) with any cultivar in the portfolio.
This mirrors the no-adaptation vs cultivar-diversity framing in the literature.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

from vitigaps.config import load_config

GS_START, GS_END = 91, 304     # ~Apr 1 .. Oct 31 in season-day-of-year
HI_END = 273                   # ~Sep 30
GFV_START = 60                 # ~Mar 1


# ---------------------------------------------------------------- loading
def load_scenario(path, tmax_var="tasmax", tmin_var="tasmin") -> xr.Dataset:
    ds = xr.open_dataset(path)
    ren = {k: v for k, v in {"latitude": "lat", "longitude": "lon"}.items() if k in ds.dims}
    ds = ds.rename(ren)
    out = xr.Dataset({"tmax": ds[tmax_var], "tmin": ds[tmin_var]})
    for v in ("tmax", "tmin"):
        if float(out[v].mean()) > 150:          # Kelvin -> Celsius
            out[v] = out[v] - 273.15
    out["tmean"] = (out["tmax"] + out["tmin"]) / 2
    return out


def add_season_coords(ds: xr.Dataset, hemisphere: str = "N") -> xr.Dataset:
    """Season year/day so a southern season (Oct-Apr) is not split across years.
    Southern dates are shifted +182 days; Oct 1 (S) then maps to ~Apr 1 (N)."""
    t = pd.DatetimeIndex(ds["time"].values)
    if hemisphere.upper().startswith("S"):
        t = t + pd.Timedelta(days=182)
    doy = np.minimum(t.dayofyear, 365)          # fold leap day
    return ds.assign_coords(syear=("time", t.year), sdoy=("time", doy))


def huglin_k(lat: xr.DataArray) -> xr.DataArray:
    """Day-length coefficient for the Huglin index by absolute latitude band."""
    a = np.abs(lat)
    return xr.where(a <= 40, 1.00,
           xr.where(a <= 42, 1.02,
           xr.where(a <= 44, 1.03,
           xr.where(a <= 46, 1.04,
           xr.where(a <= 48, 1.05, 1.06)))))


# ---------------------------------------------------------------- indices
def season_indices(ds: xr.Dataset, fstar: dict[str, float], heat_thr=35.0) -> xr.Dataset:
    """Indices per season-year. Only complete seasons (with all growing-season days) are kept."""
    out = []
    for yr, g in ds.groupby("syear"):
        sd = g["sdoy"]
        gs = (sd >= GS_START) & (sd <= GS_END)
        if int(gs.sum()) < (GS_END - GS_START + 1) - 2:
            continue
        tm, tx = g["tmean"], g["tmax"]
        rec = {
            "GST": tm.where(gs).mean("time"),
            "GDD": (tm - 10).clip(min=0).where(gs).sum("time"),
            "HI": (((tm - 10) + (tx - 10)) / 2).clip(min=0).where((sd >= GS_START) & (sd <= HI_END)).sum("time")
                  * huglin_k(g["lat"]),
            "heat": (tx > heat_thr).where(gs).sum("time"),
        }
        tt = tm.clip(min=0).where(sd >= GFV_START, 0).cumsum("time")
        for cv, F in fstar.items():
            reached = tt >= F
            first = sd.where(reached).min("time")      # NaN if never reached
            rec[f"ver_doy|{cv}"] = first
        out.append(xr.Dataset(rec).expand_dims(syear=[yr]))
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
        return {"viable_area_now": 0.0, "retained_no_adapt": np.nan, "retained_adapt": np.nan}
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
        ds = add_season_coords(load_scenario(path, cfg["tmax_var"], cfg["tmin_var"]), cfg["hemisphere"])
        idx = season_indices(ds, fstar, cfg["heat_day_threshold_c"])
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
