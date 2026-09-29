"""Peak memory of climate.season_indices: whole grid in memory vs dask-chunked.

    .venv\\Scripts\\python scripts\\benchmark_memory.py --years 10 --size 100 --dir <scratch folder>

Writes a synthetic (years x size x size) NetCDF to --dir, then measures peak traced memory
(tracemalloc; numpy and dask allocations are traced) in a fresh process per mode.
Result on 2026-09-24 (Windows 11, Python 3.12.7), 100 x 100 cells, chunks {time: 366, lat: 50, lon: 50}:
    10 years (279 MB file): eager  851 MiB, chunked 90 MiB
    20 years (557 MB file): eager 1687 MiB, chunked 94 MiB   (identical indices)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import tracemalloc
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]


def make(path: Path, years: int, size: int):
    t = pd.date_range("2001-01-01", f"{2000 + years}-12-31", freq="D")
    rng = np.random.default_rng(0)
    base = (12 + 12 * np.sin(2 * np.pi * (t.dayofyear.values - 110) / 365))[:, None, None].astype("float32")
    tx = base + 5 + rng.normal(0, 3, (len(t), size, size)).astype("float32")
    ds = xr.Dataset({"tasmax": (("time", "lat", "lon"), tx), "tasmin": (("time", "lat", "lon"), tx - 10)},
                    coords={"time": t, "lat": np.linspace(40, 50, size), "lon": np.linspace(0, 10, size)})
    for v in ds.data_vars:
        ds[v].attrs["units"] = "degC"
    ds.to_netcdf(path)


def measure(path: Path, mode: str):
    import dask
    sys.path.insert(0, str(ROOT / "src"))
    from coldvine.climate import add_season_coords, load_scenario, season_indices
    warnings.simplefilter("ignore")
    dask.config.set(scheduler="threads", num_workers=2)
    tracemalloc.start(); t0 = time.time()
    ds = load_scenario(path, chunks={"time": 366, "lat": 50, "lon": 50} if mode == "chunked" else None)
    if mode == "eager":
        ds = ds.load()
    idx = season_indices(add_season_coords(ds), {"X": 2000.0})
    peak = tracemalloc.get_traced_memory()[1]
    print(f"{mode:8s} peak {peak / 2**20:7.0f} MiB   time {time.time() - t0:5.1f} s   "
          f"GDD mean {float(idx.GDD.mean()):.3f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, default=10)
    ap.add_argument("--size", type=int, default=100)
    ap.add_argument("--dir", required=True, help="where to write the (large) synthetic file")
    ap.add_argument("--measure", choices=["eager", "chunked"], help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    path = Path(a.dir) / f"bench_{a.years}y_{a.size}.nc"
    if a.measure:
        return measure(path, a.measure)
    make(path, a.years, a.size)
    print(f"{path.name}: {path.stat().st_size / 2**20:.0f} MiB")
    for mode in ("eager", "chunked"):              # fresh process each, so peaks don't mix
        subprocess.run([sys.executable, __file__, "--years", str(a.years), "--size", str(a.size),
                        "--dir", a.dir, "--measure", mode], check=True)
    path.unlink()


if __name__ == "__main__":
    main()
