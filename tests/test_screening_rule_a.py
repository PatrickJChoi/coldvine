import numpy as np
import pandas as pd
import xarray as xr
from screening_rule_a import WIDEN, decide, envelope, land_mask


def test_envelope_spans_both_references_and_widens():
    lo, hi = envelope(10.0, 1.2, "ratio", 1.0)
    assert np.isclose(lo, 10.0 - WIDEN) and np.isclose(hi, 12.0 + WIDEN)
    lo, hi = envelope(-5.0, -2.0, "diff", 0.0)
    assert (lo, hi) == (-7.0, -5.0)


def test_land_mask_half_rule():
    el = xr.DataArray(np.array([[1, 1, 0, 0], [1, 0, 0, 0]], bool), dims=("latitude", "longitude"),
                      coords={"latitude": [0.0, 0.1], "longitude": [0.0, 0.1, 0.2, 0.3]})
    m = land_mask([0.05], [0.05, 0.25], el)              # 0.1-wide cells of a coarse grid
    assert m.tolist() == [[True, False]]


def test_decide_shared_bias_and_two_of_four():
    rows = []
    for k in range(5):
        for met in ["sd_dtmin", "thaw_days", "coldest_night", "mean_tmin"]:
            out = (met == "coldest_night") or (k == 0 and met in ("sd_dtmin", "thaw_days")) or (k == 1 and met == "mean_tmin")
            rows.append({"region": "r", "product": "P", "model": f"m{k}", "metric": met, "outside": out})
    per, m = decide(pd.DataFrame(rows))
    m = m.set_index("model")
    assert per[per.metric == "coldest_night"].shared_bias.all()          # 5 of 5 outside -> shared, not counted
    assert m.loc["m0", "excluded"] and not m.loc["m1", "excluded"]       # m1: own 1 + shared 1 -> kept
