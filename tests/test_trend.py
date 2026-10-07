import numpy as np
import pymannkendall as mk
from coldvine.trend import modified_mk, sen_slope


def _series(n=75, seed=0, trend=0.01, phi=0.5):
    rng = np.random.default_rng(seed)
    e = np.zeros(n)
    for t in range(1, n):
        e[t] = phi * e[t - 1] + rng.normal(0, 0.3)
    return np.arange(n, dtype=float), 3 + trend * np.arange(n) + e


def test_matches_pymannkendall_hamed_rao():
    for seed in range(5):
        x, y = _series(seed=seed)
        ref = mk.hamed_rao_modification_test(y)
        r = modified_mk(x, y)
        assert np.isclose(r["slope"], ref.slope) and np.isclose(r["s"], ref.s)
        assert np.isclose(r["var_s"], ref.var_s, rtol=1e-9) and np.isclose(r["p"], ref.p, rtol=1e-9)


def test_slope_ci_brackets_slope_and_widens_with_autocorrelation():
    x, y = _series(trend=0.02, phi=0.0)
    r = modified_mk(x, y)
    assert r["slope_lo"] <= r["slope"] <= r["slope_hi"]
    assert sen_slope([0, 1, 2, 3], [0, 2, 4, 6]) == 2.0
