"""Phase 3 data plan: download sizes and request counts per region and source.

    .venv\\Scripts\\python scripts\\estimate_data_sizes.py            # prints tables, writes docs/phase3/size_estimates.csv

Inputs: configs/regions.yaml (boxes). Byte-per-value figures are MEASURED where possible (2026-09-24):
  NEX-GDDP-CMIP6 via NASA NCSS subset: 1 year, 5x7 cells -> 71,657 B  => 5.6 B/value incl. file overhead
  ISIMIP3b cutout_bbox: 2192 days x 2x3 cells -> 4,397,718 B => ~2.0 kB per day (per-day chunking) + 4 B/value
and ASSUMED otherwise (CDS output cannot be measured without the PI's account):
  ERA5-Land NetCDF: 4 B/value (float32, uncompressed: an upper bound); GRIB: 2 B/value (16-bit packing).
CDS request limits (from the public costing endpoint, 2026-09-24):
  daily statistics: cost = days x variables, limit 400  -> 1 variable-statistic x 1 year per request
  hourly: cost = hours x variables (x2 for NetCDF), limit 12000 -> 4 variables x 2 months (NetCDF) or 4 months (GRIB)
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
HIST = (1950, 2025)                      # ERA5-Land complete years
GCM_HIST, FUT = (1985, 2014), (2041, 2100)
SSPS = 2
MB = 1e6
DAILY_CORE = ["t2m daily_maximum", "t2m daily_minimum", "snow_depth daily_mean",
              "soil_temperature_level_1 daily_mean", "soil_temperature_level_2 daily_mean",
              # added by the PI 2026-09-26: soil daily minima and the 28-100 cm layer
              "soil_temperature_level_3 daily_mean", "soil_temperature_level_1 daily_minimum",
              "soil_temperature_level_2 daily_minimum", "soil_temperature_level_3 daily_minimum"]
DAILY_OPTIONAL: list[str] = []
TS_VARS = 5                              # time-series route: t2m, snow_depth, soil L1-L3 (hourly)
TS_LIMIT = 500                           # cost = variables x grid points (CDS costing, 2026-09-26)
TS_HOURS = (date(2026, 9, 1) - date(1950, 1, 1)).days * 24   # record length returned (1950-present)
HOURLY_VARS = 4                          # t2m, snow_depth, soil L1, soil L2


def ndays(y0, y1):
    return (date(y1, 12, 31) - date(y0, 1, 1)).days + 1


def n_points(lo, hi, step, offset=0.0):
    """Grid points x = offset + k*step inside [lo, hi]."""
    k0 = np.ceil((lo - offset) / step - 1e-9)
    k1 = np.floor((hi - offset) / step + 1e-9)
    return int(max(0, k1 - k0 + 1))


def cells(box, step, offset=0.0):
    n, w, s, e = box
    return n_points(s, n, step, offset) * n_points(w, e, step, offset)


def ts_points(box):
    """Grid points the time-series product charges for: half-open box at 0.1 deg (1 x 1 deg -> 100)."""
    n, w, s, e = box
    return int(round((n - s) / 0.1)) * int(round((e - w) / 0.1))


def estimate(box, n_models=5):
    c01, c025, c05 = cells(box, 0.1), cells(box, 0.25, 0.125), cells(box, 0.5, 0.25)
    pts = ts_points(box)
    d_hist, years = ndays(*HIST), HIST[1] - HIST[0] + 1
    d_gcm = ndays(*GCM_HIST) + SSPS * ndays(*FUT)
    files_gcm_years = (GCM_HIST[1] - GCM_HIST[0] + 1) + SSPS * (FUT[1] - FUT[0] + 1)
    return {
        "era5l_cells": c01,
        "era5l_daily_core_MB": d_hist * c01 * len(DAILY_CORE) * 4 / MB,
        "era5l_daily_core_requests": years * len(DAILY_CORE),
        "era5l_timeseries_points": pts,
        "era5l_timeseries_5var_MB": TS_HOURS * pts * TS_VARS * 4 / MB,
        "era5l_timeseries_t2m_only_MB": TS_HOURS * pts * 4 / MB,
        "era5l_timeseries_requests": int(np.ceil(pts * TS_VARS / TS_LIMIT)),
        "era5l_daily_optional_MB": d_hist * c01 * len(DAILY_OPTIONAL) * 4 / MB,
        "era5l_hourly_netcdf_MB": d_hist * 24 * c01 * HOURLY_VARS * 4 / MB,
        "era5l_hourly_netcdf_requests": years * 6,
        "era5l_hourly_grib_MB": d_hist * 24 * c01 * HOURLY_VARS * 2 / MB,
        "era5l_hourly_grib_requests": years * 3,
        "nex_cells": c025,
        "nex_tasmax_tasmin_MB": d_gcm * c025 * 2 * n_models * 5.6 / MB,
        "nex_requests": files_gcm_years * 2 * n_models,
        "isimip_cells": c05,
        "isimip_tasmax_tasmin_MB": (d_gcm * 2000 + d_gcm * c05 * 4) * 2 * n_models / MB,
        "isimip_extra_tas_pr_prsn_MB": (d_gcm * 2000 + d_gcm * c05 * 4) * 3 * n_models / MB,
    }


def main():
    regions = yaml.safe_load(open(ROOT / "configs" / "regions.yaml", encoding="utf-8"))["regions"]
    df = pd.DataFrame({k: estimate(v["box"]) for k, v in regions.items()}).T
    df.loc["TOTAL"] = df.sum()
    out = ROOT / "docs" / "phase3"; out.mkdir(parents=True, exist_ok=True)
    df.round(1).to_csv(out / "size_estimates.csv", index_label="region")
    pd.set_option("display.width", 250)
    print(df.round(1).T.to_string())
    print(f"\nERA5-Land period {HIST[0]}-{HIST[1]}: {ndays(*HIST)} days; GCM days per model-variable "
          f"(hist {GCM_HIST} + {SSPS} SSPs x {FUT}): {ndays(*GCM_HIST) + SSPS * ndays(*FUT)}")


if __name__ == "__main__":
    main()
