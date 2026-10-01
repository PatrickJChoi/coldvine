"""Covered (buried) vines in Minusinsk: uncovering and covering dates, and the input for the burial sensitivity.

PREREGISTRATION section 3 and amendment 1, section 6. Dormant seasons run 1 August to 31 July and are labelled by
the year of their spring (as in coldvine.lt50.season).
- Uncovering, registered: a fixed date, 15 April (sensitivity 1 and 30 April); secondary, the first day on or after
  1 March that completes 3 consecutive days with daily mean air temperature above 0 degC, evaluated day by day
  without looking ahead (the 3-day run may begin before 1 March); 31 May if never met.
- Burial sensitivity (amendment 1): from the covering date (1 October, 15 October or 1 November) up to the
  uncovering date, the hardiness model is driven by soil temperature (ERA5-Land layer 1) instead of air.

Nothing here computes an outcome; whether these are run on study-region weather is governed by coldvine.firewall.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FIRST_MONTH = 8                       # seasons start on 1 August


def season_date(season: int, month: int, day: int) -> pd.Timestamp:
    """Calendar date of (month, day) within the season labelled by its spring year."""
    return pd.Timestamp(season - 1 if month >= FIRST_MONTH else season, month, day)


def season_start(season: int) -> pd.Timestamp:
    return season_date(season, FIRST_MONTH, 1)


def day_index(season: int, date: pd.Timestamp) -> int:
    """Index of `date` in the season's daily arrays (1 August = 0)."""
    return int((pd.Timestamp(date) - season_start(season)).days)


def run_completion(dates, mask, first, run: int = 3, count_before_first: bool = True):
    """First date on or after `first` that completes `run` consecutive True values of `mask` (daily, consecutive
    dates); None if there is none. Only days up to each evaluated day are used (no look-ahead). If
    count_before_first, days before `first` count toward the run."""
    first = pd.Timestamp(first)
    count = 0
    for day, m in zip(pd.DatetimeIndex(dates), np.asarray(mask, bool)):
        if day < first and not count_before_first:
            continue
        count = count + 1 if m else 0
        if day >= first and count >= run:
            return day
    return None


def condition_uncovering(dates, tmean, first=(3, 1), last=(5, 31), run: int = 3, threshold: float = 0.0) -> pd.Timestamp:
    """Registered condition-based uncovering date for one season: the first day on or after `first` completing
    `run` consecutive days with daily mean above `threshold` (the run may begin earlier); `last` if none by then."""
    dates = pd.DatetimeIndex(dates)
    season = dates[-1].year if dates[-1].month < FIRST_MONTH else dates[-1].year + 1
    d1 = season_date(season, *last)
    day = run_completion(dates, np.asarray(tmean, float) > threshold, season_date(season, *first), run)
    return d1 if day is None or day > d1 else day


def covered(times, season: int, cover: tuple[int, int], uncover: tuple[int, int]) -> np.ndarray:
    """True for timestamps from the covering date (00:00) up to, not including, the uncovering date (00:00)."""
    t = pd.DatetimeIndex(times)
    return np.asarray((t >= season_date(season, *cover)) & (t < season_date(season, *uncover)))


def splice(air, soil, mask) -> np.ndarray:
    """Soil values where `mask` (the vine is covered), air values elsewhere; time on axis 0."""
    air, soil, mask = np.asarray(air, float), np.asarray(soil, float), np.asarray(mask, bool)
    return np.where(mask.reshape((-1,) + (1,) * (air.ndim - 1)), soil, air)
