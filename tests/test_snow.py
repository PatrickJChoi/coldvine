import numpy as np
from coldvine.snow import longest_run, season_metrics, ssr_qm


def test_longest_run_and_metrics():
    assert longest_run([0, 1, 1, 0, 1, 1, 1, 0]) == (4, 6, 3)
    assert longest_run([0, 0]) == (-1, -1, 0)
    v = np.zeros(365); v[100:140] = 5.0; v[150:155] = 20.0
    m = season_metrics(v)
    assert m["continuous"] and m["onset"] == 100 and m["melt"] == 139 and m["duration"] == 40 and m["peak"] == 20.0
    assert not season_metrics(np.where(np.arange(365) < 20, 4.0, 0.0))["continuous"]


def test_ssr_qm_maps_distribution_and_keeps_zeros():
    rng = np.random.default_rng(1)
    ref = np.r_[np.zeros(50), rng.gamma(2, 20, 250)]
    mod = np.r_[np.zeros(100), rng.gamma(2, 5, 200)]           # too little snow, too often snow-free
    out = ssr_qm(mod, ref)
    assert np.isclose(np.quantile(out, 0.9), np.quantile(ref, 0.9), rtol=0.1)
    assert (out == 0).mean() < (mod == 0).mean() and (out >= 0).all()
    assert np.array_equal(ssr_qm(np.zeros(10), np.zeros(10)), np.zeros(10))
