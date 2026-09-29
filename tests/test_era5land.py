import zipfile

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from coldvine.era5land import extract_members, open_variable


def make_tile(tmp_path, name, lats, lons, with_snow=True):
    t = pd.date_range("2000-01-01", periods=3, freq="h")
    coords = {"valid_time": t, "latitude": lats, "longitude": lons}
    shape = (3, len(lats), len(lons))
    t2m = xr.Dataset({"t2m": (("valid_time", "latitude", "longitude"), np.full(shape, 270.0))}, coords=coords)
    z = tmp_path / f"{name}.zip"
    with zipfile.ZipFile(z, "w") as zz:
        p = tmp_path / f"{name}_t2m.nc"; t2m.to_netcdf(p); zz.write(p, "x-2m-temperature.nc")
        if with_snow:
            sde = xr.Dataset({"sde": (("valid_time", "latitude", "longitude"), np.full(shape, 0.3))}, coords=coords)
            p = tmp_path / f"{name}_sde.nc"; sde.to_netcdf(p); zz.write(p, "x-snow.nc")
    return z


def test_extract_members_once_and_open_variable_across_tiles(tmp_path):
    a = make_tile(tmp_path, "tile0", [53.1, 53.2], [90.6, 90.7])
    b = make_tile(tmp_path, "tile1", [53.1, 53.2], [90.8, 90.9])
    assert len(extract_members(a)) == 2 and len(extract_members(a)) == 2      # cached, no duplicates
    sde = open_variable([a, b], "sde")
    assert sde.sizes == {"valid_time": 3, "latitude": 2, "longitude": 4} and float(sde.mean()) == pytest.approx(0.3)
    assert float(open_variable([a, b], "t2m").mean()) == 270.0


def test_missing_variable_raises(tmp_path):
    a = make_tile(tmp_path, "tile0", [53.1], [90.6], with_snow=False)
    with pytest.raises(KeyError):
        open_variable([a], "sde")
