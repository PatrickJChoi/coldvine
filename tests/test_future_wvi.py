import numpy as np
import pandas as pd
from future_wvi import winter_series


def test_winter_series_djf_and_novapr_on_a_360_day_calendar():
    rows = [(y, m, d) for y in range(2000, 2003) for m in range(1, 13) for d in range(1, 31)]
    lab = pd.DataFrame(rows, columns=["year", "month", "day"])
    tmin = np.tile([0.0, 2.0], len(lab) // 2)
    tmax = np.where(lab.month.isin([12, 1, 2]), 1.0, -1.0)
    djf = winter_series(lab, tmin, tmax, "DJF")
    assert list(djf.winter) == [2001, 2002] and (djf.thaw == 90).all() and (djf.wvi > 0).all()
    na = winter_series(lab, tmin, tmax, "Nov-Apr")
    assert list(na.winter) == [2001, 2002]
