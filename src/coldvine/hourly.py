"""Hourly temperatures from daily Tmin/Tmax, and rescaling of real hourly traces.

- `daylength` and `make_hourly_temps` transcribe chillR's functions of the same names (Luedeling; chillR 0.77,
  R/daylength.R and R/make_hourly_temps.R, GPL-3): sine warming from sunrise, logarithmic cooling after sunset
  (Linvill 1990), sunrise and sunset from Spencer (1971) and Almorox et al. (2005). Hours are in local solar time
  (solar noon at 12:00), as in chillR.
- `rescale_hourly` fits each day's real hourly trace to new daily minimum and maximum values (PREREGISTRATION
  section 5b: used for the station-corrected and QDM series).
"""
from __future__ import annotations

import numpy as np


def daylength(latitude: float, jday) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(sunrise, sunset, daylength) in hours; polar night: -99, -99, 0; polar day: 99, 99, 24 (chillR)."""
    j = np.asarray(jday, float)
    g = 2 * np.pi / 365 * (j - 1)
    delta = 180 / np.pi * (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
                           + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    cosw = ((np.sin(-0.8333 / 360 * 2 * np.pi) - np.sin(latitude / 360 * 2 * np.pi) * np.sin(delta / 360 * 2 * np.pi))
            / (np.cos(latitude / 360 * 2 * np.pi) * np.cos(delta / 360 * 2 * np.pi)))
    normal = (cosw >= -1) & (cosw <= 1)
    w = np.arccos(np.clip(cosw, -1, 1)) / (15 / 360 * 2 * np.pi)
    sunrise = np.where(normal, 12 - w, -99.0)
    sunset = np.where(normal, 12 + w, -99.0)
    length = sunset - sunrise
    length = np.where(cosw > 1, 0.0, np.where(cosw < -1, 24.0, length))
    sunrise = np.where(length == 24, 99.0, sunrise)
    sunset = np.where(length == 24, 99.0, sunset)
    return sunrise, sunset, length


def make_hourly_temps(latitude: float, tmin, tmax, jday) -> np.ndarray:
    """Hourly temperatures (days x 24, hours 0-23) for consecutive days with no missing values (chillR)."""
    tmin, tmax, jday = (np.asarray(v, float) for v in (tmin, tmax, jday))
    nd = len(tmin)
    sr, ss, dl = daylength(latitude, np.r_[jday[0] - 1, jday, jday[-1] + 1])
    sr = np.where(sr == 99, 0.0, np.where(sr == -99, 12.0, sr))
    ss = np.where(ss == 99, 24.0, np.where(ss == -99, 12.0, ss))
    sunrise, sunset, length = sr[1:-1], ss[1:-1], dl[1:-1]
    prev_sunset, next_sunrise = ss[:-2], sr[2:]
    prev_max = np.r_[np.nan, tmax[:-1]]
    prev_min = np.r_[np.nan, tmin[:-1]]
    next_min = np.r_[tmin[1:], np.nan]
    tsunset = tmin + (tmax - tmin) * np.sin(np.pi * (sunset - sunrise) / (length + 4))
    prev_tsunset = prev_min + (prev_max - prev_min) * np.sin(np.pi * length / (length + 4))
    out = np.full((nd, 24), np.nan)
    idx = np.arange(nd)
    with np.errstate(divide="ignore", invalid="ignore"):
        for h in range(24):
            no_rs = np.isin(length, (0, 24, -99))
            out[no_rs, h] = ((tmax + tmin) / 2)[no_rs]
            morn = (h <= sunrise) & (idx > 0)                     # no temperatures before sunrise on day 1
            day = (h > sunrise) & (h <= sunset)
            eve = (h >= sunset) & (idx < nd - 1)                  # none after sunset on the last day
            out[morn, h] = (prev_tsunset - (prev_tsunset - tmin) / np.log(np.maximum(1, 24 - (prev_sunset - sunrise)))
                            * np.log(h + 24 - prev_sunset + 1))[morn]
            out[day, h] = (tmin + (tmax - tmin) * np.sin(np.pi * (h - sunrise) / (length + 4)))[day]
            out[eve, h] = (tsunset - (tsunset - next_min) / np.log(24 - (sunset - next_sunrise) + 1)
                           * np.log(h - sunset + 1))[eve]
    out[0] = np.where(np.isnan(out[0]), tmin[0], out[0])
    out[-1] = np.where(np.isnan(out[-1]), tmin[-1], out[-1])
    return out


def rescale_hourly(hourly, new_min, new_max) -> np.ndarray:
    """Linearly rescale each day's hourly trace (days x 24 [x cells]) to new daily minimum and maximum.
    A flat day (max == min) is shifted instead."""
    h = np.asarray(hourly, float)
    lo, hi = h.min(axis=1, keepdims=True), h.max(axis=1, keepdims=True)
    nmin, nmax = np.expand_dims(np.asarray(new_min, float), 1), np.expand_dims(np.asarray(new_max, float), 1)
    span = hi - lo
    with np.errstate(divide="ignore", invalid="ignore"):
        scaled = nmin + (h - lo) / span * (nmax - nmin)
    return np.where(span > 0, scaled, h - lo + (nmin + nmax) / 2)
