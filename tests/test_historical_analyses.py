import numpy as np
import pandas as pd
from historical_analyses import (ame_by_cultivar, ame_logit, ha2_verdict, verdict_effect, wmo_53_ok,
                                 wvi_from_daily)


def _panel(seed=0, beta=(-2.0, 0.8, -0.3), slopes=None):
    rng = np.random.default_rng(seed)
    rows = []
    for region in ["a", "b"]:
        for season in range(1951, 2011):
            shared = rng.normal(0, 1)
            for cell in range(8):
                w = shared + rng.normal(0, 0.5)
                m = rng.normal(0, 1)
                for cv, sl in (slopes or {"Concord": beta[1]}).items():
                    p = 1 / (1 + np.exp(-(beta[0] + sl * w + beta[2] * m)))
                    rows.append({"region": region, "season": season, "cell": cell, "wvi": w, "mdst": m,
                                 "cultivar": cv, "y": rng.random() < p})
    return pd.DataFrame(rows)


def test_ame_logit_recovers_a_positive_effect():
    d = _panel()
    r = ame_logit(d, "y")
    assert r["ame_per_sd_wvi"] > 0 and r["ci_lo"] > 0 and r["clusters"] == 120
    assert r["ci_lo"] < r["ame_per_sd_wvi"] < r["ci_hi"]


def test_ame_by_cultivar_contrast_sign():
    d = _panel(slopes={"Concord": 1.0, "Cabernet Sauvignon": 0.2, "Riesling": 0.2})
    r = {x["quantity"]: x for x in ame_by_cultivar(d)["rows"]}
    assert r["Concord - Cabernet Sauvignon"]["estimate"] > 0 and r["Concord - Riesling"]["ci_lo"] > 0
    assert np.isclose(r["Concord - Riesling"]["estimate"],
                      r["AME Concord"]["estimate"] - r["AME Riesling"]["estimate"])


def test_rules():
    assert verdict_effect(0.08, 0.06, 0.1, 0.05) == "supported"
    assert verdict_effect(0.01, -0.01, 0.03, 0.05) == "refuted"
    assert verdict_effect(0.04, 0.01, 0.07, 0.05) == "inconclusive"
    t = {"slope": -0.001, "slope_lo": -0.002, "slope_hi": 0.0005, "p": 0.3}
    assert ha2_verdict(t, 0.1, 74) == "refuted"
    assert ha2_verdict({"slope": 0.01, "slope_lo": 0.005, "slope_hi": 0.02, "p": 0.01}, 0.1, 74) == "supported"


def test_wmo_and_wvi_windows():
    idx = pd.date_range("2000-12-01", "2001-02-28", freq="D")
    x = pd.Series(np.arange(len(idx), dtype=float), index=idx)
    assert wmo_53_ok(x, [12, 1, 2])
    y = x.copy(); y.iloc[3:7] = np.nan                         # run of 4 missing days
    assert not wmo_53_ok(y, [12, 1, 2])
    z = x.copy(); z.iloc[[1, 5, 9, 13, 17, 21]] = np.nan      # 6 missing days in December
    assert not wmo_53_ok(z, [12, 1, 2])
    w = wvi_from_daily(pd.Series(np.tile([0.0, 2.0], len(idx) // 2 + 1)[:len(idx)], index=idx), "DJF")
    assert list(w.index) == [2001] and w.iloc[0] > 0
