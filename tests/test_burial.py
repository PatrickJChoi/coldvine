import numpy as np
import pandas as pd
from coldvine.burial import condition_uncovering, covered, day_index, run_completion, season_date, splice


def season_days(season=2000):
    return pd.date_range(f"{season - 1}-08-01", f"{season}-07-31", freq="D")


def test_season_dates_and_indices():
    assert season_date(2000, 10, 15) == pd.Timestamp("1999-10-15")
    assert season_date(2000, 4, 15) == pd.Timestamp("2000-04-15")
    assert day_index(2000, pd.Timestamp("1999-08-01")) == 0
    assert day_index(2000, pd.Timestamp("2000-04-15")) == 258          # leap year: Aug-Mar has 258 days


def test_condition_uncovering_no_look_ahead_and_fallback():
    d = season_days()
    t = np.full(len(d), -5.0)
    t[(d >= "2000-03-10") & (d <= "2000-03-11")] = 2.0                 # a 2-day thaw: not enough
    t[(d >= "2000-03-20") & (d <= "2000-03-25")] = 2.0                 # the 3rd warm day is 22 March
    assert condition_uncovering(d, t) == pd.Timestamp("2000-03-22")
    t2 = np.full(len(d), -5.0)
    t2[(d >= "2000-02-27") & (d <= "2000-03-01")] = 2.0                # run begun in February completes on 1 March
    assert condition_uncovering(d, t2) == pd.Timestamp("2000-03-01")
    assert condition_uncovering(d, np.full(len(d), -5.0)) == pd.Timestamp("2000-05-31")
    t3 = np.full(len(d), -5.0)
    t3[d >= "2000-06-01"] = 5.0                                         # warm only after 31 May -> fallback
    assert condition_uncovering(d, t3) == pd.Timestamp("2000-05-31")


def test_covered_mask_and_splice():
    h = pd.date_range("1999-10-14 22:00", periods=6, freq="h")
    m = covered(h, 2000, cover=(10, 15), uncover=(4, 15))
    assert m.tolist() == [False, False, True, True, True, True]         # from 15 Oct 00:00
    h2 = pd.date_range("2000-04-14 23:00", periods=2, freq="h")
    assert covered(h2, 2000, (10, 15), (4, 15)).tolist() == [True, False]   # uncovered from 15 Apr 00:00
    air = np.arange(6.0)
    soil = -np.arange(6.0)
    assert splice(air, soil, m).tolist() == [0.0, 1.0, -2.0, -3.0, -4.0, -5.0]
    cells = splice(np.c_[air, air], np.c_[soil, soil], m)             # time on axis 0, cells on axis 1
    assert cells.shape == (6, 2) and cells[:, 1].tolist() == [0.0, 1.0, -2.0, -3.0, -4.0, -5.0]


def test_run_completion_with_and_without_earlier_days():
    d = pd.date_range("1999-08-25", "1999-09-10", freq="D")
    m = (d >= "1999-08-30") & (d <= "1999-09-05")
    assert run_completion(d, m, "1999-09-01") == pd.Timestamp("1999-09-01")          # run began 30 Aug
    assert run_completion(d, m, "1999-09-01", count_before_first=False) == pd.Timestamp("1999-09-03")
    assert run_completion(d, np.zeros(len(d), bool), "1999-09-01") is None
