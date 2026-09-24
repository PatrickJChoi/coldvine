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


# ---------------------------------------------------------------- Phase 2: calendars, masks, loading, dask
import warnings

import pytest
from vitigaps.climate import compare, load_scenario, window_days


def cal_ds(t, calendar, years=(2001, 2002), lat=(45.0,), lon=(0.0,)):
    """Constant-temperature dataset on any CF calendar."""
    time = xr.date_range(f"{years[0]}-01-01", periods=1, calendar=calendar, use_cftime=True)
    time = xr.date_range(time[0], f"{years[1]}-12-30", freq="D", calendar=calendar, use_cftime=True)
    shape = (len(time), len(lat), len(lon))
    ds = xr.Dataset({"tmax": (("time", "lat", "lon"), np.full(shape, t + 5.0)),
                     "tmin": (("time", "lat", "lon"), np.full(shape, t - 5.0))},
                    coords={"time": time, "lat": list(lat), "lon": list(lon)})
    ds["tmean"] = (ds.tmax + ds.tmin) / 2
    return ds


def test_window_days_by_calendar_and_hemisphere():
    assert window_days("standard", (4, 10)) == 214 and window_days("360_day", (4, 10)) == 210
    assert window_days("noleap", (4, 10), "S") == 212          # Oct-Apr incl. a 28-day Feb
    assert window_days("standard", (4, 9), "S") == 182         # Huglin, Oct-Mar


@pytest.mark.parametrize("calendar, gs_days, ver", [("standard", 214, 159), ("noleap", 214, 159),
                                                   ("all_leap", 214, 159), ("360_day", 210, 161)])
def test_indices_on_cf_calendars(calendar, gs_days, ver):
    idx = season_indices(add_season_coords(cal_ds(20.0, calendar)), {"X": 2000.0})
    assert idx.sizes["syear"] == 2
    assert np.allclose(idx.GST, 20.0) and np.allclose(idx.GDD, 10.0 * gs_days)
    # 2000 degC-days at 20/day = 100 days from Mar 1 (season DOY 60); 360_day months are 30 days long
    assert np.allclose(idx["ver_doy|X"], ver)


def test_leap_year_windows_match_common_years():
    ds = add_season_coords(const_ds(20.0, years=(2003, 2004)))          # 2004 is a leap year
    assert int(ds.sel(time="2004-04-01").sdoy) == 91 and int(ds.sel(time="2004-12-31").sdoy) == 365
    assert int(ds.sel(time="2004-02-29").sdoy) == 59                     # folds onto Feb 28
    idx = season_indices(ds, {"X": 2000.0})
    assert np.allclose(idx.GDD, 2140.0) and np.allclose(idx["ver_doy|X"], 159)


def test_masked_and_gappy_cells_are_nan_not_zero():
    ds = const_ds(25.0, lon=(0.0, 1.0, 2.0, 3.0))
    ds["tmax"][:, 0, 1] = np.nan                                         # sea cell
    ds["tmin"][:, 0, 1] = np.nan
    summer = ds.time.dt.month == 7
    for lon, n_gap in ((2, 3), (3, 2)):                                  # 3 missing days > tol 2; 2 = ok
        gap = np.where(summer)[0][:n_gap]
        ds["tmax"][gap, 0, lon] = np.nan
        ds["tmin"][gap, 0, lon] = np.nan
    ds["tmean"] = (ds.tmax + ds.tmin) / 2
    idx = season_indices(add_season_coords(ds), {"X": 2000.0}, heat_thr=29.0).isel(syear=0, lat=0)
    for v in ("GST", "GDD", "HI", "heat", "ver_doy|X"):
        assert np.isfinite(idx[v][0]) and np.isnan(idx[v][1]) and np.isnan(idx[v][2]), v
        assert np.isfinite(idx[v][3]), v
    assert float(idx.heat[0]) == 214 and float(idx.heat[3]) == 212      # tmax 30 > 29 on present days


def test_southern_hemisphere_season_is_oct_to_apr():
    idx = season_indices(add_season_coords(const_ds(20.0, years=(2001, 2003)), "S"), {"X": 2000.0},
                         hemisphere="S")
    assert list(idx.syear.values) == [2002, 2003]                        # partial 2001 and 2004 dropped
    assert np.allclose(idx.GDD, 10.0 * 212)


def _write(ds, path, units="K", era5=False):
    d = ds[["tmax", "tmin"]].rename({"tmax": "tasmax", "tmin": "tasmin"})
    if units == "K":
        d = d + 273.15
    for v in d.data_vars:
        if units:
            d[v].attrs["units"] = units
    if era5:
        d = d.rename({"time": "valid_time", "lat": "latitude", "lon": "longitude"}).assign_coords(number=0)
    d.to_netcdf(path)
    return path


def test_load_scenario_units_era5_names_and_warning(tmp_path):
    ds = const_ds(20.0)
    s = load_scenario(_write(ds, tmp_path / "k.nc", "K", era5=True))
    assert set(s.dims) == {"time", "lat", "lon"} and "number" not in s.coords
    assert np.allclose(s.tmean, 20.0) and s.tmax.attrs["units"] == "degC"
    assert np.allclose(load_scenario(_write(ds, tmp_path / "c.nc", "degC")).tmean, 20.0)
    with pytest.warns(UserWarning, match="guessed K"):
        assert np.allclose(load_scenario(_write(ds + 273.15, tmp_path / "n.nc", None)).tmean, 20.0)


def test_dask_chunked_is_lazy_and_matches_eager(tmp_path):
    rng = np.random.default_rng(1)
    ds = const_ds(15.0, lat=(40.0, 41.0, 42.0), lon=(0.0, 1.0))
    ds["tmax"] = ds.tmax + rng.normal(0, 4, ds.tmax.shape)
    ds["tmin"] = ds.tmin + rng.normal(0, 4, ds.tmin.shape)
    ds["tmean"] = (ds.tmax + ds.tmin) / 2
    lazy = load_scenario(_write(ds, tmp_path / "r.nc", "degC"), chunks={"time": -1, "lat": 1, "lon": 1})
    assert lazy.tmax.chunks is not None
    idx_lazy = season_indices(add_season_coords(lazy), {"X": 1500.0})
    assert idx_lazy.GDD.chunks is not None                               # nothing computed yet
    idx_eager = season_indices(add_season_coords(ds), {"X": 1500.0})
    xr.testing.assert_allclose(idx_lazy.compute(), idx_eager)


def test_multi_file_glob_equals_single_file(tmp_path):
    ds = const_ds(18.0, years=(2001, 2002))
    _write(ds, tmp_path / "all.nc", "degC")
    _write(ds.sel(time="2001"), tmp_path / "part_2001.nc", "degC")
    _write(ds.sel(time="2002"), tmp_path / "part_2002.nc", "degC")
    one = season_indices(add_season_coords(load_scenario(tmp_path / "all.nc")), {"X": 2000.0})
    many = season_indices(add_season_coords(load_scenario(str(tmp_path / "part_*.nc"))), {"X": 2000.0})
    xr.testing.assert_allclose(one.compute(), many.compute())


def test_compare_returns_same_keys_when_nothing_viable():
    base = xr.DataArray(np.zeros((1, 1, 1), bool), dims=("cultivar", "lat", "lon"),
                        coords={"cultivar": ["A"], "lat": [45.0], "lon": [0.0]})
    assert set(compare(base, base, ["A"])) == {"viable_area_now", "retained_no_adapt",
                                               "retained_adapt", "new_area_relative"}
