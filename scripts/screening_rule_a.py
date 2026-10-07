"""Model screening, Rule A (PREREGISTRATION section 7), on the historical runs 1985-2014 (DJF winters, native UTC days).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\screening_rule_a.py

Per region and product (NEX-GDDP-CMIP6, 30 models; ISIMIP3b, 12 models; configs/screening.yaml):
1. four 1985-2014 DJF metrics per model on its native days over the region's land cells: WVI (SD of day-to-day Tmin
   changes), thaw days, coldest night, mean Tmin (box mean series, as in the registered pilot);
2. envelope: the range of (a) ERA5-Land on UTC days and (b) ERA5-Land corrected by the region's stations (mean
   station-minus-ERA5-Land difference on matched windows, docs/phase3/stations_<region>_metrics.csv; a ratio for WVI),
   widened on each side by 1.96 * sqrt(2) * sigma / sqrt(30), sigma = interannual SD in ERA5-Land (UTC);
3. a model is excluded from that region's primary ensemble if >= 2 of the 4 metrics lie outside;
4. shared product bias: a metric outside for >= 80% of a product's models in a region is a limitation of the product
   there and does not count towards excluding models; the product's direct-route false springs there are flagged;
5. minimum ensemble: < 5 remaining models -> per-model reporting only, and "no robust change" for that product there.
Interpretation (logged): a model cell is a land cell if >= 50% of the ERA5-Land 0.1-degree cells inside it are land;
the Minusinsk elevation mask (500 m) is applied at each grid's own resolution.
Outputs: docs/phase6/screening_rule_a_metrics.csv, screening_rule_a.csv (per model), screening_rule_a_summary.csv.
"""
from __future__ import annotations

import glob
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.winter import winter_metrics
from pilot_compare import era5land_daily, inside, masked, unzip_nc

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase6"
RAW = ROOT / "data" / "raw" / "pilot"
METRICS = {"sd_dtmin": "ratio", "thaw_days": "diff", "coldest_night": "diff", "mean_tmin": "diff"}
WIDEN = 1.96 * np.sqrt(2) / np.sqrt(30)
WINTERS = (1985, 2014)


def land_mask(lats, lons, era_land: xr.DataArray) -> np.ndarray:
    """True where >= 50% of the ERA5-Land cells inside the model cell are land (era_land: bool, latitude/longitude,
    longitudes in the same convention as lons)."""
    lats, lons = np.asarray(lats), np.asarray(lons)
    dl = float(np.abs(np.diff(lats)).min()) if len(lats) > 1 else 0.5
    dn = float(np.abs(np.diff(lons)).min()) if len(lons) > 1 else dl
    el, en, ev = era_land.latitude.values, era_land.longitude.values, era_land.values
    m = np.zeros((len(lats), len(lons)), bool)
    for i, la in enumerate(lats):
        ri = np.abs(el - la) <= dl / 2 + 1e-9
        for j, lo in enumerate(lons):
            cj = np.abs(en - lo) <= dn / 2 + 1e-9
            sub = ev[np.ix_(ri, cj)]
            m[i, j] = sub.size > 0 and sub.mean() >= 0.5
    return m


def box_frame(da: xr.DataArray, mask: np.ndarray) -> pd.DataFrame:
    latn = "lat" if "lat" in da.dims else "latitude"
    lonn = "lon" if "lon" in da.dims else "longitude"
    m = xr.DataArray(mask, dims=(latn, lonn), coords={latn: da[latn], lonn: da[lonn]})
    s = da.where(m).mean([latn, lonn])
    v = s.values - 273.15 if float(s.mean()) > 150 else s.values
    t = s["time"]
    return pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values, "v": v})


def model_series(product: str, model: str, region: str, reg: dict, era_land: xr.DataArray) -> pd.DataFrame | None:
    frames = {}
    for var in ("tasmax", "tasmin"):
        if product == "NEX":
            files = [RAW / f"nex_{region}" / model / f"{var}_historical_{y}.nc" for y in range(WINTERS[0] - 1, WINTERS[1] + 1)]
            if not all(f.exists() for f in files):
                return None
            ds = xr.open_mfdataset([str(f) for f in files], combine="by_coords")
            da = inside(ds, reg["box"], lon360=True)[var].load()
            el = era_land.assign_coords(longitude=era_land.longitude % 360)
        else:
            zips = sorted(glob.glob(str(RAW / f"isimip_{region}" / model.lower() / f"*_{var}_*_cutout.zip")))
            if len(zips) < 4:
                return None
            da = xr.concat([inside(xr.open_dataset(unzip_nc(Path(z))), reg["box"])[var].load() for z in zips], "time")
            el = era_land
        latn = "lat" if "lat" in da.dims else "latitude"
        lonn = "lon" if "lon" in da.dims else "longitude"
        lm = land_mask(da[latn].values, da[lonn].values, el)
        if reg.get("max_elevation_m"):
            lm &= masked(da.isel(time=0), reg, region).notnull().values
        if not lm.any():
            return None
        f = box_frame(da, lm)
        frames[var] = f.rename(columns={"v": var})
    df = frames["tasmax"].merge(frames["tasmin"], on=["year", "month", "day"])
    df = df[(df.year >= WINTERS[0] - 1) & (df.year <= WINTERS[1])]
    return df


def winter_means(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    w = winter_metrics(df)
    w = w[(w.winter >= WINTERS[0]) & (w.winter <= WINTERS[1])]
    return w[list(METRICS)].mean(), w[list(METRICS)].std(ddof=1)


def station_adjustment(region: str) -> dict:
    st = pd.read_csv(ROOT / f"docs/phase3/stations_{region}_metrics.csv")
    s = st[st.source == "station (own window)"].set_index("id")
    e = st[st.source == "ERA5-Land matched window"].set_index("id")
    return {m: float((s[m] / e[m]).mean()) if k == "ratio" else float((s[m] - e[m]).mean()) for m, k in METRICS.items()}


def envelope(era: float, adj: float, kind: str, sigma: float) -> tuple[float, float]:
    refs = [era, era * adj if kind == "ratio" else era + adj]
    half = WIDEN * sigma
    return min(refs) - half, max(refs) + half


def decide(per: pd.DataFrame) -> pd.DataFrame:
    """per: rows (region, product, model, metric, outside). Adds shared-bias flags, exclusion and ensemble status."""
    share = per.groupby(["region", "product", "metric"]).outside.mean().rename("share_outside").reset_index()
    per = per.merge(share, on=["region", "product", "metric"])
    per["shared_bias"] = per.share_outside >= 0.8
    per["counts"] = per.outside & ~per.shared_bias
    m = per.groupby(["region", "product", "model"]).agg(
        n_outside=("outside", "sum"), n_counted=("counts", "sum"),
        outside_metrics=("metric", lambda s: ";".join(s[per.loc[s.index, "outside"]])),
        shared_bias_metrics=("metric", lambda s: ";".join(s[per.loc[s.index, "shared_bias"]]))).reset_index()
    m["excluded"] = m.n_counted >= 2
    return per, m


def main():
    warnings.simplefilter("ignore")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    cfg = load_config(ROOT / "configs" / "screening.yaml")
    products = {"NEX": list(cfg["nex"]), "ISIMIP": cfg["isimip"]["primary"] + cfg["isimip"]["secondary"]}
    rows, metr, missing = [], [], []
    for region in cfg["regions"]:
        reg = regions[region]
        h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
        era_land = h.isel(valid_time=0).notnull().load()
        era = era5land_daily(h, 0, reg["box"], WINTERS[0] - 1, WINTERS[1], reg, region)
        era_mean, era_sd = winter_means(era)
        adj = station_adjustment(region)
        for product, models in products.items():
            for model in models:
                df = model_series(product, model, region, reg, era_land)
                if df is None:
                    missing.append({"region": region, "product": product, "model": model})
                    continue
                mm, _ = winter_means(df)
                for met, kind in METRICS.items():
                    lo, hi = envelope(era_mean[met], adj[met], kind, era_sd[met])
                    metr.append({"region": region, "product": product, "model": model, "metric": met,
                                 "model_value": mm[met], "era5land_utc": era_mean[met], "station_adjustment": adj[met],
                                 "sigma": era_sd[met], "env_lo": lo, "env_hi": hi,
                                 "outside": bool(not (lo <= mm[met] <= hi))})
            print(f"{region} {product}: done", flush=True)
    per, models_df = decide(pd.DataFrame(metr))
    OUT.mkdir(parents=True, exist_ok=True)
    per.to_csv(OUT / "screening_rule_a_metrics.csv", index=False, float_format="%.4f")
    models_df.to_csv(OUT / "screening_rule_a.csv", index=False)
    summ = []
    for (region, product), g in models_df.groupby(["region", "product"]):
        kept = g[~g.excluded].model.tolist()
        shared = sorted({x for s in g.shared_bias_metrics for x in s.split(";") if x})
        summ.append({"region": region, "product": product, "models": len(g), "passing": len(kept),
                     "excluded": ";".join(g[g.excluded].model), "shared_bias_metrics": ";".join(shared),
                     "ensemble_status": "ensemble" if len(kept) >= 5 else "per-model only (< 5); no robust change",
                     "passing_models": ";".join(kept)})
    pd.DataFrame(summ).to_csv(OUT / "screening_rule_a_summary.csv", index=False)
    if missing:
        pd.DataFrame(missing).to_csv(OUT / "screening_rule_a_missing.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
    print(pd.DataFrame(summ)[["region", "product", "models", "passing", "excluded", "shared_bias_metrics", "ensemble_status"]].to_string(index=False))
    print("missing model data:", len(missing))


if __name__ == "__main__":
    main()
