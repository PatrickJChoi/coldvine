"""H-B1: root-zone lethal-frost exposure for buried vines, decomposed into air-temperature and snow effects
(PREREGISTRATION sections 2, 3, 5, 6, 9; DATA_PLAN 4b; B3/S2 specifications of 2026-10-09).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\future_projectB.py [--regions ...]

Per region, ERA5-Land land cells (Minusinsk: mask flags 400/500/600 m), local-standard-time days, 1 Aug 1984 -
31 Jul 2014: daily Tmax/Tmin (2 m), soil layer 2 and 3 daily minima, SWE (daily mean, UTC days) and precipitation.
B3 (coldvine.projectb) is fitted on 1985-2014 and validated on held-out low-snow winters.
For each Project B model (AWI-ESM-1-REcoM, HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL), scenario and
period, the model's monthly quantile changes are applied to each ERA5-Land cell's historical series (coldvine.qdm;
the model cell nearest the ERA5-Land cell that has data): Tmax/Tmin additive (NEX bias-adjusted for the four NEX
models, raw ESGF for AWI), SWE multiplicative with SSR (raw ESGF snw; S1), precipitation multiplicative (NEX pr; raw
ESGF pr for AWI) for S2. Counterfactuals (section 6): air effect = E(future air, historical snow) - E(historical);
snow effect = E(historical air, future snow) - E(historical); total = E(future air, future snow) - E(historical);
E = mean over winters (Nov-Apr) and cells of the days with B3-predicted soil minimum below the threshold.
S2: snow from the degree-day model (DDF calibrated on ERA5-Land forcing), historical and future forcing; its
reference is S2's own historical snow (interpretation, logged).
Sensitivities (section 9): layer 3; thresholds -11.4 (V. riparia), -5.0 (Concord), LT10 -4.0, LT90 -7.0; burial
offset +1.1 degC (layer 2); Minusinsk masks off/400/600.
Outputs: docs/phase6b/projB_b3_validation.csv, projB_effects.csv (per model), projB_ddf.csv
"""
from __future__ import annotations

import argparse
import glob
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.projectb import calibrate_ddf, degree_day_snow, exposure, features, fit_b3, predict_b3
from coldvine.qdm import TRACE, apply_by_month
from future_projectA import PERIODS, SSPS, cell_series, load_box
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase6b"
MODELS = ["AWI-ESM-1-REcoM", "HadGEM3-GC31-LL", "IPSL-CM6A-LR", "MPI-ESM1-2-LR", "UKESM1-0-LL"]
NEX_B = {"HadGEM3-GC31-LL", "IPSL-CM6A-LR", "MPI-ESM1-2-LR", "UKESM1-0-LL"}
THRESHOLDS = {"LT50 -5.8 (primary)": (-5.8, 0.0), "V. riparia -11.4": (-11.4, 0.0), "Concord -5.0": (-5.0, 0.0),
              "LT10 -4.0": (-4.0, 0.0), "LT90 -7.0": (-7.0, 0.0), "burial offset +1.1": (-5.8, 1.1)}


def era5_daily(region: str, reg: dict):
    """Daily ERA5-Land inputs per land cell (local days), 1 Aug 1984 - 31 Jul 2014."""
    off = pd.Timedelta(hours=reg["utc_offset_h"])
    tiles = region_tiles(region, ROOT)

    def hourly(var):
        tag = {"t2m": "t2m", "stl2": "stl2", "stl3": "stl3", "tp": "precip"}[var]
        h = open_variable([z for z in tiles if tag in z.name], var)
        h = h.sel(valid_time=slice("1984-07-30", "2014-08-02"))
        return inside(h.to_dataset(name=var), reg["box"])[var].load()

    t2m = hourly("t2m")
    first = t2m.isel(valid_time=0)
    land = first.notnull().values
    flags = {mm: (masked(first, {**reg, "max_elevation_m": mm}, region).notnull().values[land] if reg.get("max_elevation_m")
                  else np.ones(land.sum(), bool)) for mm in (400, 500, 600)}
    lat, lon = np.meshgrid(first.latitude.values, first.longitude.values, indexing="ij")
    idx = pd.DatetimeIndex(t2m.valid_time.values) + off
    keep = (idx >= "1984-08-01") & (idx < "2014-08-01")

    def daily(da, how):
        x = da.values.reshape(da.shape[0], -1)[:, land.ravel()][keep].astype("float32")
        x = x.reshape(-1, 24, x.shape[1])
        return {"min": x.min(axis=1), "max": x.max(axis=1), "sum": x.sum(axis=1)}[how]

    tx, tn = daily(t2m, "max") - 273.15, daily(t2m, "min") - 273.15
    s2 = daily(hourly("stl2"), "min") - 273.15
    s3 = daily(hourly("stl3"), "min") - 273.15
    tp_files = [z for z in tiles if "precip" in z.name]
    pr = daily(hourly("tp"), "sum") * 1000.0 if tp_files else None
    days = pd.date_range("1984-08-01", "2014-07-31")
    sw = xr.concat([xr.open_dataset(f)["sd"].load() for f in sorted((ROOT / "data/raw/era5land_swe" / region).glob("swe6h_*.nc"))],
                   "valid_time").sortby("valid_time").resample(valid_time="1D").mean() * 1000.0
    sw = sw.sel(latitude=first.latitude.values, longitude=first.longitude.values, method="nearest").sel(valid_time=slice(days[0], days[-1]))
    swe = sw.values.reshape(sw.shape[0], -1)[:, land.ravel()]
    return {"days": days, "tx": tx, "tn": tn, "soil2": s2, "soil3": s3, "pr": pr, "swe": swe,
            "lat": lat[land], "lon": lon[land], "flags": flags}


def esgf_box(model: str, var: str, scenario: str) -> xr.DataArray | None:
    files = sorted(glob.glob(str(ROOT / f"data/raw/esgf_{var}" / model / f"{var}_day_{model}_{scenario}_*.nc")))
    return xr.open_mfdataset(files, combine="by_coords", use_cftime=True)[var] if files else None


def nex_box(model: str, var: str, scenario: str, region: str) -> xr.DataArray | None:
    yrs = range(1984, 2015) if scenario == "historical" else range(2041, 2101)
    for root in (ROOT / "data/raw/pilot", ROOT / "data/raw/future"):
        files = [root / f"nex_{region}" / model / f"{var}_{scenario}_{y}.nc" for y in yrs]
        if all(f.exists() for f in files):
            return xr.open_mfdataset([str(f) for f in files], combine="by_coords", use_cftime=True)[var].load()
    return None


def model_cells(model, var, scenario, lats, lons, reg, region) -> list[pd.DataFrame] | None:
    """Daily model series (degC; precipitation mm/day; snw kg m-2) at the nearest model cell with data for each
    ERA5-Land cell."""
    if var in ("tasmax", "tasmin", "pr") and model in NEX_B:
        da = nex_box(model, var, scenario, region)
    else:
        da = esgf_box(model, var, scenario)
        if da is not None:
            n, w, s_, e = reg["box"]
            pad = 4.0
            lo = (lambda x: x % 360) if float(da.lon.max()) > 180 else (lambda x: x)
            sub = da.sel(lat=slice(s_ - pad, n + pad)) if da.lat[0] < da.lat[-1] else da.sel(lat=slice(n + pad, s_ - pad))
            lw, le = lo(w - pad), lo(e + pad)
            da = sub.where((sub.lon >= min(lw, le)) & (sub.lon <= max(lw, le)), drop=True).load()
    if da is None:
        return None
    if var in ("tasmax", "tasmin") and float(da.mean()) > 150:
        da = da - 273.15
    if var == "pr" and float(da.max()) < 1:                       # kg m-2 s-1 -> mm per day
        da = da * 86400.0
    return [cell_series(da, la, lo_) for la, lo_ in zip(lats, lons)]


def run_region(region: str, reg: dict) -> tuple[list, list, list]:
    E = era5_daily(region, reg)
    days = E["days"]
    months = days.month.to_numpy()
    winters = np.where(months >= 8, days.year + 1, days.year)
    in_base = (winters >= 1985) & (winters <= 2014)
    tmean = (E["tx"] + E["tn"]) / 2
    val, ddf_rows, rows = [], [], []
    b3 = {}
    for layer in ("soil2", "soil3"):
        X = features(tmean, E["swe"])
        wswe = pd.Series(np.nanmean(np.where(np.isin(months, [11, 12, 1, 2, 3, 4])[:, None], E["swe"], np.nan), axis=1)).groupby(winters).mean()
        snowy = wswe[wswe.index.isin(range(1985, 2015))]
        snowy_w = set(snowy[snowy > snowy.median()].index)
        tr = np.isin(winters, list(snowy_w)) & in_base
        te = (~np.isin(winters, list(snowy_w))) & in_base
        c_tr = fit_b3(X, E[layer], months, tr)
        p = predict_b3(c_tr, X, months)
        for name, sel in [("train: snowy winters", tr), ("test: low-snow winters", te)]:
            m = sel & np.isin(months, [11, 12, 1, 2, 3, 4])
            e = (p[m] - E[layer][m]).ravel()
            e = e[np.isfinite(e)]
            val.append({"region": region, "layer": layer, "set": name, "rmse": float(np.sqrt((e ** 2).mean())),
                        "bias": float(e.mean()), "n": int(e.size)})
        b3[layer] = fit_b3(X, E[layer], months, in_base)
    print(f"{region}: B3 fitted", flush=True)

    Xb = features(tmean, E["swe"])
    ranges = {mo: (np.nanmin(Xb[(months == mo) & in_base][..., 1:4], axis=(0, 1)),
                   np.nanmax(Xb[(months == mo) & in_base][..., 1:4], axis=(0, 1))) for mo in (11, 12, 1, 2, 3, 4)}

    def outside(t, swe, cells):
        """Share of Nov-Apr cell-days (1985-2014 sequence, masked cells) with any B3 input (T7, T30, L) outside the
        range seen in that month's training data (diagnostic only)."""
        X = features(t, swe)
        n = o = 0
        for mo, (lo, hi) in ranges.items():
            sel = (months == mo) & in_base
            x = X[sel][:, cells, 1:4]
            bad = ((x < lo) | (x > hi)).any(axis=-1)
            o += int(bad.sum()); n += bad.size
        return o / n

    def soil(t, swe):
        X = features(t, swe)
        return {layer: predict_b3(b3[layer], X, months) for layer in ("soil2", "soil3")}

    def E_of(sp, layer, thr, off, cells):
        ex = exposure(sp[layer][:, cells], months, winters, thr, off)
        return float(ex[(ex.index >= 1985) & (ex.index <= 2014)].values.mean())

    s2 = E["pr"] is not None and np.nanmax(E["swe"]) > 3
    if s2:
        ok = in_base
        ddf, rmse = calibrate_ddf(tmean[ok], E["pr"][ok], E["swe"][ok])
        ddf_rows.append({"region": region, "ddf": ddf, "rmse": rmse})
        swe_s2h = degree_day_snow(tmean, E["pr"], ddf)
        soil_s2h = soil(tmean, swe_s2h)
    soil_hist = soil(tmean, E["swe"])
    masks = {"500 m (primary)": E["flags"][500], "400 m": E["flags"][400], "600 m": E["flags"][600],
             "off": np.ones_like(E["flags"][500])} if reg.get("max_elevation_m") else {"none": np.ones_like(E["flags"][500])}
    for model in MODELS:
        hist = {v: model_cells(model, v, "historical", E["lat"], E["lon"], reg, region) for v in ("tasmax", "tasmin", "snw", "pr")}
        if any(hist[v] is None for v in ("tasmax", "tasmin", "snw")):
            print(f"  {model}: historical data missing", flush=True)
            continue
        for scen in SSPS:
            fut = {v: model_cells(model, v, scen, E["lat"], E["lon"], reg, region) for v in ("tasmax", "tasmin", "snw", "pr")}
            if any(fut[v] is None for v in ("tasmax", "tasmin", "snw")):
                print(f"  {model} {scen}: data missing", flush=True)
                continue
            for pname, (y0, y1) in PERIODS.items():
                new = {}
                for v, key, kind in [("tasmax", "tx", "additive"), ("tasmin", "tn", "additive"), ("snw", "swe", "mult"),
                                     ("pr", "pr", "mult")]:
                    if E.get(key) is None or hist[v] is None or fut[v] is None:
                        continue
                    arr = np.empty_like(E[key], dtype=float)
                    for k in range(E[key].shape[1]):
                        h, f = hist[v][k], fut[v][k]
                        h = h[(h.year >= 1985) & (h.year <= 2014)]
                        f = f[(f.year >= y0) & (f.year <= y1)]
                        arr[:, k] = apply_by_month(E[key][:, k], months, h.v.to_numpy(), h.month.to_numpy(),
                                                   f.v.to_numpy(), f.month.to_numpy(), kind="additive" if kind == "additive" else "mult",
                                                   trace=TRACE.get(v, 0.05))
                    new[key] = arr
                ftn = np.minimum(new["tn"], new["tx"])
                ft = (new["tx"] + ftn) / 2
                P = {"h": soil_hist, "fa": soil(ft, E["swe"]), "fs": soil(tmean, new["swe"]), "ff": soil(ft, new["swe"])}
                if s2 and "pr" in new:
                    swe_s2f = degree_day_snow(ft, new["pr"], ddf)
                    P.update({"2h": soil_s2h, "2fa": soil(ft, swe_s2h), "2fs": soil(tmean, swe_s2f), "2ff": soil(ft, swe_s2f)})
                for mname, cells in masks.items():
                    for layer in ("soil2", "soil3"):
                        for tname, (thr, off) in THRESHOLDS.items():
                            if layer == "soil3" and tname != "LT50 -5.8 (primary)":
                                continue
                            e = {k: E_of(v, layer, thr, off, cells) for k, v in P.items()}
                            r = {"region": region, "model": model, "scenario": scen, "period": pname, "mask": mname,
                                 "layer": layer, "threshold": tname, "E_hist": e["h"], "S1_air": e["fa"] - e["h"],
                                 "S1_snow": e["fs"] - e["h"], "S1_total": e["ff"] - e["h"]}
                            if layer == "soil2" and tname.startswith("LT50"):
                                r["B3_inputs_outside_training_S1_future"] = outside(ft, new["swe"], cells)
                                if "2ff" in P:
                                    r["B3_inputs_outside_training_S2_future"] = outside(ft, swe_s2f, cells)
                            if "2h" in e:
                                r.update({"S2_E_hist": e["2h"], "S2_air": e["2fa"] - e["2h"], "S2_snow": e["2fs"] - e["2h"],
                                          "S2_total": e["2ff"] - e["2h"]})
                            rows.append(r)
            print(f"  {model} {scen} done", flush=True)
    return val, ddf_rows, rows


def main(argv=None):
    warnings.simplefilter("ignore")
    ap = argparse.ArgumentParser()
    ap.add_argument("--regions", nargs="*", default=None)
    a = ap.parse_args(argv)
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    V, D, R = [], [], []
    for region in a.regions or ["finger_lakes", "mountain_grove", "minusinsk", "primorsky", "tampa", "santa_cruz_mtns"]:
        v, d, r = run_region(region, regions[region])
        V += v; D += d; R += r
        OUT.mkdir(parents=True, exist_ok=True)
        tag = "" if a.regions is None else "_" + "_".join(a.regions)
        pd.DataFrame(V).to_csv(OUT / f"projB_b3_validation{tag}.csv", index=False, float_format="%.4f")
        pd.DataFrame(D).to_csv(OUT / f"projB_ddf{tag}.csv", index=False, float_format="%.4f")
        pd.DataFrame(R).to_csv(OUT / f"projB_effects{tag}.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
