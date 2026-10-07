"""Day-definition stationarity check (PREREGISTRATION section 5), with the registered safeguard.

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\day_definition_stationarity.py

For each region other than the Finger Lakes (checked 2026-09-26): ERA5-Land hourly 2 m temperature, region-mean
series over the box's land cells (Minusinsk above 500 m masked), daily Tmax/Tmin built twice from the same hours,
on local-standard-time days and on UTC days. Winter (DJF) metrics are computed both ways and differenced per winter
(local minus UTC). The check: the mean difference in winters 1951-1987 against 1988-2025 (as for the Finger Lakes),
z = change / SE, SE from the two periods' interannual SDs of the difference. It fails for a metric if |z| >= 1.96.

**Safeguard (registered):** only local-minus-UTC differences and their change between the periods are computed into
the output. Period means or changes of the metrics themselves are never written or printed.
Output: docs/phase5/day_definition_stationarity.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.winter import winter_metrics
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
METRICS = ["sd_dtmin", "sd_tmin", "thaw_days", "days_tmax_gt_warm", "warm_spells", "coldest_night", "mean_tmin"]
P1, P2 = (1951, 1987), (1988, 2025)


def daily(hourly: pd.Series) -> pd.DataFrame:
    """Daily Tmax/Tmin from whole days of an hourly series (index in the day definition wanted)."""
    g = hourly.groupby(hourly.index.normalize())
    n = g.size()
    d = pd.DataFrame({"tasmax": g.max(), "tasmin": g.min()})[n == 24]
    return d.assign(year=d.index.year, month=d.index.month, day=d.index.day)


def local_minus_utc(hourly_utc: pd.Series, offset_h: int) -> pd.DataFrame:
    """Per-winter local-minus-UTC difference of each metric (no metric levels are returned)."""
    u = winter_metrics(daily(hourly_utc)).set_index("winter")[METRICS]
    loc = hourly_utc.copy()
    loc.index = loc.index + pd.Timedelta(hours=offset_h)
    l = winter_metrics(daily(loc)).set_index("winter")[METRICS]
    return (l - u).dropna()


def check(diff: pd.DataFrame) -> pd.DataFrame:
    a = diff.loc[P1[0]:P1[1]]
    b = diff.loc[P2[0]:P2[1]]
    rows = []
    for m in METRICS:
        ch = b[m].mean() - a[m].mean()
        se = float(np.sqrt(a[m].var(ddof=1) / len(a) + b[m].var(ddof=1) / len(b)))
        z = ch / se if se > 0 else np.nan
        rows.append({"metric": m, "winters_1951_1987": len(a), "winters_1988_2025": len(b),
                     "local_minus_utc_1951_1987": a[m].mean(), "local_minus_utc_1988_2025": b[m].mean(),
                     "change": ch, "se_of_change": se, "z": z,
                     "result": "constant difference" if se == 0 and ch == 0 else ("pass" if abs(z) < 1.96 else "FAIL")})
    return pd.DataFrame(rows)


def main():
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    out = []
    for region, reg in regions.items():
        if region == "finger_lakes":
            continue
        h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
        h = h.sel(valid_time=slice("1950-11-29", "2025-03-02"))
        box = masked(inside(h.to_dataset(name="t2m"), reg["box"])["t2m"], reg, region)
        s = pd.Series(box.mean(["latitude", "longitude"]).load().values - 273.15,
                      index=pd.DatetimeIndex(h.valid_time.values))
        r = check(local_minus_utc(s, reg["utc_offset_h"]))
        out.append(r.assign(region=region))
        print(f"{region}: {int((r.result == 'FAIL').sum())} of {len(r)} metrics fail", flush=True)
    res = pd.concat(out)[["region"] + list(r.columns)]
    p5 = ROOT / "docs" / "phase5"
    p5.mkdir(parents=True, exist_ok=True)
    res.to_csv(p5 / "day_definition_stationarity.csv", index=False, float_format="%.4f")
    print(res[["region", "metric", "change", "z", "result"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
