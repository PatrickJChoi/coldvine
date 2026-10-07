"""Model screening, Rule B (PREREGISTRATION section 7), Project B snow, historical runs only (seasons 1985-2014,
1 Aug 1984 - 31 Jul 2014).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\screening_rule_b.py

Per region and Project B model (raw CMIP6 daily snw, ESGF; data/raw/esgf_snw):
- S1 adjustment, historical: each ERA5-Land land cell takes the model cell that contains it (nearest centre); per
  calendar month, SSR + quantile mapping onto that cell's ERA5-Land SWE (coldvine.snow.ssr_qm); the adjusted cells are
  averaged over the region's land cells (Minusinsk above 500 m masked), as for the reference.
- Snow-season metrics (coldvine.snow; definitions fixed by the PI on 2026-10-08): continuous cover, onset, melt date,
  duration, peak SWE.
1. Plausibility (PI's reading, 2026-10-08: frequencies, since GCM winters are not real years): excluded if the model's
   share of seasons with continuous cover is below 50% of ERA5-Land's share, or ERA5-Land's below 50% of the model's.
2. Envelope as in Rule A: references ERA5-Land and ERA5-Land shifted by the mean station-minus-ERA5-Land difference
   (GHCN SNWD; onset, melt and duration only; peak SWE from ERA5-Land alone), widened by 1.96 sqrt(2) sigma / sqrt(30);
   excluded if >= 2 of the 4 metrics lie outside. Onset and melt are averaged over seasons with a snow-covered run,
   duration (longest run) and peak over all seasons.
3. Fewer than 3 of the 5 models left in a region: per-model results only.
Outputs: docs/phase6/screening_rule_b_metrics.csv, screening_rule_b.csv, screening_rule_b_summary.csv
"""
from __future__ import annotations

import glob
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from coldvine.config import load_config
from coldvine.snow import SNOW_DAY_DEPTH_MM, season_metrics, ssr_qm
from coldvine.stations import nearest_land_cell, read_ghcnd_csv
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase6"
MODELS = ["AWI-ESM-1-REcoM", "HadGEM3-GC31-LL", "IPSL-CM6A-LR", "MPI-ESM1-2-LR", "UKESM1-0-LL"]
SEASONS = range(1985, 2015)
WIDEN = 1.96 * np.sqrt(2) / np.sqrt(30)


def era5_swe(region: str) -> xr.DataArray:
    """Daily ERA5-Land SWE (kg m-2) on UTC days: mean of the 00/06/12/18 UTC values (scripts/fetch_era5land_swe.py)."""
    files = sorted((ROOT / "data/raw/era5land_swe" / region).glob("swe6h_*.nc"))
    da = xr.concat([xr.open_dataset(f)["sd"].load() for f in files], "valid_time") * 1000.0      # m w.e. -> kg m-2
    da = da.sortby("valid_time")
    return da.resample(valid_time="1D").mean().rename({"valid_time": "time"})


def labels(t) -> pd.DataFrame:
    return pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values})


def season_index(lab: pd.DataFrame) -> np.ndarray:
    return np.where(lab.month >= 8, lab.year + 1, lab.year)


def per_season(series: np.ndarray, lab: pd.DataFrame) -> pd.DataFrame:
    s = season_index(lab)
    rows = []
    for k in SEASONS:
        sel = s == k
        if sel.sum() >= 360:
            rows.append({"season": k, **season_metrics(series[sel])})
    return pd.DataFrame(rows)


def summary(ps: pd.DataFrame) -> dict:
    return {"continuous_share": ps["continuous"].mean(), "onset": ps["onset"].mean(), "melt": ps["melt"].mean(),
            "duration": ps["duration"].mean(), "peak": ps["peak"].mean()}


def interannual_sd(ps: pd.DataFrame) -> dict:
    return {m: ps[m].std(ddof=1) for m in ["onset", "melt", "duration", "peak"]}


def model_adjusted(model: str, region: str, reg: dict, ref: xr.DataArray, land: np.ndarray) -> tuple[np.ndarray, pd.DataFrame]:
    files = sorted(glob.glob(str(ROOT / "data/raw/esgf_snw" / model / "*.nc")))
    ds = xr.open_mfdataset(files, combine="by_coords", use_cftime=True)
    snw = ds["snw"]
    t = snw.time
    keep = ((t.dt.year > 1984) | ((t.dt.year == 1984) & (t.dt.month >= 8))) & \
           ((t.dt.year < 2014) | ((t.dt.year == 2014) & (t.dt.month <= 7)))
    snw = snw.sel(time=keep)
    n, w, s, e = reg["box"]
    lat = ref.latitude.values
    lon = ref.longitude.values
    mlon = np.asarray(snw.lon.values)
    lon_m = lon % 360 if mlon.max() > 180 else lon
    pad = 3 * float(np.abs(np.diff(snw.lat.values)).max())
    sub = snw.sel(lat=slice(min(s, n) - pad, max(s, n) + pad)) if snw.lat[0] < snw.lat[-1] else snw.sel(lat=slice(max(s, n) + pad, min(s, n) - pad))
    sub = sub.load()
    mlab = labels(sub.time)
    rlab = labels(ref.time)
    rng = np.random.default_rng(0)
    cells = np.argwhere(land)
    adj = np.zeros((sub.sizes["time"], len(cells)))
    for k, (i, j) in enumerate(cells):
        mx = sub.sel(lat=lat[i], lon=lon_m[j], method="nearest").values.astype(float)
        rx = ref.values[:, i, j].astype(float)
        for mo in range(1, 13):
            ms, rs = (mlab.month == mo).to_numpy(), ((rlab.month == mo) & (rlab.year >= 1984)).to_numpy()
            adj[ms, k] = ssr_qm(np.nan_to_num(mx[ms]), rx[rs][np.isfinite(rx[rs])], rng)
    return adj.mean(axis=1), mlab


def station_shift(region: str, ref: xr.DataArray) -> tuple[dict, int]:
    """Mean station-minus-ERA5-Land difference in onset, melt and duration (GHCN SNWD >= 1 cm vs SWE >= 3 kg m-2 at
    the station's nearest land cell), over seasons with >= 90% of 1 Oct - 31 May SNWD present; stations with >= 10
    such seasons."""
    st = pd.read_fwf(ROOT / "data/raw/ghcnd/ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30)], names=["id", "lat", "lon"])
    ids = pd.read_csv(ROOT / "docs/phase3/station_anchor_eligibility.csv")
    ids = ids[ids.region == region].merge(st, on="id")
    diffs = []
    for _, a in ids.iterrows():
        raw = read_ghcnd_csv(ROOT / f"data/raw/ghcnd/by_station/{a.id}.csv.gz")
        sd = raw[(raw.element == "SNWD") & raw.qflag.isna()].set_index("date").value
        sd = sd[~sd.index.duplicated()].asfreq("D")
        if sd.dropna().empty:
            continue
        clat, clon = nearest_land_cell(ref.isel(time=0), a.lat, a.lon)
        e = ref.sel(latitude=clat, longitude=clon).to_series()
        rows = []
        for k in SEASONS:
            idx = pd.date_range(f"{k - 1}-08-01", f"{k}-07-31")
            core = pd.date_range(f"{k - 1}-10-01", f"{k}-05-31")
            x = sd.reindex(idx)
            if x.reindex(core).notna().mean() < 0.9:
                continue
            ms = season_metrics(x.to_numpy(), SNOW_DAY_DEPTH_MM)
            me = season_metrics(e.reindex(idx).to_numpy())
            rows.append({m: ms[m] - me[m] for m in ["onset", "melt", "duration"]})
        if len(rows) >= 10:
            diffs.append(pd.DataFrame(rows).mean())
    if not diffs:
        return {m: 0.0 for m in ["onset", "melt", "duration"]}, 0
    return pd.DataFrame(diffs).mean().to_dict(), len(diffs)


def main():
    warnings.simplefilter("ignore")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    metr, mod_rows = [], []
    for region, reg in regions.items():
        ref = inside(era5_swe(region).to_dataset(name="swe"), reg["box"])["swe"]
        ref = masked(ref, reg, region)
        land = ref.isel(time=0).notnull().values
        rlab = labels(ref.time)
        eps = per_season(np.nanmean(ref.values.reshape(ref.shape[0], -1)[:, land.ravel()], axis=1), rlab)
        es, esd = summary(eps), interannual_sd(eps)
        shift, n_st = station_shift(region, ref)
        for model in MODELS:
            series, mlab = model_adjusted(model, region, reg, ref, land)
            mps = per_season(series, mlab)
            ms = summary(mps)
            plaus_fail = (es["continuous_share"] > 0 and ms["continuous_share"] < 0.5 * es["continuous_share"]) or \
                         (ms["continuous_share"] > 0 and es["continuous_share"] < 0.5 * ms["continuous_share"])
            outside = 0
            for m in ["onset", "melt", "duration", "peak"]:
                if not np.isfinite(es[m]) or not np.isfinite(ms[m]):
                    out = None
                else:
                    refs = [es[m], es[m] + shift.get(m, 0.0)] if m != "peak" else [es[m]]
                    lo, hi = min(refs) - WIDEN * esd[m], max(refs) + WIDEN * esd[m]
                    out = bool(not (lo <= ms[m] <= hi))
                    outside += out
                metr.append({"region": region, "model": model, "metric": m, "model_value": ms[m], "era5land": es[m],
                             "station_shift": shift.get(m, np.nan) if m != "peak" else np.nan, "stations_used": n_st,
                             "sigma": esd[m], "outside": out})
            mod_rows.append({"region": region, "model": model, "era5_continuous_share": es["continuous_share"],
                             "model_continuous_share": ms["continuous_share"], "plausibility_fail": plaus_fail,
                             "n_outside": outside, "excluded": bool(plaus_fail or outside >= 2)})
            print(f"{region} {model}: plausibility {'FAIL' if plaus_fail else 'ok'}, {outside} outside", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(metr).to_csv(OUT / "screening_rule_b_metrics.csv", index=False, float_format="%.3f")
    m = pd.DataFrame(mod_rows)
    m.to_csv(OUT / "screening_rule_b.csv", index=False, float_format="%.3f")
    summ = [{"region": r, "passing": int((~g.excluded).sum()), "passing_models": ";".join(g[~g.excluded].model),
             "excluded": ";".join(g[g.excluded].model),
             "status": "ensemble" if (~g.excluded).sum() >= 3 else "per-model only (< 3 of 5)"} for r, g in m.groupby("region")]
    pd.DataFrame(summ).to_csv(OUT / "screening_rule_b_summary.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
    print(pd.DataFrame(summ).to_string(index=False))


if __name__ == "__main__":
    main()
