import numpy as np
import pytest
from coldvine.hardiness import NYUS1, WAUS2, NYUS1Params, _TIME, nyus1_kdeacc, nyus1_season, waus2_season

P = NYUS1[("Concord", 50)]


def test_parameter_table_matches_paper_table2_for_lt50():
    # Kovaleski et al. 2023, Table 2 (Concord): Tth_low 0, Tth_high 12, b 8, c 66, CHabs -31, CHbud -6,
    # d 3, f 5, g -2.1, h 24, kdeacc 1.9, a 3.5
    assert (P.tliml, P.tlimh, P.tlimb, P.tlime, -P.m, -P.n, P.slp, P.int_, P.b, P.c, P.kdeacc, P.a) == \
           (0, 12, 8, 66, -31, -6, 3, 5, -2.1, 24, 1.9, 3.5)


def test_kdeacc_peaks_at_topt_and_ignores_frost():
    assert nyus1_kdeacc(25.0, 25.0, P) == pytest.approx(P.kdeacc)              # k(Topt) = kdeacc_max
    assert nyus1_kdeacc(-3.0, -8.0, P) == 0.0                                   # no deacclimation below 0 degC
    assert nyus1_kdeacc(10.0, -2.0, P) == pytest.approx(nyus1_kdeacc(10.0, 10.0, P) / 2)
    assert nyus1_kdeacc(45.0, 30.0, P) == pytest.approx(nyus1_kdeacc(30.0, 30.0, P) / 2)   # rate above Tmax -> 0


def test_one_step_by_hand():
    # second day: MinC -10 below tlim, portions 30: compare with the R formulas evaluated directly
    maxc, minc, por = np.array([5.0, -2.0]), np.array([0.0, -10.0]), np.array([30.0, 30.0])
    ch = nyus1_season(maxc, minc, por, P)
    tlim = P.tliml + (P.tlimh - P.tliml) / (1 + np.exp(P.tlimb * (np.log(30) - np.log(P.tlime))))
    chmax = -(P.n + (P.m - P.n) / (1 + np.exp(-P.slp * (np.log(10 + tlim) - np.log(P.int_)))))
    lev = -P.n / chmax
    resp = 1 / (1 + np.exp(P.b * (np.log(_TIME) - np.log(P.c))))
    ti = _TIME[np.argmin(np.abs(lev - resp))]
    e = np.exp(P.b * (np.log(ti) - np.log(P.c)))
    acc = (chmax + P.n) * (0.001 + e * (-P.b / ti) / (1 + e) ** 2)
    assert ch[0] == -P.n and ch[1] == pytest.approx(-P.n + acc)                 # deacc = 0 (MaxC <= 0)


def test_season_behaviour_and_cell_axis():
    days = 273                                                                  # 1 Sep - 31 May
    t = np.arange(days)
    minc = np.where(t < 213, -15 * np.sin(np.pi * t / 213) - 2, np.linspace(-2, 8, days)) # cold winter
    maxc = minc + np.where(t < 213, 8, np.linspace(8, 14, days))                # then a warm May
    por = np.linspace(0, 90, days)
    ch = nyus1_season(maxc, minc, por, P)
    # hardens to about CH_abs_max; the paper notes CHmax can be passed slowly under prolonged cold
    assert -P.m - 4 < ch.min() < -20
    assert ch[-1] > ch.min() + 15                                               # deacclimates in a warm spring
    two = nyus1_season(np.c_[maxc, maxc + 3], np.c_[minc, minc + 3], np.c_[por, por], P)
    assert np.allclose(two[:, 0], ch) and (two[:, 1] >= two[:, 0] - 1e-9).mean() > 0.9   # warmer cell is less hardy


def test_negative_slope_required():
    bad = NYUS1Params(0, 12, 8, 66, 31, 6, 2.1, 24, 1.9, 3.5, 3, 5)
    with pytest.raises(ValueError):
        nyus1_season(np.zeros(3), np.zeros(3), np.ones(3), bad)


def test_waus2_start_boundary_and_limits():
    p = WAUS2["Concord"]
    T = np.r_[np.full(10, 15.0), np.full(150, -5.0), np.full(60, 12.0)]
    ch = waus2_season(T, p)
    assert (ch[:10] == p.Hc_initial).all()                                      # before Tmean < Tth_endo
    assert ch.min() >= p.Hc_max - 1e-9 and ch.min() < -25                       # acclimates towards Hc_max
    assert ch[-1] > ch.min() + 5                                                # deacclimates when warm
    assert np.allclose(waus2_season(np.c_[T, T], p)[:, 1], ch)
