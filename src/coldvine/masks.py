"""Grid-cell masks. Elevation mask (PI decision 2026-09-26: Minusinsk, exclude cells above 500 m).

A cell's elevation is the mean of NOAA ETOPO1 (1 arc-minute) over the cell's footprint, so the same terrain
source defines the mask for every product (ERA5-Land 0.1 deg, NEX 0.25 deg, ISIMIP 0.5 deg).
"""
from __future__ import annotations

import numpy as np
import xarray as xr


def cell_mean_elevation(lat, lon, etopo: xr.DataArray, cell_deg: float) -> np.ndarray:
    """Mean ETOPO elevation over each (lat, lon) cell of width cell_deg; shape (len(lat), len(lon))."""
    h = cell_deg / 2
    out = np.full((len(lat), len(lon)), np.nan)
    for i, la in enumerate(lat):
        band = etopo.sel(latitude=slice(la - h, la + h))
        for j, lo in enumerate(lon):
            v = band.sel(longitude=slice(lo - h, lo + h))
            if v.size:
                w = np.cos(np.deg2rad(v.latitude)).broadcast_like(v)
                out[i, j] = float((v * w).sum() / w.sum())
    return out


def elevation_mask(lat, lon, etopo: xr.DataArray, cell_deg: float, max_m: float | None) -> xr.DataArray:
    """True where the cell's mean elevation is <= max_m (all True if max_m is None)."""
    z = cell_mean_elevation(lat, lon, etopo, cell_deg)
    keep = np.ones_like(z, dtype=bool) if max_m is None else z <= max_m
    return xr.DataArray(keep, dims=("lat", "lon"), coords={"lat": np.asarray(lat), "lon": np.asarray(lon)},
                        attrs={"max_elevation_m": -1 if max_m is None else max_m, "source": "ETOPO1 cell mean"})
