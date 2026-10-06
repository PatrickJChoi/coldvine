import numpy as np
from coldvine.hardiness import nyus1_season
from coldvine.nyus1fit import (GRID, INNER, Winter, _best, edges, extend, grid_size, inside_original, m_from,
                               params, search, simulate_block)

SMALL = {"tliml": [-6.0, 0.0], "tlimh": [6.0, 12.0], "tlimb": [7.0, 10.0], "b": [-2.1, -1.8], "c": [14.0, 22.0],
         "kdeacc": [1.5, 2.6], "a": [3.5, 5.0], "slp": [3.0, 6.0], "int_": [2.0, 5.0]}


def _winter(seed, days=260):
    rng = np.random.default_rng(seed)
    t = np.arange(days)
    mean = 18 - 26 * np.sin(np.pi * t / 330) + rng.normal(0, 4, days)
    maxc, minc = mean + 5 + rng.uniform(0, 4, days), mean - 5 - rng.uniform(0, 4, days)
    portions = np.concatenate([[0.0] * 20, np.cumsum(rng.uniform(0, 0.6, days - 20))])
    obs_days = np.arange(100, days, 15)
    vals = -20 + rng.normal(0, 3, len(obs_days))
    two = (np.repeat(obs_days, 2), np.repeat(vals, 2) + np.tile([-1.0, 1.0], len(obs_days)))
    return Winter(maxc, minc, portions, [(obs_days, vals), two])


def test_simulate_block_matches_reference_for_every_combination():
    winters = [_winter(1), _winter(2, 240)]
    m = 30.0
    inner = {k: SMALL[k] for k in INNER}
    for b in SMALL["b"]:
        for c in SMALL["c"]:
            sse = simulate_block(b, c, inner, m, winters)
            idx = np.indices([len(inner[k]) for k in INNER]).reshape(len(INNER), -1)
            for n in range(idx.shape[1]):
                combo = {"b": b, "c": c, **{k: inner[k][idx[i, n]] for i, k in enumerate(INNER)}}
                p = params(combo, m)
                for w, W in enumerate(winters):
                    ch = nyus1_season(W.maxc, W.minc, W.portions, p)
                    for v, (days, vals) in enumerate(W.obs):
                        assert np.isclose(sse[v, w, n], ((ch[days] - vals) ** 2).sum(), rtol=0, atol=1e-9)


def test_search_picks_the_reference_minimum():
    winters = [_winter(3), _winter(4)]
    m = 28.0
    best = search(SMALL, m, winters, [(0, (0, 1)), (0, (1,))], workers=2)
    for t, subset in enumerate([(0, 1), (1,)]):
        found = []
        for b in SMALL["b"]:
            for c in SMALL["c"]:
                inner = {k: SMALL[k] for k in INNER}
                idx = np.indices([len(inner[k]) for k in INNER]).reshape(len(INNER), -1)
                for n in range(idx.shape[1]):
                    combo = {"b": b, "c": c, **{k: inner[k][idx[i, n]] for i, k in enumerate(INNER)}}
                    p = params(combo, m)
                    sse = sum(((nyus1_season(winters[w].maxc, winters[w].minc, winters[w].portions, p)[winters[w].obs[0][0]]
                                - winters[w].obs[0][1]) ** 2).sum() for w in subset)
                    cnt = sum(len(winters[w].obs[0][1]) for w in subset)
                    found.append((np.sqrt(sse / cnt), combo))
        r, combo = min(found, key=lambda x: x[0])
        assert np.isclose(best[t]["rmse"], r, atol=1e-12)
        assert np.isclose(min(x[0] for x in found if x[1] == best[t]["combo"]), r, atol=1e-12)


def test_ties_go_to_lower_mean_winter_rmse_then_grid_order():
    sse = np.array([[2.5, 4.0, 5.0, 1.0], [2.5, 1.0, 0.0, 4.0]])     # two winters, four combinations
    n = np.array([1.0, 1.0])
    r, mw, k, ties = _best(sse, n, (0, 1))
    assert ties == 4 and k == 2                                       # pooled RMSE all equal; combo 2: lowest mean
    sse2 = np.array([[4.0, 1.0, 4.0], [1.0, 4.0, 1.0]])
    assert _best(sse2, n, (0, 1))[2] == 0                             # full tie -> first in grid order


def test_m_edges_extend_and_original_ranges():
    assert m_from([-30.2] * 15 + [-10] * 5) == 31.0
    assert grid_size(GRID) == 10_160_640
    combo = {"b": -1.7, "c": 18, "tliml": -6, "tlimh": 10, "tlimb": 8, "kdeacc": 3.0, "a": 4, "slp": 5, "int_": 3}
    e = edges(combo, GRID)
    assert e == {"b": "high", "tliml": "low", "kdeacc": "high"}
    g = extend(GRID, e)
    assert g["b"][-1] == -1.6 and g["tliml"][0] == -8 and g["kdeacc"][-1] == 3.1 and g["c"] == GRID["c"]
    io = inside_original(combo)
    assert io["kdeacc"] is False and io["b"] is True
