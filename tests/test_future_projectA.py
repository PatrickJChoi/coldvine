import numpy as np
import pandas as pd
import xarray as xr
from coldvine.burial import condition_uncovering
from future_projectA import cell_series, condition_day, qdm_series


def test_condition_day_matches_registered_rule():
    dates = pd.date_range("2000-08-01", "2001-07-31")
    rng = np.random.default_rng(0)
    for k in range(20):
        tm = -10 + 25 * np.sin(np.pi * (np.arange(len(dates)) - 120) / 400) + rng.normal(0, 4, len(dates))
        ref = condition_uncovering(dates, tm)
        got = condition_day(tm[:, None], dates.month.to_numpy(), dates.day.to_numpy())[0]
        assert dates[got] == ref, k


def test_qdm_series_shifts_and_caps():
    idx = pd.date_range("1984-08-01", "2014-07-31")
    rng = np.random.default_rng(1)
    base = pd.DataFrame({"tasmax": 10 + rng.normal(0, 3, len(idx)), "tasmin": rng.normal(0, 3, len(idx))}, index=idx)
    lab = pd.date_range("1984-01-01", "2014-12-31")
    hist = {v: pd.DataFrame({"year": lab.year, "month": lab.month, "day": lab.day, "v": rng.normal(0, 3, len(lab))})
            for v in ("tasmax", "tasmin")}
    flab = pd.date_range("2071-01-01", "2100-12-31")
    fut = {v: pd.DataFrame({"year": flab.year, "month": flab.month, "day": flab.day, "v": rng.normal(2, 3, len(flab))})
           for v in ("tasmax", "tasmin")}
    tx, tn, n = qdm_series(base, hist, fut, (2071, 2100))
    assert abs((tx - base.tasmax).mean() - 2) < 0.3 and (tn <= tx).all()


def test_cell_series_skips_cells_without_data():
    t = xr.cftime_range("2000-01-01", periods=3, calendar="360_day")
    v = np.array([[[np.nan, 1.0], [2.0, 3.0]]] * 3)
    da = xr.DataArray(v, dims=("time", "lat", "lon"), coords={"time": t, "lat": [0.0, 1.0], "lon": [0.0, 1.0]})
    s = cell_series(da, 0.0, 0.0)                    # nearest cell (0, 0) is empty -> a neighbour with data
    assert np.isfinite(s.v).all() and list(s.month) == [1, 1, 1]
