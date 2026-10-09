"""H-A2b inputs: WVI change within each model on its own days (PREREGISTRATION sections 2, 5, 6, 9).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\future_wvi.py

Per region, product and model: the box mean over the region's land cells (as in screening Rule A: model cells with
>= 50% ERA5-Land land; Minusinsk mask 500 m, and 400/600 m/off as sensitivity), daily tasmin on the model's own days;
WVI per winter = SD of day-to-day Tmin changes over DJF (primary) and 1 Nov - 30 Apr (sensitivity). For each
scenario and period: mean future WVI, mean 1985-2014 WVI, change (absolute and relative), and sigma = interannual SD
of the model's linearly detrended 1985-2014 WVI. Also thaw days (DJF Tmax > 0 degC) on the model's own days.
Output: docs/phase6b/wvi_changes.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.robust import detrended_sd
from future_projectA import PERIODS, SSPS, load_box, models
from pilot_compare import inside, masked
from screening_rule_a import land_mask

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase6b"


def winter_series(lab: pd.DataFrame, tmin: np.ndarray, tmax: np.ndarray, window: str) -> pd.DataFrame:
    months = [12, 1, 2] if window == "DJF" else [11, 12, 1, 2, 3, 4]
    w = np.where(lab.month >= 8, lab.year + 1, lab.year)
    rows = []
    for y in np.unique(w):
        sel = (w == y) & lab.month.isin(months).to_numpy()
        if lab.month[sel].nunique() < len(months):
            continue
        rows.append({"winter": int(y), "wvi": float(np.diff(tmin[sel]).std(ddof=1)), "thaw": int((tmax[sel] > 0).sum())})
    return pd.DataFrame(rows)


def box(da: xr.DataArray, reg: dict, region: str, era_land, mask_m) -> np.ndarray:
    latn = "lat" if "lat" in da.dims else "latitude"
    lonn = "lon" if "lon" in da.dims else "longitude"
    b = inside(da.to_dataset(name="v"), reg["box"], lon360=float(da[lonn].max()) > 180)["v"]
    el = era_land.assign_coords(longitude=era_land.longitude % 360) if float(da[lonn].max()) > 180 else era_land
    lm = land_mask(b[latn].values, b[lonn].values, el)
    if mask_m and reg.get("max_elevation_m"):
        lm &= masked(b.isel(time=0), {**reg, "max_elevation_m": mask_m}, region).notnull().values
    m = xr.DataArray(lm, dims=(latn, lonn), coords={latn: b[latn], lonn: b[lonn]})
    return b.where(m).mean([latn, lonn]).values


def labels(da) -> pd.DataFrame:
    t = da.time
    return pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values})


def main():
    warnings.simplefilter("ignore")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    rows = []
    for region, reg in regions.items():
        h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
        era_land = h.isel(valid_time=0).notnull().load()
        masks = [500, 400, 600, None] if reg.get("max_elevation_m") else [500]
        for product, mlist in models().items():
            for model in mlist:
                hx, hn = load_box(product, model, "historical", "tasmax", region), load_box(product, model, "historical", "tasmin", region)
                if hx is None or hn is None:
                    continue
                for mm in masks:
                    hl = labels(hn)
                    hw = {w: winter_series(hl, box(hn, reg, region, era_land, mm), box(hx, reg, region, era_land, mm), w)
                          for w in ("DJF", "Nov-Apr")}
                    for scen in SSPS:
                        fx, fn = load_box(product, model, scen, "tasmax", region), load_box(product, model, scen, "tasmin", region)
                        if fx is None or fn is None:
                            continue
                        fl = labels(fn)
                        fw = {w: winter_series(fl, box(fn, reg, region, era_land, mm), box(fx, reg, region, era_land, mm), w)
                              for w in ("DJF", "Nov-Apr")}
                        for window in ("DJF", "Nov-Apr"):
                            hb = hw[window][(hw[window].winter >= 1985) & (hw[window].winter <= 2014)]
                            for pname, (y0, y1) in PERIODS.items():
                                fb = fw[window][(fw[window].winter >= y0) & (fw[window].winter <= y1)]
                                for metric in ("wvi", "thaw"):
                                    hm, fm = hb[metric].mean(), fb[metric].mean()
                                    rows.append({"region": region, "product": product, "model": model,
                                                 "mask_m": mm if reg.get("max_elevation_m") else None, "window": window,
                                                 "scenario": scen, "period": pname, "metric": metric,
                                                 "hist_mean": hm, "fut_mean": fm, "change": fm - hm,
                                                 "rel_change": (fm - hm) / hm if hm else np.nan,
                                                 "sigma": detrended_sd(hb.sort_values("winter")[metric]),
                                                 "n_hist": len(hb), "n_fut": len(fb)})
                print(f"{region} {product} {model}", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT / "wvi_changes.csv", index=False, float_format="%.5f")


if __name__ == "__main__":
    main()
