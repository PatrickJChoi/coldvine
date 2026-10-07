import numpy as np
import pandas as pd
from day_definition_stationarity import METRICS, check, daily, local_minus_utc


def _hourly(years=(1985, 1990)):
    idx = pd.date_range(f"{years[0]}-11-01", f"{years[1]}-03-31 23:00", freq="h")
    rng = np.random.default_rng(0)
    day = pd.Series(rng.normal(0, 4, idx.normalize().nunique()), index=idx.normalize().unique())
    return pd.Series(day.reindex(idx.normalize()).to_numpy() + 4 * np.sin(2 * np.pi * (idx.hour - 9) / 24), index=idx)


def test_daily_keeps_whole_days_only():
    h = _hourly().iloc[5:]                              # first day incomplete
    d = daily(h)
    assert d.index[0] == h.index[0].normalize() + pd.Timedelta(days=1)
    assert {"tasmax", "tasmin", "year", "month", "day"} <= set(d.columns)


def test_check_flags_a_shift_between_periods():
    rng = np.random.default_rng(1)
    diff = pd.DataFrame(rng.normal(0, 0.1, (75, len(METRICS))), index=range(1951, 2026), columns=METRICS)
    diff.loc[1988:, "sd_dtmin"] += 1.0                      # local-minus-UTC difference shifts
    r = check(diff).set_index("metric")
    assert r.loc["sd_dtmin", "result"] == "FAIL" and r.loc["mean_tmin", "result"] == "pass"
    assert r.loc["sd_dtmin", "winters_1951_1987"] == 37 and r.loc["sd_dtmin", "winters_1988_2025"] == 38


def test_identical_day_definitions_give_zero_difference():
    diff = local_minus_utc(_hourly(), 0)
    assert np.allclose(diff.to_numpy(), 0)
