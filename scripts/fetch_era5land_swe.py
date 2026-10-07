"""ERA5-Land snow water equivalent, 1984-2014, six regions: the reference for screening Rule B and the S1 snow
adjustment (DATA_PLAN 4b). The hourly time-series product on disk has snow depth only.

The CDS daily-statistics product was tried first (2026-10-07/08): one job per region-year, 22 min for the one that
ran and over an hour in the queue for the rest, i.e. about three days for 186 jobs; it was stopped. This script uses
the hourly product (reanalysis-era5-land) at 00, 06, 12 and 18 UTC (the CDS limit of 12,000 items per request allows
4 years of 4 times a day per request); the Rule B loader averages the four values per UTC day. Interpretation
(logged): for a slowly varying state variable like SWE, the 4-time mean stands in for the 24-hour daily mean.

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\fetch_era5land_swe.py --workers 4

Output: data/raw/era5land_swe/<region>/swe6h_<y0>_<y1>.nc, logged in the manifest.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import time
from pathlib import Path

from coldvine.config import load_config
from coldvine.fetch import fetch_cds

ROOT = Path(__file__).resolve().parents[1]
CHUNKS = [(1984, 1987), (1988, 1991), (1992, 1995), (1996, 1999), (2000, 2003), (2004, 2007), (2008, 2011), (2012, 2014)]


def request(y0: int, y1: int, box) -> dict:
    return {"variable": ["snow_depth_water_equivalent"], "year": [str(y) for y in range(y0, y1 + 1)],
            "month": [f"{m:02d}" for m in range(1, 13)], "day": [f"{d:02d}" for d in range(1, 32)],
            "time": ["00:00", "06:00", "12:00", "18:00"], "area": list(box), "data_format": "netcdf",
            "download_format": "unarchived"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    out = ROOT / "data" / "raw" / "era5land_swe"
    manifest = out / "manifest.csv"
    jobs = [(r, c) for r in regions for c in CHUNKS]
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(fetch_cds, "reanalysis-era5-land", request(*c, regions[r]["box"]),
                          out / r / f"swe6h_{c[0]}_{c[1]}.nc", manifest): (r, c) for r, c in jobs}
        for i, f in enumerate(cf.as_completed(futs), 1):
            r, c = futs[f]
            p = f.result()
            print(f"{time.time() - t0:7.0f}s [{i}/{len(jobs)}] {r} {c}: {p.stat().st_size / 1e6:.1f} MB", flush=True)


if __name__ == "__main__":
    main()
