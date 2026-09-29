import numpy as np
import pandas as pd
from coldvine.meta import fit, log_response_ratio, pct, reml_tau2


def test_lnrr_and_variance():
    df = pd.DataFrame({"mean_t": [11.0], "sd_t": [1.1], "n_t": [4],
                       "mean_c": [10.0], "sd_c": [1.0], "n_c": [4]})
    d = log_response_ratio(df)
    assert np.isclose(d.yi[0], np.log(1.1))
    assert np.isclose(d.vi[0], 1.1**2 / (4 * 11**2) + 1 / (4 * 100))


def test_se_converted_to_sd():
    df = pd.DataFrame({"mean_t": [10.0], "sd_t": [np.nan], "se_t": [0.5], "n_t": [4],
                       "mean_c": [10.0], "sd_c": [1.0], "n_c": [4]})
    assert np.isclose(log_response_ratio(df).sd_t_f[0], 1.0)


def test_nonpositive_mean_excluded():
    df = pd.DataFrame({"mean_t": [0.0], "sd_t": [1], "n_t": [4], "mean_c": [1.0], "sd_c": [1], "n_c": [4]})
    assert log_response_ratio(df).effect_excluded_reason[0] != ""


def test_reml_recovers_tau2_and_mean():
    rng = np.random.default_rng(0)
    k, tau2, mu = 400, 0.02, 0.1
    v = rng.uniform(0.005, 0.03, k)
    y = mu + rng.normal(0, np.sqrt(tau2), k) + rng.normal(0, np.sqrt(v))
    t2 = reml_tau2(y, v, np.ones((k, 1)))
    assert abs(t2 - tau2) < 0.007
    r = fit(y, v, np.ones((k, 1)), cluster=np.arange(k) // 2)
    assert abs(r["beta"][0] - mu) < 0.03 and r["lo"][0] < mu < r["hi"][0]


def test_pct():
    assert np.isclose(pct(np.log(1.25)), 25.0)
