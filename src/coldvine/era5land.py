"""Read ERA5-Land hourly time-series tiles (CDS reanalysis-era5-land-timeseries downloads).

Each tile download is a zip holding one NetCDF per variable group (e.g. 2 m temperature, snow, soil
temperature). Members are extracted once into a `_nc/` cache next to the zip; `open_variable` finds the
member holding the requested variable in every tile and joins the (adjacent, non-overlapping) tiles.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import xarray as xr


def extract_members(zip_path: Path) -> list[Path]:
    """Extract every .nc member of a tile zip into <zip dir>/_nc/<zip stem>/ (once); return their paths."""
    zip_path = Path(zip_path)
    out = zip_path.parent / "_nc" / zip_path.stem
    zz = zipfile.ZipFile(zip_path)
    paths = []
    for name in zz.namelist():
        if not name.endswith(".nc"):
            continue
        dest = out / Path(name).name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(zz.read(name))
        paths.append(dest)
    return sorted(paths)


def open_variable(tile_zips, var: str) -> xr.DataArray:
    """One variable (e.g. 't2m', 'sde', 'stl1') joined across tiles, lazily opened."""
    parts = []
    for z in tile_zips:
        for p in extract_members(Path(z)):
            ds = xr.open_dataset(p)
            if var in ds.data_vars:
                parts.append(ds[[var]])
                break
        else:
            raise KeyError(f"{var} not found in {z}")
    return xr.combine_by_coords(parts)[var]


def region_tiles(region: str, root: Path) -> list[Path]:
    """All downloaded tile zips for a region (any variable set), in tile order."""
    return sorted((Path(root) / "data" / "raw" / "era5land_ts" / region).glob("tile*.zip"))
