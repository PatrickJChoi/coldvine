import numpy as np
import pandas as pd
from vitigaps.daydef import offset_scores
from vitigaps.stations import windowed


def synthetic_hourly(days=400, seed=0):
    """Hourly UTC series: diurnal cycle plus weather that changes hour by hour (a random walk), so that
    windows with different day boundaries give different daily extremes."""
    rng = np.random.default_rng(seed)
    t = pd.date_range("2000-01-01", periods=24 * days, freq="h")
    weather = np.cumsum(rng.normal(0, 0.8, 24 * days))
    diurnal = 3 * np.sin(2 * np.pi * (t.hour - 9) / 24)
    return pd.Series(weather + diurnal, index=t)


def test_recovers_utc_and_local_day_definitions():
    h = synthetic_hourly()
    for true_offset in (0, 7, -5):
        for stat in ("max", "min"):
            ref = windowed(h, true_offset, 23, stat)
            sc = offset_scores(ref, h, stat)
            best = sc.loc[sc["corr"].idxmax()]
            assert best.offset_h == true_offset and best["corr"] > 0.999 and best.rmse < 1e-9


def test_short_overlap_gives_nan():
    h = synthetic_hourly(days=20)
    sc = offset_scores(windowed(h, 0, 23, "max"), h, "max", offsets=[0])
    assert np.isnan(sc["corr"].iloc[0])
