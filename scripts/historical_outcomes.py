"""Historical false-spring outcomes for H-A1, H-A4a and their pre-specified sensitivities (four cold regions).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\historical_outcomes.py [--level area|site|both]

Per season 1951-2025 (1 August - 31 July; amendment 1, section 3) and per series:
- area level: every ERA5-Land land cell in the region's box (Minusinsk: all cells, with flags for the 400/500/600 m
  elevation masks; the 500 m mask is primary);
- site level: every anchor station (PREREGISTRATION section 4), station-corrected (coldvine.stationcorr; hourly
  traces rescaled to the corrected Tmin/Tmax for chill, section 5b), and raw ERA5-Land at the same cell (sensitivity).
Day definitions: local standard time (primary) and UTC days (sensitivity, section 9).
Computed per series and season: WVI (DJF SD of day-to-day Tmin changes; and 1 Nov-30 Apr), MDST (mean of daily
(Tmax+Tmin)/2, 1 Nov-30 Apr), and for each run the false-spring indicator, number of events, midwinter-kill
indicator and onset day (coldvine.falsespring.season_events):
  NYUS.1 Concord, Cabernet Sauvignon, Riesling at LT50 (primary), LT10 and LT90 (sensitivity, damage level);
  WAUS.2 Concord and Sunbelt (registered theta; Ferguson et al. 2014 budbreak rule, sensitivity).
Outputs (intermediate, not committed): outputs/phase6/outcomes_<level>.pkl
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.chill import dynamic_model
from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.falsespring import BUDBREAK_CH, WAUS2_BUDBREAK_HC, season_events
from coldvine.firewall import check
from coldvine.hardiness import NYUS1, WAUS2, nyus1_season, waus2_season
from coldvine.hourly import rescale_hourly
from coldvine.stationcorr import correct_daily, fit_qm, windowed_by_decade
from coldvine.stations import nearest_land_cell, read_ghcnd_csv, station_daily
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
COLD = ["finger_lakes", "mountain_grove", "minusinsk", "primorsky"]
SEASONS = range(1951, 2026)
NYUS_CV = ["Concord", "Cabernet Sauvignon", "Riesling"]
OUT = ROOT / "outputs" / "phase6"


HYBRIDS = ["Brianna", "Frontenac", "La Crescent", "Marquette", "Petite Pearl"]


def season_block(H: np.ndarray, start: pd.Timestamp, tmax=None, tmin=None, months=None, days=None,
                 hybrids: bool = False, from_days: dict | None = None) -> dict:
    """Outcomes for one season. H: hourly (hours x n) from 1 Aug 00:00 in the chosen day definition. If tmax/tmin
    (days x n) are given, each day's hourly trace is rescaled to them first (station-corrected series).
    months/days: calendar labels of the season's days (model calendars, e.g. 360-day); default: real dates from start.
    hybrids: also the WAUS.2 refit hybrids (no budbreak rule; dormant-bud false springs, a lower bound).
    from_days: {name: day index or array (n,)}: NYUS.1 LT50 false springs counted only from that day (Minusinsk
    uncovering dates), as fsu|<name>|<run>."""
    nd = H.shape[0] // 24
    D = H.reshape(nd, 24, -1)
    if tmax is not None:
        D = rescale_hourly(D, tmin, tmax)
        H = D.reshape(nd * 24, -1)
    mx, mn = D.max(axis=1), D.min(axis=1)
    tmean = (mx + mn) / 2
    P = dynamic_model(H).reshape(nd, 24, -1).mean(axis=1)
    if months is None:
        dates = pd.date_range(start, periods=nd, freq="D")
        months, days = dates.month.to_numpy(), dates.day.to_numpy()
    months, days = np.asarray(months), np.asarray(days)
    djf = np.flatnonzero(np.isin(months, [12, 1, 2]))
    na = np.flatnonzero(np.isin(months, [11, 12, 1, 2, 3, 4]))
    out = {"wvi": np.diff(mn[djf], axis=0).std(axis=0, ddof=1),
           "wvi_novapr": np.diff(mn[na], axis=0).std(axis=0, ddof=1),
           "mdst": tmean[na].mean(axis=0),
           "thaw_days": (mx[djf] > 0).sum(axis=0)}
    for cv in NYUS_CV:
        ch = {lvl: nyus1_season(mx, mn, P, NYUS1[(cv, lvl)]) for lvl in (50, 10, 90)}
        for lvl in (50, 10, 90):
            e = season_events(mn, ch[50], ch[lvl], lvl, BUDBREAK_CH[cv])
            k = f"NYUS.1 {cv} LT{lvl}"
            out[f"fs|{k}"], out[f"ev|{k}"] = e["false_spring"], e["events"]
            out[f"mk|{k}"], out[f"onset|{k}"] = e["midwinter_kill"], e["onset"]
        for name, fd in (from_days or {}).items():
            e = season_events(mn, ch[50], ch[50], 50, BUDBREAK_CH[cv], from_day=fd)
            out[f"fsu|{name}|NYUS.1 {cv} LT50"] = e["false_spring"]
    for cv in ["Concord", "Sunbelt"] + (HYBRIDS if hybrids else []):
        ch = waus2_season(tmean, WAUS2[cv])
        e = season_events(mn, ch, ch, 50, WAUS2_BUDBREAK_HC.get(cv) if cv in ("Concord", "Sunbelt") else None)
        k = f"WAUS.2 {cv} LT50"
        out[f"fs|{k}"], out[f"ev|{k}"] = e["false_spring"], e["events"]
        out[f"mk|{k}"], out[f"onset|{k}"] = e["midwinter_kill"], e["onset"]
    return out


def seasons_of(index: pd.DatetimeIndex, data: np.ndarray, daily_override=None):
    """Yield (season, hourly block, start, overrides) for every complete season of an hourly series."""
    for s in SEASONS:
        a, b = pd.Timestamp(s - 1, 8, 1), pd.Timestamp(s, 8, 1)
        i0, i1 = index.searchsorted(a), index.searchsorted(b)
        nd = (b - a).days
        if i1 - i0 != nd * 24 or index[i0] != a:
            continue
        ov = None
        if daily_override is not None:
            o = daily_override.loc[a:b - pd.Timedelta(days=1)]
            if len(o) != nd or o.isna().any().any():
                continue
            ov = (o.tasmax.to_numpy()[:, None], o.tasmin.to_numpy()[:, None])
        yield s, data[i0:i1], a, ov


def rows(region, ids: pd.DataFrame, s, o: dict, extra: dict) -> pd.DataFrame:
    df = ids.copy()
    for k, v in o.items():
        df[k] = np.asarray(v).ravel()
    return df.assign(region=region, season=s, **extra)


def area(regions: dict) -> pd.DataFrame:
    out = []
    for region in COLD:
        reg = regions[region]
        t0 = time.time()
        h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
        h = h.sel(valid_time=slice("1950-07-30", "2025-08-02"))
        box = inside(h.to_dataset(name="t2m"), reg["box"])["t2m"]
        first = box.isel(valid_time=0).load()
        flags = {}
        for mm in (400, 500, 600):
            flags[f"mask{mm}"] = (masked(first, {**reg, "max_elevation_m": mm}, region).notnull().values
                                  if reg.get("max_elevation_m") else np.ones(first.shape, bool))
        land = first.notnull().values
        lat, lon = np.meshgrid(first.latitude.values, first.longitude.values, indexing="ij")
        ids = pd.DataFrame({"lat": lat[land], "lon": lon[land], **{k: v[land] for k, v in flags.items()}})
        X = box.values.reshape(box.shape[0], -1)[:, land.ravel()].astype("float64") - 273.15
        utc = pd.DatetimeIndex(box.valid_time.values)
        print(f"{region}: {land.sum()} land cells loaded in {time.time() - t0:.0f} s", flush=True)
        for dd, off in [("local", reg["utc_offset_h"]), ("UTC", 0)]:
            idx = utc + pd.Timedelta(hours=off)
            for s, H, a, _ in seasons_of(idx, X):
                out.append(rows(region, ids, s, season_block(H, a), {"daydef": dd, "series": "ERA5-Land cell"}))
            print(f"  {dd} days done ({time.time() - t0:.0f} s)", flush=True)
    return pd.concat(out, ignore_index=True)


def site(regions: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    st = pd.read_fwf(ROOT / "data/raw/ghcnd/ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30)], names=["id", "lat", "lon"])
    elig = pd.read_csv(ROOT / "docs/phase3/station_anchor_eligibility.csv").merge(st, on="id")
    out, info = [], []
    for region in COLD:
        reg = regions[region]
        off = reg["utc_offset_h"]
        win = pd.read_csv(ROOT / f"docs/phase3/stations_{region}_windows.csv")
        h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
        h = h.sel(valid_time=slice("1950-07-30", "2025-08-02"))
        for _, a in elig[(elig.region == region) & elig.anchor].iterrows():
            t0 = time.time()
            clat, clon = nearest_land_cell(h.isel(valid_time=0), a.lat, a.lon)
            s_utc = pd.Series(h.sel(latitude=clat, longitude=clon).load().values - 273.15,
                              index=pd.DatetimeIndex(h.valid_time.values))
            rh = {tuple(int(y) for y in r.decade.split("-")): int(r.reading_hour_tmax)
                  for r in win[win.id == a.id].itertuples()}
            sd = station_daily(read_ghcnd_csv(ROOT / f"data/raw/ghcnd/by_station/{a.id}.csv.gz"))
            qmx = fit_qm(windowed_by_decade(s_utc, off, rh, "max"), sd.tasmax)
            qmn = fit_qm(windowed_by_decade(s_utc, off, rh, "min"), sd.tasmin)
            ids = pd.DataFrame({"station": [a["name"]], "id": [a.id], "lat": [clat], "lon": [clon]})
            for dd, o in [("local", off), ("UTC", 0)]:
                hs = s_utc.copy()
                hs.index = hs.index + pd.Timedelta(hours=o)
                g = hs.groupby(hs.index.normalize())
                daily = pd.DataFrame({"tasmax": g.max(), "tasmin": g.min()})[g.count() == 24]
                corr, capped = correct_daily(daily, qmx, qmn)
                info.append({"region": region, "station": a["name"], "daydef": dd, "cell_lat": clat, "cell_lon": clon,
                             "reading_hours": str(rh), "tmin_capped_days": capped})
                X = hs.to_numpy()[:, None]
                for s, H, st0, ov in seasons_of(hs.index, X, corr):
                    out.append(rows(region, ids, s, season_block(H, st0, ov[0], ov[1]),
                                    {"daydef": dd, "series": "station-corrected"}))
                    if dd == "local":
                        out.append(rows(region, ids, s, season_block(H, st0),
                                        {"daydef": dd, "series": "raw ERA5-Land at anchor cell"}))
            print(f"{region} {a['name']}: {time.time() - t0:.0f} s", flush=True)
    return pd.concat(out, ignore_index=True), pd.DataFrame(info)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", choices=["area", "site", "both"], default="both")
    a = ap.parse_args(argv)
    check("study_region_false_spring")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    OUT.mkdir(parents=True, exist_ok=True)
    if a.level in ("site", "both"):
        s, info = site(regions)
        s.to_pickle(OUT / "outcomes_site.pkl")
        (ROOT / "docs" / "phase6").mkdir(parents=True, exist_ok=True)
        info.to_csv(ROOT / "docs" / "phase6" / "site_series_info.csv", index=False)
    if a.level in ("area", "both"):
        area(regions).to_pickle(OUT / "outcomes_area.pkl")


if __name__ == "__main__":
    main()
