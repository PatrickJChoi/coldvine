import numpy as np
import pandas as pd
import xarray as xr
from vitigaps.climate import add_season_coords, huglin_k, season_indices


def const_ds(t, years=(2001, 2002), lat=(45.0,), lon=(0.0,)):
    time = pd.date_range(f"{years[0]}-01-01", f"{years[1]}-12-31", freq="D")
    shape = (len(time), len(lat), len(lon))
    ds = xr.Dataset({"tmax": (("time", "lat", "lon"), np.full(shape, t + 5.0)),
                     "tmin": (("time", "lat", "lon"), np.full(shape, t - 5.0))},
                    coords={"time": time, "lat": list(lat), "lon": list(lon)})
    ds["tmean"] = (ds.tmax + ds.tmin) / 2
    return ds


def test_indices_constant_climate():
    ds = add_season_coords(const_ds(20.0), "N")
    idx = season_indices(ds, {"X": 2000.0})
    assert np.allclose(idx.GST, 20.0)
    assert np.allclose(idx.GDD, 10.0 * (304 - 91 + 1))
    # thermal time from DOY 60 at 20 degC/day reaches 2000 on DOY 60 + 99
    assert np.allclose(idx["ver_doy|X"], 159)
    assert np.allclose(idx.heat, 0)


def test_unreached_veraison_is_nan():
    idx = season_indices(add_season_coords(const_ds(5.0), "N"), {"X": 99999.0})
    assert idx["ver_doy|X"].isnull().all()


def test_southern_shift_keeps_season_together():
    ds = add_season_coords(const_ds(20.0, years=(2001, 2003)), "S")
    # Oct 1 2001 (southern spring) should land at season DOY ~91 of season-year 2002
    s = ds.sel(time="2001-10-01")
    assert int(s.syear) == 2002 and 88 <= int(s.sdoy) <= 93


def test_huglin_k():
    k = huglin_k(xr.DataArray([35.0, 41.0, 47.0, -49.0]))
    assert list(k.values) == [1.00, 1.02, 1.05, 1.06]
