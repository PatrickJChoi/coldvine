"""ERA5-Land daily-mean snow water equivalent, 1984-2014, six regions, UTC days: the reference for screening Rule B
and for the S1 snow adjustment (DATA_PLAN 4b: "Reference: ERA5-Land snow water equivalent"). The hourly time-series
product on disk has snow depth only, so SWE comes from the CDS daily-statistics product (one request per year).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\fetch_era5land_swe.py --workers 4

Output: data/raw/era5land_swe/<region>/swe_<year>.nc (zip or NetCDF as delivered), logged in the manifest.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import time
from pathlib import Path

from coldvine.config import load_config
from coldvine.fetch import cds_daily_request, fetch_cds

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(1984, 2015)                     # historical only


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    out = ROOT / "data" / "raw" / "era5land_swe"
    manifest = out / "manifest.csv"
    jobs = [(r, y) for r in regions for y in YEARS]
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(fetch_cds, "derived-era5-land-daily-statistics",
                          cds_daily_request("snow_depth_water_equivalent", "daily_mean", y, regions[r]["box"], 0),
                          out / r / f"swe_{y}.nc", manifest): (r, y) for r, y in jobs}
        for i, f in enumerate(cf.as_completed(futs), 1):
            r, y = futs[f]
            p = f.result()
            print(f"{time.time() - t0:7.0f}s [{i}/{len(jobs)}] {r} {y}: {p.stat().st_size / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
