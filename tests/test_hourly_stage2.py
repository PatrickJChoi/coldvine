import numpy as np
import pandas as pd
from hourly_check_stage2 import compare_series, rebuild


def _synthetic_hourly(seasons=(2001, 2002)):
    idx = pd.date_range(f"{seasons[0] - 1}-08-01", f"{seasons[-1]}-07-31 23:00", freq="h")
    doy = idx.dayofyear.to_numpy()
    seasonal = 8 - 14 * np.cos(2 * np.pi * (doy - 20) / 365.25)
    diurnal = 5 * np.sin(2 * np.pi * (idx.hour.to_numpy() - 9) / 24)
    return pd.Series(seasonal + diurnal, index=idx)


def test_rebuild_keeps_daily_extremes_close():
    h = _synthetic_hourly()
    r = rebuild(h, 42.9)
    assert len(r) == len(h)
    d = (r.groupby(r.index.normalize()).max() - h.groupby(h.index.normalize()).max()).abs()
    assert d.median() < 0.5


def test_compare_series_reports_differences_per_cultivar():
    h = _synthetic_hourly()
    out = compare_series(h, 42.9, seasons=[2001, 2002], cultivars=["Concord"])
    assert len(out) == 1 and out[0]["seasons"] == 2
    assert out[0]["rmse_hardiness"] >= 0 and abs(out[0]["d_fsf"]) <= 1
    same = compare_series(h, 42.9, seasons=[2003], cultivars=["Concord"])      # no complete season -> nothing
    assert same == []
