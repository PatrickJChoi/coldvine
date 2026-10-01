"""Bud cold-hardiness models: NYUS.1 (Kovaleski et al. 2023) and WAUS.2 (Ferguson et al. 2011, 2014).

Both are daily models driven by a dormant season of daily temperatures. Arrays may carry extra trailing axes
(e.g. grid cells): the time axis is always axis 0 and each day is computed for all cells at once.

NYUS.1 follows the authors' published R code (github.com/apkovaleski/NYUS.1_CHmodel, NYUS.1_*.Rmd; the same logic
in github.com/apkovaleski/VitisPhenology, VitisPhenology_functions.r):
- inputs per day: MaxC, MinC and the day's mean of cumulative chill portions (Dynamic model, hourly
  temperatures, accumulated from 1 August);
- the season runs 1 September to 31 May; CH starts at -n on the first day;
- acclimation moves CH along a log-logistic curve towards CHmax, looked up on a time grid of 0.1 to 500 days;
- deacclimation adds kdeacc * Psi, with kdeacc the mean of the rates at MaxC and MinC (rates at or below 0 degC
  count as zero).
Parameter names are the code's; the paper's names (Table 2) are given in NYUS1Params.

WAUS.2 follows the implementation in NYUS.1_CHmodel/Figures.Rmd (theta applied to both deacclimation terms),
driven by daily mean temperature; see waus2_season.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from coldvine.chill import dynamic_model


@dataclass(frozen=True)
class NYUS1Params:
    """NYUS.1 parameters. Paper (Kovaleski et al. 2023, Table 2) name in brackets."""
    tliml: float          # [T_th,low]  degC
    tlimh: float          # [T_th,high] degC
    tlimb: float          # [b]  slope of the chill response (shared by T_th and Psi_deacc)
    tlime: float          # [c]  chill portions at the inflection point
    m: float              # [-CH_abs max] degC (positive number)
    n: float              # [-CH_bud set] degC (positive number)
    b: float              # [g]  slope of the artificial-time curve (negative)
    c: float              # [h]  intercept of the artificial-time curve
    kdeacc: float         # [k_deacc,max] degC per day
    a: float              # [a]  shape of the deacclimation-rate curve
    slp: float            # [d]
    int_: float           # [f]
    Tmax: float = 40.0    # degC where the deacclimation rate reaches zero (fixed in the paper)
    Topt: float = 25.0    # degC of the maximum deacclimation rate (fixed in the paper)


# LT50 rows: Kovaleski et al. 2023, Table 2 (identical in VitisPhenology parms table).
# LT10 / LT90 rows: VitisPhenology repository (Campos-Arguedas et al. 2026), parms table of
# "VitisPhenology_NYUS.1 Model_data process and figure prep.Rmd"; used with the authors' permission.
NYUS1 = {
    ("Concord", 50): NYUS1Params(0, 12, 8, 66, 31, 6, -2.1, 24, 1.9, 3.5, 3, 5),
    ("Concord", 10): NYUS1Params(0, 10, 11, 66, 28, 6, -2.3, 24, 1.9, 3.5, 3, 4),
    ("Concord", 90): NYUS1Params(0, 12, 8, 66, 33, 6, -2.2, 24, 1.9, 4.0, 2, 4),
    ("Cabernet Sauvignon", 50): NYUS1Params(0, 8, 7, 66, 23, 6, -2.2, 22, 1.8, 5.0, 6, 3),
    ("Cabernet Sauvignon", 10): NYUS1Params(0, 6, 6, 66, 22, 6, -1.7, 14, 1.7, 4.0, 7, 3),
    ("Cabernet Sauvignon", 90): NYUS1Params(0, 10, 6, 66, 25, 6, -1.9, 24, 1.7, 5.0, 4, 3),
    ("Riesling", 50): NYUS1Params(0, 12, 7, 66, 26, 6, -1.9, 24, 2.2, 5.0, 3, 4),
    ("Riesling", 10): NYUS1Params(0, 10, 6, 66, 24, 6, -2.0, 14, 2.2, 5.0, 3, 5),
    ("Riesling", 90): NYUS1Params(0, 14, 10, 66, 29, 6, -1.9, 24, 2.0, 5.0, 2, 5),
}

_TIME = np.round(np.arange(1, 5001) * 0.1, 1)            # R: seq(0.1, 500, 0.1)


def _resp(time: np.ndarray, p: NYUS1Params) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(p.b * (np.log(time) - np.log(p.c))))


def _deriv(time: np.ndarray, p: NYUS1Params) -> np.ndarray:
    e = np.exp(p.b * (np.log(time) - np.log(p.c)))
    return (e * (-p.b / time)) / (1.0 + e) ** 2


def nyus1_kdeacc(maxc, minc, p: NYUS1Params) -> np.ndarray:
    """Daily deacclimation rate before the chill modulation (degC/day)."""
    def k(T):
        x = (p.Tmax - np.asarray(T, float)) / (p.Tmax - p.Topt)
        with np.errstate(invalid="ignore"):
            r = p.kdeacc * x ** p.a * np.exp(p.a * (1 - x))
        return np.where(np.isfinite(r) & (r > 0), r, 0.0)
    maxc, minc = np.asarray(maxc, float), np.asarray(minc, float)
    both = (maxc > 0) & (minc > 0)
    only_max = (maxc > 0) & (minc <= 0)
    return np.where(both, (k(maxc) + k(minc)) / 2, np.where(only_max, k(maxc) / 2, 0.0))


def nyus1_season(maxc, minc, portions, p: NYUS1Params) -> np.ndarray:
    """Predicted bud cold hardiness (degC) for each day of one season (1 Sep - 31 May, time on axis 0).

    `portions` is the day's mean of cumulative chill portions since 1 August. Returns CH with the same shape."""
    if p.b >= 0:
        raise ValueError("NYUS.1 expects a negative slope b (g in the paper)")
    maxc, minc, P = (np.asarray(x, float) for x in (maxc, minc, portions))
    with np.errstate(divide="ignore", over="ignore"):
        logP = np.log(P)
        tlim = p.tliml + (p.tlimh - p.tliml) / (1 + np.exp(p.tlimb * (logP - np.log(p.tlime))))
        psi = 1 / (1 + np.exp(-p.tlimb * (logP - np.log(p.tlime))))
    deacc = psi * nyus1_kdeacc(maxc, minc, p)
    resp, deriv = _resp(_TIME, p), _deriv(_TIME, p)          # resp increases with time when b < 0
    ch = np.empty_like(maxc)
    ch[0] = -p.n
    for u in range(1, maxc.shape[0]):
        cold = minc[u] < tlim[u]
        with np.errstate(divide="ignore", invalid="ignore"):
            chmax = np.where(cold, -(p.n + (p.m - p.n) / (1 + np.exp(-p.slp * (np.log(-minc[u] + tlim[u]) - np.log(p.int_))))), -p.n)
            lev = np.where(cold, np.minimum(ch[u - 1] / chmax, 1.0), 1.0)
        # nearest grid value of resp to lev (ties -> smaller time), as in the R code's which(... == min)
        i = np.clip(np.searchsorted(resp, lev), 1, len(resp) - 1)
        j = np.where(np.abs(lev - resp[i - 1]) <= np.abs(lev - resp[i]), i - 1, i)
        acc = (chmax + p.n) * (0.001 + deriv[j])
        ch[u] = ch[u - 1] + acc + deacc[u]
    return ch


@dataclass(frozen=True)
class WAUS2Params:
    """WAUS.2 parameters (Ferguson et al. 2014, Table 4; North et al. 2021, Table 5)."""
    Tth_endo: float
    Tth_eco: float
    ka_endo: float
    kd_endo: float
    ka_eco: float
    kd_eco: float
    Hc_initial: float
    Hc_max: float
    Hc_min: float
    theta: float
    EDB: float


# Ferguson et al. 2014, Table 4 (opened), and North, Workmaster & Atucha 2021, Table 5 (opened).
WAUS2 = {
    "Concord": WAUS2Params(13, 3, 0.12, 0.02, 0.10, 0.10, -12.8, -29.5, -2.5, 3, -600),
    "Sunbelt": WAUS2Params(14, 3, 0.10, 0.06, 0.10, 0.12, -11.8, -29.1, -2.5, 1.5, -400),
    "Cabernet Sauvignon": WAUS2Params(13, 5, 0.12, 0.08, 0.10, 0.10, -10.3, -25.1, -1.2, 7, -700),
    "Riesling": WAUS2Params(12, 5, 0.14, 0.02, 0.10, 0.12, -12.6, -26.1, -1.2, 7, -700),
    "Brianna": WAUS2Params(9, 1, 0.10, 0.10, 0.02, 0.16, -11.0, -29.9, -9.0, 7, -600),
    "Frontenac": WAUS2Params(12, 1, 0.08, 0.10, 0.06, 0.20, -10.5, -30.6, -10.5, 1.5, -300),
    "La Crescent": WAUS2Params(11, 0, 0.08, 0.10, 0.06, 0.14, -9.6, -30.3, -9.6, 3, -600),
    "Marquette": WAUS2Params(13, -1, 0.06, 0.04, 0.06, 0.10, -11.5, -29.3, -10.2, 7, -600),
    "Petite Pearl": WAUS2Params(15, 0, 0.04, 0.10, 0.08, 0.18, -11.4, -28.9, -11.4, 1, -600),
}

# Exponents fixed in the NYUS.1 authors' per-cultivar files (NYUS.1_Concord.Rmd and NYUS.1_Riesling.Rmd): the
# pre-registered WAUS.2 sensitivity run (amendment 1, section 2) uses them for every WAUS.2 run.
WAUS2_FIXED_THETA = {"theta_endo": 1.0, "theta_eco": 7.0}


def waus2_season(tmean, p: WAUS2Params, theta_endo: float | None = None, theta_eco: float | None = None) -> np.ndarray:
    """WAUS.2 cold hardiness (degC) for each day of one season (time on axis 0), from daily mean temperature.

    As implemented in NYUS.1_CHmodel/Figures.Rmd: the model starts on the first day with Tmean < Tth_endo (at the
    earliest the second day); before that CH = Hc_initial. Chilling degree-days below 10 degC accumulate from the
    start day (EDB); while EDB > the ecodormancy boundary the endodormant rates apply, afterwards the ecodormant
    ones. theta_endo/theta_eco default to p.theta (Figures.Rmd; the registered form); the per-cultivar analysis
    files of NYUS.1 used 1 and 7 instead (WAUS2_FIXED_THETA, the sensitivity run)."""
    T = np.asarray(tmean, float)
    te = p.theta if theta_endo is None else theta_endo
    tc = p.theta if theta_eco is None else theta_eco
    below = T < p.Tth_endo
    start = np.where(below.any(axis=0), below.argmax(axis=0), T.shape[0])
    start = np.maximum(start, 1)
    idx = np.arange(T.shape[0]).reshape((-1,) + (1,) * (T.ndim - 1))
    active = idx >= start
    edb = np.cumsum(np.where(active & (T <= 10), T - 10, 0.0), axis=0)
    endo = edb >= p.EDB             # R: DD*endo set to 0 where EDB < boundary
    eco = edb <= p.EDB              # R: DD*eco set to 0 where EDB > boundary
    dd_endo, dd_eco = T - p.Tth_endo, T - p.Tth_eco
    ddc_endo = np.where(endo & (dd_endo < 0), dd_endo, 0.0)
    ddh_endo = np.where(endo & (dd_endo > 0), dd_endo, 0.0)
    ddc_eco = np.where(eco & (dd_eco < 0), dd_eco, 0.0)
    ddh_eco = np.where(eco & (dd_eco > 0), dd_eco, 0.0)
    ch = np.full(T.shape, p.Hc_initial, float)
    span = p.Hc_min - p.Hc_max
    for i in range(1, T.shape[0]):
        prev = ch[i - 1]
        frac = (prev - p.Hc_max) / span
        step = ((ddc_endo[i] * p.ka_endo + ddc_eco[i] * p.ka_eco) * (1 - (p.Hc_min - prev) / span)
                + ddh_endo[i] * p.kd_endo * (1 - frac ** te)
                + ddh_eco[i] * p.kd_eco * (1 - frac ** tc))
        ch[i] = np.where(active[i], prev + step, prev)
    return ch


def daily_inputs(hourly: pd.Series, first_month: int = 8) -> pd.DataFrame:
    """Daily model inputs from hourly temperature (degC; DatetimeIndex in local time, whole days), as in the NYUS.1
    authors' code: MaxC, MinC, the day's mean of the chill portions accumulated hourly from the start of each
    season (1 August; Dynamic model), Tmean = (MaxC + MinC) / 2 (the WAUS.2 input), and the season label (year of
    the spring)."""
    t = pd.Series(hourly, dtype=float)
    season = t.index.year + (t.index.month >= first_month)
    portions = t.groupby(season).transform(lambda x: pd.Series(dynamic_model(x.to_numpy()), index=x.index))
    d = pd.DataFrame({"T": t.to_numpy(), "P": portions.to_numpy(), "season": season}, index=t.index)
    out = d.groupby(t.index.normalize()).agg(MaxC=("T", "max"), MinC=("T", "min"), Portions=("P", "mean"),
                                             season=("season", "first"))
    out["Tmean"] = (out.MaxC + out.MinC) / 2
    out.index.name = "Date"
    return out
