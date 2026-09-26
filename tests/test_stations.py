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
