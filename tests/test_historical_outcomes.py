import numpy as np
import pandas as pd
from historical_outcomes import season_block, seasons_of


def _hourly(start="2000-08-01", n_days=365, cells=2, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(n_days * 24)
    day = np.repeat(14 - 20 * np.sin(np.pi * np.arange(n_days) / 330) + rng.normal(0, 4, n_days), 24)
    H = (day + 5 * np.sin(2 * np.pi * (t % 24 - 9) / 24))[:, None] + np.arange(cells)[None, :]
    return H, pd.Timestamp(start)


def test_season_block_outputs_and_override_identity():
    H, a = _hourly()
    o = season_block(H, a)
    assert o["wvi"].shape == (2,) and o["mdst"].shape == (2,)
    assert "fs|NYUS.1 Concord LT50" in o and "mk|WAUS.2 Sunbelt LT50" in o
    D = H.reshape(365, 24, -1)
    same = season_block(H, a, D.max(axis=1), D.min(axis=1))
    for k in o:
        assert np.allclose(np.asarray(o[k], float), np.asarray(same[k], float)), k


def test_seasons_of_skips_incomplete_seasons():
    idx = pd.date_range("1950-08-01", "1952-07-31 23:00", freq="h")
    got = [s for s, *_ in seasons_of(idx, np.zeros((len(idx), 1)))]
    assert got == [1951, 1952]
    got2 = [s for s, *_ in seasons_of(idx[5:], np.zeros((len(idx) - 5, 1)))]
    assert got2 == [1952]
