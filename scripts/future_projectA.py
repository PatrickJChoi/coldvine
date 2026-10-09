"""Project A future outcomes per site, model, scenario and period (PREREGISTRATION sections 3, 5, 5b, 6, 9;
amendment 1). Inputs only; decisions are made in scripts/future_decisions.py.

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\future_projectA.py [--regions ...] [--routes qdm direct]

Sites: every anchor station (19; Tampa and the Santa Cruz Mountains are descriptive). Seasons: the 30 seasons
1985-2014 (1 Aug 1984 - 31 Jul 2014) as baseline; futures 2041-2070 and 2071-2100, SSP2-4.5 and SSP5-8.5.
Models: NEX-GDDP-CMIP6 (29 available) and ISIMIP3b (12); the model cell nearest the site that has data.
- QDM route (primary; level and threshold metrics): each model's monthly quantile changes in tasmax and tasmin
  (future period vs its own 1985-2014 run, on its own days) are applied to the site's baseline local-day series
  (coldvine.qdm, additive), which keeps the historical day sequence; hourly values are the baseline ERA5-Land hourly
  trace rescaled to the new daily extremes (section 5b). Baselines: station-corrected (primary); raw ERA5-Land at the
  anchor cell and UTC days (sensitivities, section 9). Corrected Tmin above Tmax is set to Tmax (counted).
- Direct route (sensitivity): the hardiness model on each product's own daily series at the site cell (UTC days),
  hourly values rebuilt with chillR's idealized curve (section 5b); change against the same model's 1985-2014 run.
Outcomes per season (historical_outcomes.season_block): NYUS.1 at LT50/LT10/LT90 (false spring, midwinter kill,
onset), WAUS.2 Concord and Sunbelt, the WAUS.2 hybrid group (dormant-bud false springs, lower bound), thaw days,
WVI, and in Minusinsk the false springs after uncovering on 1 Apr, 15 Apr, 30 Apr and the condition-based date.
Outputs (intermediate, not committed): outputs/phase6b/projA_<region>.pkl
"""
from __future__ import annotations

import argparse
import glob
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.firewall import check
from coldvine.hourly import make_hourly_temps
from coldvine.qdm import apply_by_month
from coldvine.stationcorr import correct_daily, fit_qm, windowed_by_decade
from coldvine.stations import nearest_land_cell, read_ghcnd_csv, station_daily
from historical_outcomes import season_block
from pilot_compare import unzip_nc

ROOT = Path(__file__).resolve().parents[1]
PILOT, FUT = ROOT / "data/raw/pilot", ROOT / "data/raw/future"
OUT = ROOT / "outputs" / "phase6b"
SSPS = ["ssp245", "ssp585"]
PERIODS = {"2041-2070": (2041, 2070), "2071-2100": (2071, 2100)}
BASE = range(1985, 2015)
UNAVAILABLE = {"CMCC-CM2-SR5"}
CUM = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])


def models() -> dict[str, list[str]]:
    cfg = load_config(ROOT / "configs" / "screening.yaml")
    return {"NEX": [m for m in cfg["nex"] if m not in UNAVAILABLE],
            "ISIMIP": cfg["isimip"]["primary"] + cfg["isimip"]["secondary"]}


def load_box(product: str, model: str, scenario: str, var: str, region: str) -> xr.DataArray | None:
    """Model daily field (degC) over the region box: historical 1984-2014 or the future 2041-2100."""
    if product == "NEX":
        root = PILOT if scenario == "historical" else FUT
        yrs = range(1984, 2015) if scenario == "historical" else range(2041, 2101)
        files = [root / f"nex_{region}" / model / f"{var}_{scenario}_{y}.nc" for y in yrs]
        if not all(f.exists() for f in files):
            return None
        da = xr.open_mfdataset([str(f) for f in files], combine="by_coords", use_cftime=True)[var].load()
    else:
        root = PILOT if scenario == "historical" else FUT
        zips = sorted(glob.glob(str(root / f"isimip_{region}" / model.lower() / f"*_{scenario}_{var}_*_cutout.zip")))
        if not zips:
            return None
        da = xr.concat([xr.open_dataset(unzip_nc(Path(z)), use_cftime=True)[var].load() for z in zips], "time")
    return (da - 273.15) if float(da.mean()) > 150 else da


def cell_series(da: xr.DataArray, lat: float, lon: float) -> pd.DataFrame:
    """Values at the nearest cell with data, with year/month/day labels (any calendar)."""
    latn = "lat" if "lat" in da.dims else "latitude"
    lonn = "lon" if "lon" in da.dims else "longitude"
    lo = lon % 360 if float(da[lonn].max()) > 180 else lon
    ok = da.isel(time=0).notnull()
    d2 = (da[latn] - lat) ** 2 + (da[lonn] - lo) ** 2
    d2 = d2.where(ok)
    idx = np.unravel_index(int(np.nanargmin(d2.values)), d2.shape)
    s = da.isel({latn: idx[0], lonn: idx[1]})
    t = s.time
    return pd.DataFrame({"year": t.dt.year.values, "month": t.dt.month.values, "day": t.dt.day.values, "v": s.values})


def condition_day(tmean: np.ndarray, months: np.ndarray, days: np.ndarray) -> np.ndarray:
    """Registered condition-based uncovering day per column (amendment 1, section 6): the first day on or after 1 Mar
    completing 3 consecutive days with daily mean > 0 degC (the run may begin before 1 Mar); 31 May if none by then."""
    i_mar = int(np.flatnonzero((months == 3) & (days == 1))[0])
    i_may = int(np.flatnonzero((months == 5) & (days >= 30))[-1])
    w = tmean > 0
    run = w.copy()
    run[1:] &= w[:-1]
    run[2:] &= w[:-2]
    run[:2] = False
    run[:i_mar] = False
    first = np.where(run.any(axis=0), run.argmax(axis=0), i_may)
    return np.minimum(first, i_may)


def site_baselines(region: str, reg: dict) -> list[dict]:
    """Per anchor: hourly UTC series at the cell, and daily baselines (station-corrected local, raw local, corrected UTC)."""
    st = pd.read_fwf(ROOT / "data/raw/ghcnd/ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30)], names=["id", "lat", "lon"])
    elig = pd.read_csv(ROOT / "docs/phase3/station_anchor_eligibility.csv").merge(st, on="id")
    win = pd.read_csv(ROOT / f"docs/phase3/stations_{region}_windows.csv")
    h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
    h = h.sel(valid_time=slice("1984-07-30", "2014-08-02"))
    out = []
    for _, a in elig[(elig.region == region) & elig.anchor].iterrows():
        clat, clon = nearest_land_cell(h.isel(valid_time=0), a.lat, a.lon)
        s_utc = pd.Series(h.sel(latitude=clat, longitude=clon).load().values - 273.15, index=pd.DatetimeIndex(h.valid_time.values))
        rh = {tuple(int(y) for y in r.decade.split("-")): int(r.reading_hour_tmax) for r in win[win.id == a.id].itertuples()}
        sd = station_daily(read_ghcnd_csv(ROOT / f"data/raw/ghcnd/by_station/{a.id}.csv.gz"))
        qmx = fit_qm(windowed_by_decade(s_utc, reg["utc_offset_h"], rh, "max"), sd.tasmax)
        qmn = fit_qm(windowed_by_decade(s_utc, reg["utc_offset_h"], rh, "min"), sd.tasmin)
        rec = {"station": a["name"], "lat": a.lat, "lon": a.lon, "cell": (clat, clon)}
        for dd, off in [("local", reg["utc_offset_h"]), ("UTC", 0)]:
            hs = s_utc.copy()
            hs.index = hs.index + pd.Timedelta(hours=off)
            hs = hs.loc["1984-08-01 00:00":"2014-07-31 23:00"]
            g = hs.groupby(hs.index.normalize())
            raw = pd.DataFrame({"tasmax": g.max(), "tasmin": g.min()})
            corr, _ = correct_daily(raw, qmx, qmn)
            rec[f"hourly_{dd}"] = hs
            rec[f"corrected_{dd}"] = corr
            if dd == "local":
                rec["raw_local"] = raw
        out.append(rec)
    return out


def qdm_series(base: pd.DataFrame, hist: dict, fut: dict, years) -> tuple[np.ndarray, np.ndarray, int]:
    """Future daily Tmax/Tmin from a baseline (days x 2) and a model's hist/fut cell series (dict var -> DataFrame)."""
    out = {}
    for v in ("tasmax", "tasmin"):
        h = hist[v][(hist[v].year >= 1985) & (hist[v].year <= 2014)]
        f = fut[v][(fut[v].year >= years[0]) & (fut[v].year <= years[1])]
        out[v] = apply_by_month(base[v].to_numpy(), base.index.month, h.v.to_numpy(), h.month.to_numpy(),
                                f.v.to_numpy(), f.month.to_numpy())
    bad = out["tasmin"] > out["tasmax"]
    return out["tasmax"], np.where(bad, out["tasmax"], out["tasmin"]), int(bad.sum())


def run_region(region: str, reg: dict, routes) -> pd.DataFrame:
    t0 = time.time()
    sites = site_baselines(region, reg)
    names = [s["station"] for s in sites]
    rows = []
    unc = region == "minusinsk"

    def collect(o, meta_cols, season):
        n = len(meta_cols)
        d = {k: np.broadcast_to(np.asarray(v), (n,)) for k, v in o.items()}
        df = pd.DataFrame(meta_cols)
        for k, v in d.items():
            df[k] = v
        df["season"] = season
        rows.append(df)

    def from_days(tx, tn, months, days):
        if not unc:
            return None
        i = lambda m, d: int(np.flatnonzero((months == m) & (days == d))[0])
        return {"1 Apr": i(4, 1), "15 Apr": i(4, 15), "30 Apr": i(4, 30),
                "condition": condition_day((tx + tn) / 2, months, days)}

    # ---- baseline outcomes (QDM route baselines), seasons 1985-2014
    for variant, hkey, dkey in [("station-corrected", "hourly_local", "corrected_local"),
                                ("raw ERA5-Land", "hourly_local", "raw_local"),
                                ("station-corrected, UTC days", "hourly_UTC", "corrected_UTC")]:
        for s in BASE:
            a = pd.Timestamp(s - 1, 8, 1)
            b = pd.Timestamp(s, 7, 31)
            H = np.column_stack([x[hkey].loc[a:b + pd.Timedelta(hours=23)].to_numpy() for x in sites])
            tx = np.column_stack([x[dkey].tasmax.loc[a:b].to_numpy() for x in sites])
            tn = np.column_stack([x[dkey].tasmin.loc[a:b].to_numpy() for x in sites])
            dts = pd.date_range(a, b)
            o = season_block(H, a, tx, tn, hybrids=True, from_days=from_days(tx, tn, dts.month.to_numpy(), dts.day.to_numpy()))
            collect(o, [{"route": "QDM", "baseline": variant, "product": "baseline", "model": "baseline",
                         "scenario": "historical", "period": "1985-2014", "station": n} for n in names], s)
    print(f"{region}: baselines done ({time.time() - t0:.0f} s)", flush=True)

    for product, mlist in models().items():
        for model in mlist:
            hist = {v: load_box(product, model, "historical", v, region) for v in ("tasmax", "tasmin")}
            if any(x is None for x in hist.values()):
                print(f"  {product} {model}: no historical data", flush=True)
                continue
            hcell = [{v: cell_series(hist[v], x["lat"], x["lon"]) for v in hist} for x in sites]
            for scen in SSPS:
                fut = {v: load_box(product, model, scen, v, region) for v in ("tasmax", "tasmin")}
                if any(x is None for x in fut.values()):
                    print(f"  {product} {model} {scen}: no data", flush=True)
                    continue
                fcell = [{v: cell_series(fut[v], x["lat"], x["lon"]) for v in fut} for x in sites]
                for pname, yrs in PERIODS.items():
                    if "qdm" in routes:
                        for variant, hkey, dkey in [("station-corrected", "hourly_local", "corrected_local"),
                                                    ("raw ERA5-Land", "hourly_local", "raw_local"),
                                                    ("station-corrected, UTC days", "hourly_UTC", "corrected_UTC")]:
                            series = [qdm_series(x[dkey], hc, fc, yrs) for x, hc, fc in zip(sites, hcell, fcell)]
                            idx = sites[0][dkey].index
                            for s in BASE:
                                a, b = pd.Timestamp(s - 1, 8, 1), pd.Timestamp(s, 7, 31)
                                sel = (idx >= a) & (idx <= b)
                                H = np.column_stack([x[hkey].loc[a:b + pd.Timedelta(hours=23)].to_numpy() for x in sites])
                                tx = np.column_stack([q[0][sel] for q in series])
                                tn = np.column_stack([q[1][sel] for q in series])
                                dts = idx[sel]
                                o = season_block(H, a, tx, tn, hybrids=True,
                                                 from_days=from_days(tx, tn, dts.month.to_numpy(), dts.day.to_numpy()))
                                collect(o, [{"route": "QDM", "baseline": variant, "product": product, "model": model,
                                             "scenario": scen, "period": pname, "station": n,
                                             "tmin_capped": q[2]} for n, q in zip(names, series)], s)
                    if "direct" in routes:
                        for scen_label, cells, years in [("historical", hcell, (1985, 2014)), (scen, fcell, yrs)]:
                            if scen_label == "historical" and (scen != SSPS[0] or pname != list(PERIODS)[0]):
                                continue                       # the model's historical run once per model
                            direct(product, model, scen_label, pname if scen_label != "historical" else "1985-2014",
                                   cells, years, sites, names, collect, from_days)
                print(f"  {product} {model} {scen} ({time.time() - t0:.0f} s)", flush=True)
    return pd.concat(rows, ignore_index=True)


def direct(product, model, scen, pname, cells, years, sites, names, collect, from_days):
    """Direct route: the model's own bias-adjusted daily series at the site cells, hourly rebuilt (chillR curve)."""
    lab = cells[0]["tasmax"][["year", "month", "day"]]
    season = np.where(lab.month >= 8, lab.year + 1, lab.year)
    for s in range(years[0], years[1] + 1):
        sel = (season == s).to_numpy() if hasattr(season, "to_numpy") else season == s
        if sel.sum() < 360:
            continue
        months, days = lab.month.to_numpy()[sel], lab.day.to_numpy()[sel]
        tx = np.column_stack([c["tasmax"].v.to_numpy()[sel] for c in cells])
        tn = np.column_stack([c["tasmin"].v.to_numpy()[sel] for c in cells])
        tn = np.minimum(tn, tx)
        jday = CUM[months - 1] + days
        H = np.column_stack([np.asarray(make_hourly_temps(x["cell"][0], tn[:, k], tx[:, k], jday)).ravel()
                             for k, x in enumerate(sites)])
        o = season_block(H, pd.Timestamp(s - 1, 8, 1), months=months, days=days, hybrids=True,
                         from_days=from_days(tx, tn, months, days))
        collect(o, [{"route": "direct", "baseline": "model's own series", "product": product, "model": model,
                     "scenario": scen, "period": pname, "station": n} for n in names], s)


def main(argv=None):
    warnings.simplefilter("ignore")
    ap = argparse.ArgumentParser()
    ap.add_argument("--regions", nargs="*", default=None)
    ap.add_argument("--routes", nargs="*", default=["qdm", "direct"])
    a = ap.parse_args(argv)
    check("study_region_false_spring")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    OUT.mkdir(parents=True, exist_ok=True)
    for region in a.regions or list(regions):
        df = run_region(region, regions[region], a.routes)
        df.to_pickle(OUT / f"projA_{region}.pkl")
        print(f"{region}: {len(df)} rows", flush=True)


if __name__ == "__main__":
    main()
