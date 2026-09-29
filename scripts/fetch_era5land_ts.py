"""Download ERA5-Land hourly time series for a region, tile by tile (CDS reanalysis-era5-land-timeseries).

    $env:PYTHONPATH="src"
    .venv\\Scripts\\python scripts\\fetch_era5land_ts.py --region finger_lakes --vars 2m_temperature
    .venv\\Scripts\\python scripts\\fetch_era5land_ts.py --region minusinsk --vars 2m_temperature snow_depth \\
        soil_temperature_level_1 soil_temperature_level_2 soil_temperature_level_3

One request per tile (<= 1 x 1 deg, see coldvine.fetch.tiles) with all requested variables, whole period.
Tiles are requested concurrently (the time-series product ran alongside other jobs in tests); finished
tiles are skipped on rerun. Output: data/raw/era5land_ts/<region>/tile<i>_<vars>.zip (a zip holding one
NetCDF), logged in data/raw/era5land_ts/manifest.csv.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import time
from pathlib import Path

from coldvine.config import load_config
from coldvine.fetch import cds_timeseries_request, fetch_cds, tiles

ROOT = Path(__file__).resolve().parents[1]
ABBREV = {"2m_temperature": "t2m", "snow_depth": "sde", "soil_temperature_level_1": "stl1",
          "soil_temperature_level_2": "stl2", "soil_temperature_level_3": "stl3"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", required=True)
    ap.add_argument("--vars", nargs="+", required=True)
    ap.add_argument("--start", default="1950-01-02")
    ap.add_argument("--end", default="2026-09-21")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    box = load_config(ROOT / "configs" / "regions.yaml", "regions")[a.region]["box"]
    out = ROOT / "data" / "raw" / "era5land_ts" / a.region
    manifest = ROOT / "data" / "raw" / "era5land_ts" / "manifest.csv"
    tag = "_".join(ABBREV.get(v, v) for v in a.vars)
    jobs = {i: (t, out / f"tile{i}_{tag}_{a.start[:4]}_{a.end[:4]}.zip") for i, t in enumerate(tiles(box))}
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(fetch_cds, "reanalysis-era5-land-timeseries",
                          cds_timeseries_request(a.vars, t, a.start, a.end), dest, manifest): i
                for i, (t, dest) in jobs.items()}
        for f in cf.as_completed(futs):
            i = futs[f]
            p = f.result()
            print(f"{time.time() - t0:7.0f}s  tile {i} {jobs[i][0]} -> {p.name} ({p.stat().st_size / 1e6:.1f} MB)",
                  flush=True)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
