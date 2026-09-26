import numpy as np
import pandas as pd
from vitigaps.winter import run_lengths, winter_metrics


def test_run_lengths():
    assert list(run_lengths([True, True, False, True])) == [2, 1]
    assert list(run_lengths([False, False])) == [] and list(run_lengths([True] * 4)) == [4]


def _days(years, calendar_days=None):
    """Dec..Feb rows for consecutive winters; calendar_days overrides month lengths (e.g. 360-day)."""
    ml = calendar_days or {12: 31, 1: 31, 2: 28}
    rows = []
    for y in years:
        for mo, yr in ((12, y - 1), (1, y), (2, y)):
            rows += [{"year": yr, "month": mo, "day": d} for d in range(1, ml[mo] + 1)]
    return pd.DataFrame(rows)


def test_winter_metrics_known_values():
    df = _days([2001])
    n = len(df)                                         # 90 days
    df["tasmin"] = np.where(np.arange(n) % 2 == 0, -10.0, -6.0)   # alternates: |day-to-day step| = 4
    df["tasmax"] = 0.0
    df.loc[10:13, "tasmax"] = 8.0                       # one 4-day warm spell
    df.loc[40, "tasmax"] = 8.0                          # one isolated warm day
    df.loc[60, "tasmax"] = 0.5                          # a thaw day that is not a warm day
    m = winter_metrics(df).iloc[0]
    assert m.winter == 2001 and m.days_tmax_gt_warm == 5 and m.warm_spells == 1
    assert m.thaw_days == 6                             # Tmax exactly 0 is not a thaw
    assert np.isclose(m.mean_tmin, -8.0) and m.coldest_night == -10.0
    assert np.isclose(m.sd_dtmin, np.diff(df.tasmin).std(ddof=1))


def test_winter_labels_and_360_day_calendar_and_incomplete_winters():
    df = _days([2001, 2002], {12: 30, 1: 30, 2: 30})    # 360-day months
    df = df[~((df.year == 2002) & (df.month == 2))]      # winter 2002 lacks February -> dropped
    df["tasmin"], df["tasmax"] = -5.0, 1.0
    m = winter_metrics(df)
    assert list(m.winter) == [2001] and m.days_tmax_gt_warm.iloc[0] == 0
    assert np.isnan(m.lag1_ac_tmin_anom.iloc[0])          # constant series: autocorrelation undefined
