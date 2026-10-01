"""Download ERA5-Land hourly 2 m temperature at the observed-LT50 sites (amendment 1, section 9; approved 2026-09-30).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\fetch_validation_weather.py [--dry-run]

Sites: every coordinate of the NYUS.2.3 LT50 table with a study cultivar (Concord, Cabernet Sauvignon, Riesling and
the five hybrids), grouped as in coldvine.lt50.region ("other" sites one by one). Each group gets one box around
its sites' nearest grid points plus one cell on each side (so that the nearest land cell can be chosen later),
split into tiles of at most 1 x 1 degree. Period: 1 August 2005 (chill accumulates from 1 August of the first
season) to 31 July 2026. Calibration sites are included, so the same files serve every set in
docs/phase4/lt50_validation_sets.csv. Only the weather is downloaded here; no model is run.
Output: data/raw/era5land_ts/validation/<group>/tile<i>_t2m_2005_2026.zip, logged in data/raw/era5land_ts/manifest.csv.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import re
import time
from pathlib import Path

from coldvine.fetch import cds_timeseries_request, fetch_cds, grid_box, tiles
from coldvine.lt50 import read_nyus23

ROOT = Path(__file__).resolve().parents[1]
LT50 = ROOT / "data/raw/external/NYUS.2/Training and feature importance quantification/All_training_data_NYUS_2_3_LT50.csv"
CULTIVARS = ["Concord", "Cabernet Sauvignon", "Riesling", "Brianna", "Frontenac", "La Crescent", "Marquette", "Petite Pearl"]
START, END = "2005-08-01", "2026-07-31"
MAX_GROUP_POINTS = 120


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def site_groups() -> dict[str, list[float]]:
    """{group name: box} for all study-cultivar sites: one box per region group unless it would hold more than
    MAX_GROUP_POINTS grid points (sites far apart), then one box per site (sites sharing a nearest grid point
    share the box)."""
    d = read_nyus23(LT50)
    sites = d[d.Cultivar.isin(CULTIVARS)][["lat", "lon", "region"]].drop_duplicates()
    groups = {}
    for reg, g in sites.groupby("region"):
        box = grid_box(g.lat, g.lon)
        n, w, s, e = box
        if reg != "other" and round((n - s) * 10) * round((e - w) * 10) <= MAX_GROUP_POINTS:
            groups[slug(reg)] = box
            continue
        for _, r in g.iterrows():
            b = grid_box([r.lat], [r.lon])
            groups.setdefault(f"{slug(reg)}_{b[2] + 0.15:.1f}_{b[1] + 0.15:.1f}".replace("-", "m"), b)
    return groups


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    base = ROOT / "data" / "raw" / "era5land_ts" / "validation"
    manifest = ROOT / "data" / "raw" / "era5land_ts" / "manifest.csv"
    jobs = []
    for name, box in site_groups().items():
        for i, t in enumerate(tiles(box)):
            jobs.append((name, t, base / name / f"tile{i}_t2m_{START[:4]}_{END[:4]}.zip"))
    npts = sum(round((n - s) * 10) * round((e - w) * 10) for _, (n, w, s, e), _ in jobs)
    print(f"{len(jobs)} tiles, {npts} grid points, {START} to {END}")
    if a.dry_run:
        for name, t, dest in jobs:
            print(f"  {name:32s} {t}")
        return
    t0 = time.time()
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(fetch_cds, "reanalysis-era5-land-timeseries",
                          cds_timeseries_request(["2m_temperature"], t, START, END), dest, manifest): (name, t)
                for name, t, dest in jobs}
        for f in cf.as_completed(futs):
            name, t = futs[f]
            p = f.result()
            print(f"{time.time() - t0:7.0f}s  {name} {t} -> {p.stat().st_size / 1e6:.1f} MB", flush=True)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
