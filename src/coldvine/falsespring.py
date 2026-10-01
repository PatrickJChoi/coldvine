"""False-spring events and midwinter kill from predicted bud cold hardiness (PREREGISTRATION section 3).

Per season (days on axis 0; trailing axes such as grid cells are computed together):
- deacclimation onset: the day after the season's most negative predicted LT50;
- predicted budbreak: the first day on or after onset on which the projected LT50 reaches the cultivar's
  budbreak threshold (Campos-Arguedas et al. 2026: +10 degC for Cabernet Sauvignon and Riesling, +5 degC for
  Concord, BBCH 07; their thresholds come from Kovaleski et al. 2018);
- damage threshold on each day: the predicted hardiness at the damage level (LT10/LT50/LT90), but never less
  hardy than the green-tissue minimum (Campos-Arguedas et al. 2026, after Gardea 1987: -0.82, -1.2, -1.6 degC);
- false-spring event day: on or after onset (and on or after `from_day`, e.g. an uncovering date), with daily
  Tmin below the damage threshold; consecutive event days form one event. The post-budbreak window runs to the
  end of the season (amendment 1: post_days=None); `post_days` is kept for sensitivity runs;
- midwinter kill day: before onset, Tmin below the predicted LT50.

Hybrid group (WAUS.2 refit): no budbreak rule can be applied (predictions never become less hardy than the
least-hardy observed LT50, -9 to -11.4 degC), so budbreak_ch=None and only dormant-bud false springs are counted.
They are a lower bound and carry HYBRID_LABEL wherever they appear (amendment 1, section 5).
WAUS.2 sensitivity runs for Concord and Sunbelt use Ferguson et al. 2014's budbreak rule (WAUS2_BUDBREAK_HC).

These functions only count; whether they may be run on study-region weather is governed by coldvine.firewall.
"""
from __future__ import annotations

import numpy as np

BUDBREAK_CH = {"Concord": 5.0, "Cabernet Sauvignon": 10.0, "Riesling": 10.0}
GREEN_CAP = {10: -0.82, 50: -1.2, 90: -1.6}
WAUS2_BUDBREAK_HC = {"Concord": -6.4, "Sunbelt": -6.4}     # Ferguson et al. 2014: H_c >= -6.4 degC (V. labruscana)
HYBRID_LABEL = "dormant-bud false springs (lower bound)"


def _runs(mask: np.ndarray) -> np.ndarray:
    """Number of runs of consecutive True values along axis 0."""
    m = mask.astype(int)
    starts = (m[0] == 1).astype(int) + ((m[1:] == 1) & (m[:-1] == 0)).sum(axis=0)
    return starts


def season_events(tmin, ch50, ch_level, level: int, budbreak_ch: float | None, post_days: int | None = None,
                  from_day: int = 0) -> dict:
    """Counts for one season. tmin, ch50 (LT50 projection) and ch_level (damage level) share shape (days, ...).
    budbreak_ch=None: no budbreak rule (budbreak -1; events counted from onset to the end of the season)."""
    tmin, ch50, chl = (np.asarray(x, float) for x in (tmin, ch50, ch_level))
    nd = tmin.shape[0]
    day = np.arange(nd).reshape((-1,) + (1,) * (tmin.ndim - 1))
    onset = ch50.argmin(axis=0) + 1
    after = day >= onset
    reached = after & (ch50 >= (np.inf if budbreak_ch is None else budbreak_ch))
    has_bb = reached.any(axis=0)
    budbreak = np.where(has_bb, reached.argmax(axis=0), -1)
    window = after & (day >= from_day)
    if post_days is not None:
        window &= ~has_bb | (day < budbreak + post_days)
    threshold = np.minimum(chl, GREEN_CAP[level])
    event_day = window & (tmin < threshold)
    kill_day = (day < onset) & (tmin < ch50)
    return {"onset": onset, "budbreak": budbreak, "event_days": event_day.sum(axis=0), "events": _runs(event_day),
            "false_spring": event_day.any(axis=0), "midwinter_kill_days": kill_day.sum(axis=0),
            "midwinter_kill": kill_day.any(axis=0)}
