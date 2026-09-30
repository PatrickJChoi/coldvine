"""Pre-registered hourly-rebuild check, stage 1 (PREREGISTRATION section 5b).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\hourly_check_stage1.py

For every region, dormant season 1985-2014 (1 August to 31 May, local standard time), each anchor-station cell
(nearest ERA5-Land land cell) and the region-mean series (land cells; Minusinsk above 500 m masked):
hourly values are rebuilt from the daily ERA5-Land minimum and maximum with chillR's idealized curve
(coldvine.hourly.make_hourly_temps) and compared with the actual ERA5-Land hourly values. Reported: hourly RMSE
and bias (rebuilt minus actual), and the error in chill portions (Dynamic model) at 31 May and over the season.

Stage 1 only: no hardiness model is run and no false-spring outcome is computed (firewall, section 3).
Outputs: docs/phase4/hourly_check_stage1.csv (per series and season) and hourly_check_stage1_summary.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.chill import dynamic_model
from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.hourly import make_hourly_temps
from coldvine.stations import nearest_land_cell
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
SEASONS = range(1985, 2015)


def load_series(region: str, reg: dict, anchors: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Hourly 2 m temperature (degC, local standard time) for the anchor cells and the region mean."""
    h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
    h = h.sel(valid_time=slice("1984-07-30", "2014-06-02"))
    cols, lats = {}, {}
    for _, a in anchors.iterrows():
        clat, clon = nearest_land_cell(h.isel(valid_time=0), a.lat, a.lon)
        cols[f"anchor {a['name']}"] = h.sel(latitude=clat, longitude=clon).load().values - 273.15
        lats[f"anchor {a['name']}"] = clat
    box = masked(inside(h.to_dataset(name="t2m"), reg["box"])["t2m"], reg, region)
    cols["region mean"] = box.mean(["latitude", "longitude"]).load().values - 273.15
    lats["region mean"] = float(box.latitude.mean())
    idx = pd.DatetimeIndex(h.valid_time.values) + pd.Timedelta(hours=reg["utc_offset_h"])
    return pd.DataFrame(cols, index=idx), lats


def main():
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    st = pd.read_fwf(ROOT / "data/raw/ghcnd/ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30)], names=["id", "lat", "lon"])
    elig = pd.read_csv(ROOT / "docs/phase3/station_anchor_eligibility.csv").merge(st, on="id")
    rows = []
    for region, reg in regions.items():
        anchors = elig[(elig.region == region) & elig.anchor]
        df, lats = load_series(region, reg, anchors)
        for s in SEASONS:
            w = df.loc[f"{s - 1}-08-01 00:00":f"{s}-05-31 23:00"]
            if len(w) % 24 or w.isna().any().any():
                continue
            days = pd.DatetimeIndex(w.index[::24])
            jday = days.dayofyear.to_numpy()
            for col in w.columns:
                H = w[col].to_numpy().reshape(-1, 24)
                R = make_hourly_temps(lats[col], H.min(axis=1), H.max(axis=1), jday)
                cp_h, cp_r = dynamic_model(H.ravel()), dynamic_model(R.ravel())
                rows.append({"region": region, "series": col, "season": s,
                             "rmse_hourly": float(np.sqrt(((R - H) ** 2).mean())), "bias_hourly": float((R - H).mean()),
                             "cp_actual_31may": float(cp_h[-1]), "cp_rebuilt_31may": float(cp_r[-1]),
                             "cp_error_31may": float(cp_r[-1] - cp_h[-1]),
                             "cp_max_abs_error_season": float(np.abs(cp_r - cp_h).max())})
        print(f"{region}: {len(anchors)} anchor cells + region mean", flush=True)
    out = pd.DataFrame(rows)
    p4 = ROOT / "docs" / "phase4"
    out.to_csv(p4 / "hourly_check_stage1.csv", index=False, float_format="%.4f")
    out["kind"] = np.where(out.series == "region mean", "region mean", "anchor cells")
    out["cp_error_pct"] = 100 * out.cp_error_31may / out.cp_actual_31may
    summ = out.groupby(["region", "kind"]).agg(
        seasons=("season", "nunique"), series=("series", "nunique"),
        rmse_hourly_median=("rmse_hourly", "median"), rmse_hourly_max=("rmse_hourly", "max"),
        bias_hourly_median=("bias_hourly", "median"),
        cp_actual_median=("cp_actual_31may", "median"), cp_error_median=("cp_error_31may", "median"),
        cp_error_pct_median=("cp_error_pct", "median"), cp_error_pct_min=("cp_error_pct", "min"), cp_error_pct_max=("cp_error_pct", "max"),
        cp_max_abs_error_season_max=("cp_max_abs_error_season", "max")).round(3)
    summ.to_csv(p4 / "hourly_check_stage1_summary.csv")
    pd.set_option("display.width", 250)
    print(summ.to_string())


if __name__ == "__main__":
    main()
