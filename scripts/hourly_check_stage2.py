"""Pre-registered hourly-rebuild check, stage 2 (PREREGISTRATION section 5b; amendment 1, section 10).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\hourly_check_stage2.py

Same series as stage 1: every region, every anchor-station cell (nearest ERA5-Land land cell) and the region-mean
series (land cells; Minusinsk above 500 m masked), seasons 1985-2014. For each series, NYUS.1 (LT50; Concord,
Cabernet Sauvignon, Riesling) is run twice with the registered inputs (amendment 1, section 3: season 1 August -
31 July, CH = -n on 1 August, chill portions accumulated hourly from 1 August, daily MaxC and MinC):
  actual  - from the actual ERA5-Land hourly values;
  rebuilt - from hourly values rebuilt from the daily ERA5-Land minimum and maximum with chillR's idealized curve
            (coldvine.hourly.make_hourly_temps), i.e. the direct route.
False-spring events follow amendment 1, section 4 (coldvine.falsespring.season_events; LT50, budbreak thresholds,
green-tissue cap), with the series' daily Tmin.
Reported per region, series and cultivar (rebuilt minus actual): RMSE and bias of predicted hardiness over all
season days; the difference in false-spring frequency (share of seasons with >= 1 event); the mean and largest
absolute difference in deacclimation-onset date (days). Only differences are written, not false-spring levels.
Criterion (registered): hardiness RMSE <= 1.0 degC and |difference in false-spring frequency| <= 0.05, in every
region and cultivar. Here a region and cultivar pass only if every series in the region passes.
Outputs: docs/phase5/hourly_check_stage2.csv (per series) and hourly_check_stage2_summary.csv (per region).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.falsespring import BUDBREAK_CH, season_events
from coldvine.firewall import check
from coldvine.hardiness import NYUS1, daily_inputs, nyus1_season
from coldvine.hourly import make_hourly_temps
from coldvine.stations import nearest_land_cell
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
SEASONS = range(1985, 2015)
CULTIVARS = ["Concord", "Cabernet Sauvignon", "Riesling"]
RMSE_MAX, DFSF_MAX = 1.0, 0.05


def rebuild(hourly: pd.Series, lat: float) -> pd.Series:
    """Hourly values rebuilt from each day's minimum and maximum (whole days, local time)."""
    H = hourly.to_numpy().reshape(-1, 24)
    days = pd.DatetimeIndex(hourly.index[::24])
    R = make_hourly_temps(lat, H.min(axis=1), H.max(axis=1), days.dayofyear.to_numpy())
    return pd.Series(np.asarray(R).ravel(), index=hourly.index)


def compare_series(hourly: pd.Series, lat: float, seasons=SEASONS, cultivars=CULTIVARS) -> list[dict]:
    """Stage-2 differences (rebuilt minus actual) for one hourly series covering whole seasons 1 Aug - 31 Jul."""
    d_act = daily_inputs(hourly)
    d_reb = daily_inputs(rebuild(hourly, lat))
    out = []
    for cv in cultivars:
        p = NYUS1[(cv, 50)]
        err, fs_a, fs_r, don = [], [], [], []
        for s in seasons:
            a = d_act.loc[pd.Timestamp(s - 1, 8, 1):pd.Timestamp(s, 7, 31)]
            r = d_reb.loc[a.index.min():a.index.max()]
            if len(a) != (pd.Timestamp(s, 7, 31) - pd.Timestamp(s - 1, 8, 1)).days + 1 or a.isna().any().any():
                continue
            ch_a = nyus1_season(a.MaxC.to_numpy(), a.MinC.to_numpy(), a.Portions.to_numpy(), p)
            ch_r = nyus1_season(r.MaxC.to_numpy(), r.MinC.to_numpy(), r.Portions.to_numpy(), p)
            ea = season_events(a.MinC.to_numpy(), ch_a, ch_a, 50, BUDBREAK_CH[cv])
            er = season_events(a.MinC.to_numpy(), ch_r, ch_r, 50, BUDBREAK_CH[cv])
            err.append(ch_r - ch_a)
            fs_a.append(bool(ea["false_spring"]))
            fs_r.append(bool(er["false_spring"]))
            don.append(int(er["onset"]) - int(ea["onset"]))
        if not err:
            continue
        e = np.concatenate(err)
        out.append({"cultivar": cv, "seasons": len(err), "rmse_hardiness": float(np.sqrt((e ** 2).mean())),
                    "bias_hardiness": float(e.mean()), "d_fsf": float(np.mean(fs_r) - np.mean(fs_a)),
                    "seasons_fs_differ": int(np.sum(np.array(fs_r) != np.array(fs_a))),
                    "d_onset_mean_days": float(np.mean(don)), "d_onset_max_abs_days": int(np.max(np.abs(don)))})
    return out


def load_series(region: str, reg: dict, anchors: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Hourly 2 m temperature (degC, local standard time), 1 Aug 1984 - 31 Jul 2014, anchor cells and region mean."""
    h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
    h = h.sel(valid_time=slice("1984-07-30", "2014-08-02"))
    cols, lats = {}, {}
    for _, a in anchors.iterrows():
        clat, clon = nearest_land_cell(h.isel(valid_time=0), a.lat, a.lon)
        cols[f"anchor {a['name']}"] = h.sel(latitude=clat, longitude=clon).load().values - 273.15
        lats[f"anchor {a['name']}"] = clat
    box = masked(inside(h.to_dataset(name="t2m"), reg["box"])["t2m"], reg, region)
    cols["region mean"] = box.mean(["latitude", "longitude"]).load().values - 273.15
    lats["region mean"] = float(box.latitude.mean())
    idx = pd.DatetimeIndex(h.valid_time.values) + pd.Timedelta(hours=reg["utc_offset_h"])
    df = pd.DataFrame(cols, index=idx).loc["1984-08-01 00:00":"2014-07-31 23:00"]
    return df, lats


def main():
    check("study_region_false_spring")          # historical ERA5-Land; allowed once the amendment is registered
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    st = pd.read_fwf(ROOT / "data/raw/ghcnd/ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30)], names=["id", "lat", "lon"])
    elig = pd.read_csv(ROOT / "docs/phase3/station_anchor_eligibility.csv").merge(st, on="id")
    rows = []
    for region, reg in regions.items():
        df, lats = load_series(region, reg, elig[(elig.region == region) & elig.anchor])
        if len(df) % 24:
            raise ValueError(f"{region}: series is not whole days")
        for col in df.columns:
            for r in compare_series(df[col], lats[col]):
                rows.append({"region": region, "series": col, **r})
        print(f"{region}: {len(df.columns)} series", flush=True)
    out = pd.DataFrame(rows)
    out["pass"] = (out.rmse_hardiness <= RMSE_MAX) & (out.d_fsf.abs() <= DFSF_MAX)
    p5 = ROOT / "docs" / "phase5"
    p5.mkdir(parents=True, exist_ok=True)
    out.to_csv(p5 / "hourly_check_stage2.csv", index=False, float_format="%.4f")
    summ = out.groupby(["region", "cultivar"]).agg(
        series=("series", "nunique"), seasons=("seasons", "min"), rmse_max=("rmse_hardiness", "max"),
        rmse_median=("rmse_hardiness", "median"), bias_median=("bias_hardiness", "median"),
        d_fsf_max_abs=("d_fsf", lambda x: x.abs().max()), d_onset_max_abs_days=("d_onset_max_abs_days", "max"),
        series_failing=("pass", lambda x: int((~x).sum())), passes=("pass", "all")).round(3)
    summ.to_csv(p5 / "hourly_check_stage2_summary.csv")
    pd.set_option("display.width", 250)
    print(summ.to_string())
    print("criterion met in every region and cultivar:", bool(summ.passes.all()))


if __name__ == "__main__":
    main()
