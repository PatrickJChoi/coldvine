import numpy as np
import pytest
from coldvine.chill import dynamic_model
from coldvine.hourly import daylength, make_hourly_temps, rescale_hourly


def xclim_style(T_c):
    """Independent transcription of xclim 0.62's _chill_portion_one_season (same model; K = T + 273.15 and
    the current hour's rates, i.e. without chillR's one-hour lag). Used only as a cross-check."""
    tk = np.asarray(T_c, float) + 273.15
    ftmprt = 1.6 * 277 * (tk - 277) / tk
    sr = np.exp(ftmprt); xi = sr / (1 + sr)
    xs = 139500 / 2.567e18 * np.exp((12888.8 - 4153.5) / tk)
    ak1 = 2.567e18 * np.exp(-12888.8 / tk)
    e = np.zeros_like(tk)
    for i in range(1, len(tk)):
        s = e[i - 1] if e[i - 1] < 1 else e[i - 1] - e[i - 1] * xi[i - 1]
        e[i] = xs[i] - (xs[i] - s) * np.exp(-ak1[i])
    return np.where(e >= 1, e * xi, 0).sum()


def test_dynamic_model_basic_properties():
    assert dynamic_model(np.full(2000, 25.0))[-1] == 0                      # no chill when warm
    cp = dynamic_model(np.full(2000, 6.0))
    assert np.all(np.diff(cp) >= 0) and cp[-1] > 30                          # accumulates at ~6 degC
    assert dynamic_model(np.full(2000, 6.0), cumulative=False).sum() == pytest.approx(cp[-1])


def test_dynamic_model_agrees_with_independent_implementation():
    rng = np.random.default_rng(1)
    hours = np.arange(24 * 150)
    T = 5 + 6 * np.sin(2 * np.pi * hours / 24) + np.cumsum(rng.normal(0, 0.3, hours.size)) * 0.2
    ours, ref = dynamic_model(T)[-1], xclim_style(T)
    assert ref > 20 and ours == pytest.approx(ref, rel=0.02)


def test_dynamic_model_cells_axis():
    T = np.c_[np.full(500, 4.0), np.full(500, 8.0)]
    both = dynamic_model(T)
    assert np.allclose(both[:, 0], dynamic_model(T[:, 0])) and np.allclose(both[:, 1], dynamic_model(T[:, 1]))


def test_daylength_equinox_and_solstice():
    sr, ss, dl = daylength(45.0, [80, 172, 355])
    assert dl[1] > 15 and dl[2] < 9.5 and abs(dl[0] - 12.2) < 0.3            # ~12 h near the equinox
    assert np.allclose(sr + ss, 24)                                            # solar noon at 12:00


def test_make_hourly_temps_shape_extremes_and_timing():
    tmin, tmax = np.array([10.0, 10.0, 10.0]), np.array([20.0, 20.0, 20.0])
    h = make_hourly_temps(45.0, tmin, tmax, [171, 172, 173])
    assert h.shape == (3, 24)
    mid = h[1]
    sr, ss, dl = daylength(45.0, [172])
    assert mid.max() == pytest.approx(20)                                     # Tmax is reached
    assert abs(np.argmax(mid) - (12 + 2)) <= 1                                # peak two hours after solar noon
    assert np.argmin(mid) == int(np.floor(sr[0]))                             # minimum at the last hour before sunrise
    # chillR's night-time log curve overshoots Tmin slightly before sunrise (here 9.74 for Tmin 10)
    assert 9.5 < mid.min() < 10


def test_rescale_hourly_hits_new_extremes():
    day = np.array([[0, 1, 5, 3], [2, 2, 2, 2]], float)
    out = rescale_hourly(day, [-4, 1], [6, 3])
    assert out[0].min() == -4 and out[0].max() == 6 and np.allclose(out[1], 2)     # flat day is shifted
