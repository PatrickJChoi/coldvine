import numpy as np
import pytest
import pandas as pd
from coldvine.chill import dynamic_model
from coldvine.hardiness import (NYUS1, WAUS2, WAUS2_FIXED_THETA, NYUS1Params, _TIME, daily_inputs, nyus1_kdeacc,
                                nyus1_season, waus2_season)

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


def test_daily_inputs_restart_chill_on_1_august():
    h = pd.date_range("2000-07-30", "2000-08-02 23:00", freq="h")
    temp = pd.Series(6.0 + 4.0 * np.sin(np.arange(len(h)) * 2 * np.pi / 24), index=h)
    d = daily_inputs(temp)
    assert list(d.index.strftime("%m-%d")) == ["07-30", "07-31", "08-01", "08-02"]
    assert d.season.tolist() == [2000, 2000, 2001, 2001]
    assert d.MaxC.iloc[0] == pytest.approx(temp.iloc[:24].max()) and d.MinC.iloc[0] == pytest.approx(temp.iloc[:24].min())
    assert d.Tmean.iloc[0] == pytest.approx((d.MaxC.iloc[0] + d.MinC.iloc[0]) / 2)
    new = dynamic_model(temp["2000-08-01":].to_numpy())               # accumulation restarts on 1 August
    assert d.Portions.iloc[2] == pytest.approx(new[:24].mean()) and d.Portions.iloc[3] == pytest.approx(new[24:48].mean())


def test_waus2_fixed_theta_sensitivity_uses_7_in_ecodormancy():
    assert WAUS2_FIXED_THETA == {"theta_endo": 1.0, "theta_eco": 7.0}
    p = WAUS2["Concord"]                                                        # registered theta = 3, both phases
    T = np.r_[np.full(5, 15.0), np.full(150, -5.0), np.full(60, 12.0)]         # EDB passes -600 by day 45
    ch = waus2_season(T, p, **WAUS2_FIXED_THETA)
    i = 160                                                                     # warm day in ecodormancy
    frac = (ch[i - 1] - p.Hc_max) / (p.Hc_min - p.Hc_max)
    assert ch[i] - ch[i - 1] == pytest.approx((12.0 - p.Tth_eco) * p.kd_eco * (1 - frac ** 7))
    assert not np.allclose(ch, waus2_season(T, p))
