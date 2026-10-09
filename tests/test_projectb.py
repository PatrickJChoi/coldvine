import numpy as np
from coldvine.projectb import calibrate_ddf, degree_day_snow, exposure, features, fit_b3, predict_b3


def test_features_trailing_means():
    t = np.arange(40, dtype=float)[:, None]
    X = features(t, np.zeros_like(t))
    assert np.isnan(X[5, 0, 1]) and np.isclose(X[6, 0, 1], 3.0) and np.isclose(X[29, 0, 2], 14.5)
    assert np.allclose(X[:, 0, 3], 0)


def test_b3_recovers_a_linear_relation_with_snow_insulation():
    rng = np.random.default_rng(0)
    n, c = 3000, 3
    months = np.tile(np.array([11, 12, 1, 2, 3, 4]), n // 6 + 1)[:n]
    t = rng.normal(-10, 8, (n, c))
    swe = rng.gamma(2, 30, (n, c))
    X = features(t, swe)
    L = np.log1p(swe)
    y = 0.5 * X[..., 1] * (1 - 0.15 * L).clip(0) + rng.normal(0, 0.1, (n, c))
    coef = fit_b3(X, y, months)
    pred = predict_b3(coef, X, months)
    ok = np.isfinite(pred)
    assert np.corrcoef(pred[ok], y[ok])[0, 1] > 0.95


def test_exposure_counts_days_below_threshold_in_winter_only():
    months = np.array([10, 11, 11, 12, 4, 5])
    winters = np.array([2001] * 6)
    soil = np.array([[-9.0], [-9.0], [-1.0], [-6.0], [-7.0], [-9.0]])
    e = exposure(soil, months, winters)
    assert e.loc[2001, 0] == 3
    assert exposure(soil, months, winters, offset=1.1).loc[2001, 0] == 2


def test_degree_day_snow_and_calibration():
    t = np.r_[np.full(30, -5.0), np.full(10, 3.0)][:, None]
    p = np.r_[np.full(30, 2.0), np.zeros(10)][:, None]
    s = degree_day_snow(t, p, 2.0)
    assert s[29, 0] == 60.0 and np.isclose(s[30, 0], 54.0) and s[-1, 0] == 0.0       # 10 days x 6 melts all 60
    d, r = calibrate_ddf(t, p, degree_day_snow(t, p, 3.0))
    assert d == 3.0 and r == 0.0
