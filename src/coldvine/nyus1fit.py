"""NYUS.1 grid search with the authors' protocol, as registered in Amendment 2, section 3 (V. amurensis).

The search evaluates every parameter combination of a grid (10,160,640 for the registered grid) on daily inputs
(MaxC, MinC, chill portions; season from 1 August, CH = -n on 1 August) and keeps, for each data version and each
set of fitting winters, the combination with the lowest RMSE between predicted and observed per-date values; ties
go to the lowest mean per-winter RMSE, then to the first combination in grid order (b, c outermost, then tliml,
tlimh, tlimb, kdeacc, a, slp, int_).

`simulate_block` runs NYUS.1 for all combinations sharing (b, c) at once; it reproduces
coldvine.hardiness.nyus1_season step for step (same expressions, same nearest-grid lookup), which the tests check.
Fixed values (authors' code): tlime 66 chill portions, n 6, Topt 25, Tmax 40, acclimation constant 0.001; m from
the fitting data (m_from).
"""
from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np

from coldvine.hardiness import _TIME, NYUS1Params, _deriv, _resp, nyus1_kdeacc

TLIME, N_FIX = 66.0, 6.0
INNER = ("tliml", "tlimh", "tlimb", "kdeacc", "a", "slp", "int_")
ORDER = ("b", "c") + INNER


def _r(x):
    return [round(float(v), 1) for v in x]


GRID = {"tliml": _r([-6, -4, -2, 0]), "tlimh": _r([6, 8, 10, 12, 14]), "tlimb": _r(range(6, 12)),
        "b": _r(np.arange(-2.3, -1.65, 0.1)), "c": _r(range(12, 25, 2)), "kdeacc": _r(np.arange(1.3, 3.05, 0.1)),
        "a": _r([3.5, 4, 4.5, 5]), "slp": _r(range(2, 8)), "int_": _r([2, 3, 4, 5])}
STEP = {"tliml": 2, "tlimh": 2, "tlimb": 1, "b": 0.1, "c": 2, "kdeacc": 0.1, "a": 0.5, "slp": 1, "int_": 1}
# the authors' original ranges (k_deacc: 1.3-2.4 over Concord, Cabernet Sauvignon and Riesling)
ORIGINAL = {"tliml": (-6, 0), "tlimh": (6, 14), "tlimb": (6, 11), "b": (-2.3, -1.7), "c": (12, 24),
            "kdeacc": (1.3, 2.4), "a": (3.5, 5), "slp": (2, 7), "int_": (2, 5)}


def grid_size(grid: dict) -> int:
    return math.prod(len(grid[k]) for k in ORDER)


def m_from(values) -> float:
    """m = |floor(mean of the 15 most negative values)| (authors' code)."""
    v = np.sort(np.asarray(values, float))[:15]
    return float(abs(math.floor(v.mean())))


def params(combo: dict, m: float) -> NYUS1Params:
    return NYUS1Params(combo["tliml"], combo["tlimh"], combo["tlimb"], TLIME, m, N_FIX, combo["b"], combo["c"],
                       combo["kdeacc"], combo["a"], combo["slp"], combo["int_"])


@dataclass
class Winter:
    """Daily inputs from 1 August to the last needed day, and the observations of each data version:
    obs[v] = (day indices, observed values); a day may repeat (one value per accession)."""
    maxc: np.ndarray
    minc: np.ndarray
    portions: np.ndarray
    obs: list


def simulate_block(b: float, c: float, inner: dict, m: float, winters: list[Winter]) -> np.ndarray:
    """SSE[version, winter, combination] for all inner combinations at (b, c), combinations in C order of INNER."""
    sizes = [len(inner[k]) for k in INNER]
    idx = np.indices(sizes).reshape(len(sizes), -1)
    g = {k: np.asarray(inner[k], float) for k in INNER}
    n_tl = sizes[0] * sizes[1] * sizes[2]
    tl_idx = (idx[0] * sizes[1] + idx[1]) * sizes[2] + idx[2]            # (tliml, tlimh, tlimb)
    tb_idx = idx[2]
    kd_idx = idx[3] * sizes[4] + idx[4]                                  # (kdeacc, a)
    si_idx = idx[5] * sizes[6] + idx[6]                                  # (slp, int_)
    n_si = sizes[5] * sizes[6]
    cm_idx = tl_idx * n_si + si_idx
    tl_l, tl_h, tl_b = (np.repeat(np.repeat(g["tliml"], sizes[1]), sizes[2]),
                        np.tile(np.repeat(g["tlimh"], sizes[2]), sizes[0]), np.tile(g["tlimb"], sizes[0] * sizes[1]))
    slp_v, int_v = np.repeat(g["slp"], sizes[6]), np.tile(g["int_"], sizes[5])
    kd_k, kd_a = np.repeat(g["kdeacc"], sizes[4]), np.tile(g["a"], sizes[3])
    ref = NYUS1Params(0, 0, 1, TLIME, m, N_FIX, b, c, 1, 1, 1, 1)
    resp, deriv = _resp(_TIME, ref), _deriv(_TIME, ref)
    N = idx.shape[1]
    nv = len(winters[0].obs)
    sse = np.zeros((nv, len(winters), N))
    for w, W in enumerate(winters):
        maxc, minc, P = (np.asarray(x, float) for x in (W.maxc, W.minc, W.portions))
        with np.errstate(divide="ignore", over="ignore"):
            logP = np.log(P)
            tlim = tl_l + (tl_h - tl_l) / (1 + np.exp(tl_b * (logP[:, None] - np.log(TLIME))))      # day x n_tl
            psi = 1 / (1 + np.exp(-g["tlimb"] * (logP[:, None] - np.log(TLIME))))                 # day x n_tlimb
        kd = np.stack([nyus1_kdeacc(maxc, minc, NYUS1Params(0, 0, 1, TLIME, m, N_FIX, b, c, k, a, 1, 1))
                       for k, a in zip(kd_k, kd_a)], axis=1)                                         # day x n_kd
        cold_t = minc[:, None] < tlim
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            cm = np.where(cold_t[:, :, None],
                          -(N_FIX + (m - N_FIX) / (1 + np.exp(-slp_v * (np.log(-minc[:, None, None] + tlim[:, :, None])
                                                                       - np.log(int_v))))), -N_FIX)
        cm = cm.reshape(len(minc), -1)
        want = {}
        for v, (days, vals) in enumerate(W.obs):
            for d, val in zip(np.asarray(days, int), np.asarray(vals, float)):
                want.setdefault(int(d), []).append((v, val))
        ch = np.full(N, -N_FIX)
        if 0 in want:
            for v, val in want[0]:
                sse[v, w] += (ch - val) ** 2
        for u in range(1, len(minc)):
            cold = cold_t[u][tl_idx]
            chmax = cm[u][cm_idx]
            with np.errstate(divide="ignore", invalid="ignore"):
                lev = np.where(cold, np.minimum(ch / chmax, 1.0), 1.0)
            i = np.clip(np.searchsorted(resp, lev), 1, len(resp) - 1)
            j = np.where(np.abs(lev - resp[i - 1]) <= np.abs(lev - resp[i]), i - 1, i)
            acc = (chmax + N_FIX) * (0.001 + deriv[j])
            ch = ch + acc + psi[u][tb_idx] * kd[u][kd_idx]
            if u in want:
                for v, val in want[u]:
                    sse[v, w] += (ch - val) ** 2
    return sse


def _best(sse: np.ndarray, n: np.ndarray, subset) -> tuple[float, float, int, int]:
    """(pooled RMSE, mean per-winter RMSE, index, number of combinations with that pooled RMSE) of the best
    combination over the winters in `subset`."""
    s = list(subset)
    rmse = np.sqrt(sse[s].sum(axis=0) / n[s].sum())
    meanw = np.mean([np.sqrt(sse[w] / n[w]) for w in s], axis=0)
    cand = np.flatnonzero(rmse == rmse.min())
    mw = meanw[cand]
    k = cand[np.flatnonzero(mw == mw.min())[0]]
    return float(rmse[k]), float(meanw[k]), int(k), len(cand)


def _block_job(args):
    b, c, inner, m, winters, targets, counts = args
    sse = simulate_block(b, c, inner, m, winters)
    return [_best(sse[v], counts[v], subset) for v, subset in targets]


def search(grid: dict, m: float, winters: list[Winter], targets: list[tuple[int, tuple]], workers: int = 8) -> list[dict]:
    """Best combination for each target (version index, fitting-winter subset) over the whole grid."""
    counts = np.array([[len(W.obs[v][1]) for W in winters] for v in range(len(winters[0].obs))], float)
    inner = {k: grid[k] for k in INNER}
    n_inner = math.prod(len(inner[k]) for k in INNER)
    jobs = [(b, c, inner, m, winters, targets, counts) for b in grid["b"] for c in grid["c"]]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_block_job, jobs))
    out = []
    for t in range(len(targets)):
        best = min((res[j][t][0], res[j][t][1], j * n_inner + res[j][t][2]) for j in range(len(jobs)))
        rmse, meanw, flat = best
        j, k = divmod(flat, n_inner)
        b, c = jobs[j][0], jobs[j][1]
        ks = np.unravel_index(k, [len(inner[x]) for x in INNER])
        combo = {"b": b, "c": c, **{x: inner[x][i] for x, i in zip(INNER, ks)}}
        ties = sum(res[jj][t][3] for jj in range(len(jobs)) if res[jj][t][0] == rmse)
        out.append({"combo": combo, "rmse": rmse, "mean_winter_rmse": meanw, "combos_with_equal_rmse": ties})
    return out


def edges(combo: dict, grid: dict) -> dict:
    """Parameters whose best value lies on an edge of the grid: name -> 'low' or 'high'."""
    e = {}
    for k in ORDER:
        if len(grid[k]) > 1 and combo[k] == min(grid[k]):
            e[k] = "low"
        elif len(grid[k]) > 1 and combo[k] == max(grid[k]):
            e[k] = "high"
    return e


def extend(grid: dict, at_edge: dict) -> dict:
    """The grid with each edge parameter's range extended by one step on that side (edge rule, applied once)."""
    g = {k: list(v) for k, v in grid.items()}
    for k, side in at_edge.items():
        new = round((min(g[k]) - STEP[k]) if side == "low" else (max(g[k]) + STEP[k]), 1)
        g[k] = sorted(g[k] + [new])
    return g


def inside_original(combo: dict) -> dict:
    return {k: bool(ORIGINAL[k][0] - 1e-9 <= combo[k] <= ORIGINAL[k][1] + 1e-9) for k in ORDER}
