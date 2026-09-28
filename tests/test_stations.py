import gzip

import numpy as np
import pandas as pd
from vitigaps.stations import read_ghcnd_csv, station_daily, window_scores, windowed


def synthetic_hourly(days=400, seed=0):
    """Hourly UTC series: diurnal cycle + day-to-day weather that changes smoothly through the day."""
    rng = np.random.default_rng(seed)
    t = pd.date_range("2000-01-01", periods=days * 24, freq="h")
    weather = np.interp(np.arange(len(t)), np.arange(0, len(t), 24), rng.normal(0, 5, days))
    diurnal = 5 * np.sin(2 * np.pi * (t.hour.values - 9) / 24)
    return pd.Series(weather + diurnal, index=t)


def test_windowed_calendar_day_and_label():
    h = pd.Series(np.arange(48.0), index=pd.date_range("2000-01-01", periods=48, freq="h"))
    # reading at 07:00: window (Jan 1 07:00, Jan 2 07:00], labelled Jan 2; includes Jan 2 07:00 (value 31)
    w = windowed(h, 0, 7, "max")
    assert w.index[0] == pd.Timestamp("2000-01-02") and w.iloc[0] == 31.0
    assert windowed(h, 0, 7, "min").iloc[0] == 8.0            # excludes Jan 1 07:00 (value 7)
    # UTC-5 station reading at 07:00 local = 12:00 UTC
    assert windowed(h, -5, 7, "max").iloc[0] == 36.0


def test_window_scores_recover_the_observation_hour():
    h = synthetic_hourly()
    offset = -5
    truth = windowed(h, offset, 7, "max")                   # a 07:00-reading COOP-style station
    sc = window_scores(truth, h, offset, "max")
    assert sc.idxmax() == 7 and sc.max() > 0.99
    assert sc[24] < sc[7]                                    # calendar days fit worse


def test_read_and_quality_filter(tmp_path):
    lines = ["USC00304174,19850101,TMAX,-21,,,7,0800", "USC00304174,19850101,TMIN,-105,,,7,0800",
             "USC00304174,19850102,TMAX,999,,X,7,0800", "USC00304174,19850102,TMIN,-80,,,7,0800"]
    p = tmp_path / "s.csv.gz"
    with gzip.open(p, "wt") as fh:
        fh.write("\n".join(lines) + "\n")
    d = station_daily(read_ghcnd_csv(p))
    assert d.loc["1985-01-01", "tasmax"] == -2.1 and d.loc["1985-01-01", "tasmin"] == -10.5
    assert np.isnan(d.loc["1985-01-02", "tasmax"]) and d.loc["1985-01-02", "tasmin"] == -8.0   # flagged value dropped
    assert d.loc["1985-01-01", "obs_time"] == "0800"


def test_nearest_land_cell_skips_sea():
    import pytest
    import xarray as xr
    from vitigaps.stations import nearest_land_cell
    v = np.array([[1.0, np.nan, np.nan], [1.0, 1.0, np.nan]])          # rows: lat 43.0, 43.1; cols: lon 131.8-132.0
    f = xr.DataArray(v, coords={"latitude": [43.0, 43.1], "longitude": [131.8, 131.9, 132.0]},
                     dims=["latitude", "longitude"])
    assert nearest_land_cell(f, 43.0, 132.0) == (43.1, 131.9)        # nearest cell (43.0, 132.0) is sea
    assert nearest_land_cell(f, 43.1, 131.9) == (43.1, 131.9)
    with pytest.raises(ValueError):
        nearest_land_cell(f * np.nan, 43.0, 132.0)


def test_anchor_eligible():
    from vitigaps.stations import anchor_eligible
    w = lambda det, homr: pd.DataFrame({"reading_hour_tmax": det, "homr_obs_time": homr})
    assert anchor_eligible(w([8, 7, 6], ["0700"] * 3))[0]                     # within 1 h of HOMR
    assert not anchor_eligible(w([10, 24, 2], ["0800"] * 3))[0]               # 24 vs 08: 8 h off
    assert anchor_eligible(w([24, 24, 23], ["2400"] * 3))[0]                  # midnight wraps: 24 = 0
    assert anchor_eligible(w([1, 23, 24], ["-"] * 3))[0]                      # no HOMR: spread 2 h across midnight
    assert not anchor_eligible(w([23, 23, 19], ["-", "-", "-"]))[0]           # no HOMR: spread 4 h
    assert anchor_eligible(w([15, 7, 6], ["1600", "0700", "0700"]))[0]        # observer changed time; HOMR follows
