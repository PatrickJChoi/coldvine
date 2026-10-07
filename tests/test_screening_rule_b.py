import numpy as np
import pandas as pd
from screening_rule_b import per_season, season_index, summary


def _labels_360(y0=1984, y1=2014):
    rows = [(y, m, d) for y in range(y0, y1 + 1) for m in range(1, 13) for d in range(1, 31)]
    return pd.DataFrame(rows, columns=["year", "month", "day"])


def test_per_season_on_a_360_day_calendar():
    lab = _labels_360()
    v = np.where(lab.month.isin([12, 1, 2]), 10.0, 0.0)
    ps = per_season(v, lab)
    assert list(ps.season) == list(range(1985, 2015))
    assert ps.continuous.all() and (ps.duration == 90).all() and (ps.onset == 120).all()
    s = summary(ps)
    assert s["continuous_share"] == 1.0 and s["peak"] == 10.0


def test_season_index_from_august():
    lab = pd.DataFrame({"year": [1990, 1990], "month": [7, 8], "day": [31, 1]})
    assert list(season_index(lab)) == [1990, 1991]
