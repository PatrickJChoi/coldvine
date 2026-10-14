import numpy as np
from coldvine.qdm import apply_by_month, delta_additive, delta_multiplicative


def test_additive_carries_a_uniform_shift_and_keeps_order():
    rng = np.random.default_rng(0)
    ref, hist = rng.normal(0, 3, 900), rng.normal(5, 3, 900)
    fut = hist + 2.0
    out = delta_additive(ref, hist, fut)
    assert np.allclose(out - ref, 2.0, atol=0.25)
    assert np.array_equal(np.argsort(out), np.argsort(ref))          # day-to-day sequence kept


def test_additive_carries_a_change_in_spread():
    rng = np.random.default_rng(1)
    ref, hist = rng.normal(0, 3, 3000), rng.normal(0, 3, 3000)
    fut = hist * 0.5                                                   # half the variance in the model future
    out = delta_additive(ref, hist, fut)
    assert 0.4 < out.std() / ref.std() < 0.6


def test_multiplicative_reduces_snow_frequency():
    rng = np.random.default_rng(2)
    ref = np.where(rng.random(1000) < 0.6, rng.gamma(2, 20, 1000), 0.0)
    hist = np.where(rng.random(1000) < 0.6, rng.gamma(2, 20, 1000), 0.0)
    fut = np.where(rng.random(1000) < 0.3, rng.gamma(2, 20, 1000), 0.0)
    out = delta_multiplicative(ref, hist, fut)
    assert (out > 0).mean() < 0.45 and (out >= 0).all()


def test_apply_by_month_uses_each_months_change():
    months = np.tile(np.arange(1, 13), 100)
    ref = np.zeros(len(months))
    hist = np.zeros(len(months))
    fut = months.astype(float)                                         # change = month number
    out = apply_by_month(ref, months, hist, months, fut, months)
    assert np.allclose(out, months)


def test_multiplicative_ratio_is_capped_where_the_model_is_dry():
    rng = np.random.default_rng(3)
    ref = rng.gamma(2, 3, 1000)                                       # reference wet on most days
    hist = np.where(rng.random(1000) < 0.5, 0.0, rng.gamma(2, 3, 1000))   # model dry on half the days
    fut = rng.gamma(2, 3, 1000)
    out = delta_multiplicative(ref, hist, fut, trace=0.1)
    assert out.max() < 20 * ref.max()                                  # no blow-up (old code: unbounded)
    assert (out[out > 0] >= 0.1).all()
