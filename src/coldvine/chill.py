"""Winter chill: Chill Portions from the Dynamic Model (Fishman et al. 1987a,b; Erez et al. 1990).

Transcribed from chillR's Dynamic_Model (Luedeling; chillR 0.77, R/temp_models.R, GPL-3), the implementation
used by NYUS.1 and by the VitisPhenology analysis. Temperatures are converted with TK = T + 273, as in chillR.
Hours run along axis 0; any trailing axes (e.g. grid cells) are computed together.
"""
from __future__ import annotations

import numpy as np

E0, E1, A0, A1, SLOPE, TF = 4153.5, 12888.8, 139500.0, 2.567e18, 1.6, 277.0


def dynamic_model(hour_temp, cumulative: bool = True) -> np.ndarray:
    """Chill portions from hourly temperatures (degC): cumulative from the first hour, or per hour."""
    T = np.asarray(hour_temp, float)
    TK = T + 273.0
    aa, ee = A0 / A1, E1 - E0
    with np.errstate(over="ignore"):
        sr = np.exp(SLOPE * TF * (TK - TF) / TK)
        xi = np.where(np.isinf(sr), 1.0, sr / (1 + sr))
    xs = aa * np.exp(ee / TK)
    eak1 = np.exp(-A1 * np.exp(-E1 / TK))
    x = np.zeros_like(TK)
    for l in range(1, TK.shape[0]):
        s = x[l - 1]
        if l >= 2:
            s = np.where(x[l - 1] >= 1, s * (1 - xi[l - 2]), s)
        x[l] = xs[l - 1] - (xs[l - 1] - s) * eak1[l - 1]
    delta = np.zeros_like(TK)
    delta[1:] = np.where(x[1:] >= 1, x[1:] * xi[:-1], 0.0)
    return np.cumsum(delta, axis=0) if cumulative else delta
