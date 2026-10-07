import numpy as np
import pandas as pd
from coldvine.stationcorr import apply_qm, correct_daily, fit_qm, windowed_by_decade


def _daily(seed=0):
    idx = pd.date_range("1985-01-01", "2014-12-31", freq="D")
    rng = np.random.default_rng(seed)
    return pd.Series(10 * np.sin(2 * np.pi * idx.dayofyear / 365.25) + rng.normal(0, 3, len(idx)), index=idx)


def test_quantile_mapping_recovers_a_monotone_transfer():
    m = _daily()
    o = 1.3 * m - 2.0
    qm = fit_qm(m, o)
    assert set(qm) == set(range(1, 13))
    y = apply_qm(m, qm)
    assert np.abs(y - o).quantile(0.98) < 0.3


def test_beyond_range_is_a_constant_shift_and_tmin_capped():
    m = _daily()
    qm = fit_qm(m, m + 1.0)
    x = pd.Series([100.0, -100.0], index=pd.to_datetime(["2000-01-15", "2000-01-16"]))
    assert np.allclose(apply_qm(x, qm), [101.0, -99.0], atol=1e-9)
    d = pd.DataFrame({"tasmax": [5.0], "tasmin": [6.0]}, index=pd.to_datetime(["2000-07-01"]))
    c, n = correct_daily(d, {7: (np.array([0.0, 10]), np.array([0.0, 10]))}, {7: (np.array([0.0, 10]), np.array([0.0, 10]))})
    assert n == 1 and c.tasmin.item() == c.tasmax.item() == 5.0


def test_windowed_by_decade_uses_each_decades_hour():
    idx = pd.date_range("1994-12-30", "1995-01-03 23:00", freq="h")
    h = pd.Series(np.arange(len(idx), dtype=float), index=idx)
    w = windowed_by_decade(h, 0, {(1985, 1994): 24, (1995, 2004): 12}, "max")
    assert w.index.min().year == 1994 and w.index.max().year == 1995
    assert w[pd.Timestamp("1995-01-02")] == h[pd.Timestamp("1995-01-02 12:00")]
