"""Check the NYUS.1 and WAUS.2 implementations against their source paper (Kovaleski et al. 2023).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\check_models_against_sources.py

Reproduces the paper's error metrics on its own data (github.com/apkovaleski/NYUS.1_CHmodel: Geneva, NY, hourly
NEWA weather and LTE measurements), using the published parameters (NYUS.1: Table 2; WAUS.2: Ferguson et al.
2014, Table 4, run as in the authors' Figures.Rmd). Published targets: Table 2 (RMSE_cal) and Fig. 4 (RMSE_val,
Bias_val = mean(LTE - CH), r, n; RMSE_WA, Bias_WA, r for WAUS.2).

Firewall (PREREGISTRATION section 3): Geneva lies inside the Finger Lakes study box, so the model is run only for
the seasons that have observations and only error metrics are written. No hardiness series and no frost events
are computed or stored. Output: docs/phase4/source_check_nyus1_waus2.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.chill import dynamic_model
from coldvine.hardiness import NYUS1, WAUS2, nyus1_season, waus2_season
from coldvine.lt50 import read_nyus1, season

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "external" / "NYUS.1_CHmodel"
SPLIT = {"Concord": ([2013, 2014, 2017, 2018, 2020], [2015, 2019, 2021]),
         "Cabernet Sauvignon": ([2017, 2018, 2019, 2021], [2016, 2020]),
         "Riesling": ([2013, 2015, 2018, 2019, 2020, 2021], [2014, 2016, 2017])}
PUBLISHED = {  # Table 2 (RMSE_cal) and Fig. 4
    "Concord": dict(rmse_cal=2.09, rmse_val=2.72, bias_val=1.28, r_val=0.92, n_val=113, rmse_wa=4.14, bias_wa=3.12, r_wa=0.88),
    "Cabernet Sauvignon": dict(rmse_cal=1.47, rmse_val=2.27, bias_val=-1.04, r_val=0.92, n_val=69, rmse_wa=3.63, bias_wa=3.03, r_wa=0.92),
    "Riesling": dict(rmse_cal=1.61, rmse_val=2.12, bias_val=-1.46, r_val=0.95, n_val=109, rmse_wa=2.24, bias_wa=1.54, r_wa=0.94),
}


def daily_weather() -> pd.DataFrame:
    """Daily MaxC, MinC, Tmean and mean cumulative chill portions (from 1 Aug, per season), as in NYUS.1_*.Rmd."""
    w = pd.read_csv(SRC / "DataWeather.csv", usecols=["DateTime", "TempC"])
    w["DateTime"] = pd.to_datetime(w["DateTime"], format="%m/%d/%y %H:%M")
    w["season"] = season(w["DateTime"])
    w["Portions"] = w.groupby("season")["TempC"].transform(lambda s: pd.Series(dynamic_model(s.to_numpy()), index=s.index))
    w["Date"] = w.DateTime.dt.normalize()
    d = w.groupby("Date").agg(MaxC=("TempC", "max"), MinC=("TempC", "min"), Portions=("Portions", "mean"),
                              season=("season", "first")).reset_index()
    d["Tmean"] = (d.MaxC + d.MinC) / 2
    return d


def metrics(obs: pd.Series, pred: pd.Series) -> dict:
    e = obs - pred
    return dict(n=int(len(e)), rmse=float(np.sqrt((e ** 2).mean())), bias=float(e.mean()), r=float(np.corrcoef(obs, pred)[0, 1]))


def main():
    wx = daily_weather()
    print("hours with missing TempC:", int(pd.read_csv(SRC / "DataWeather.csv", usecols=["TempC"]).TempC.isna().sum()))
    obs = read_nyus1(SRC / "DataCH_allCVs_allPIs.csv")
    rows = []
    for cv, (cal, val) in SPLIT.items():
        o = obs[obs.Cultivar == cv]
        preds_n1, preds_wa = [], []
        for s in sorted(set(cal) | set(val)):
            ws = wx[wx.season == s]
            sub = ws[ws.Date.dt.month.isin([9, 10, 11, 12, 1, 2, 3, 4, 5])]
            ch = nyus1_season(sub.MaxC.to_numpy(), sub.MinC.to_numpy(), sub.Portions.to_numpy(), NYUS1[(cv, 50)])
            preds_n1.append(pd.DataFrame({"Date": sub.Date.to_numpy(), "CH": ch, "season": s}))
            chw = waus2_season(ws.Tmean.to_numpy(), WAUS2[cv])                   # whole Aug-Jul season, Figures.Rmd
            preds_wa.append(pd.DataFrame({"Date": ws.Date.to_numpy(), "CH": chw, "season": s}))
        n1 = o.merge(pd.concat(preds_n1), on=["Date", "season"])
        wa = o.merge(pd.concat(preds_wa), on=["Date", "season"])
        calmask = n1.season.isin(cal)
        if cv == "Concord":        # NYUS.1_Concord.Rmd: 2019-2020 calibrated on Aug-Dec only
            calmask &= ~((n1.season == 2020) & (n1.Date.dt.month < 8))
        mc, mv, mw = metrics(n1[calmask].LTE, n1[calmask].CH), metrics(n1[n1.season.isin(val)].LTE, n1[n1.season.isin(val)].CH), \
            metrics(wa[wa.season.isin(val)].LTE, wa[wa.season.isin(val)].CH)
        p = PUBLISHED[cv]
        rows.append({"cultivar": cv,
                     "NYUS.1 RMSE_cal": round(mc["rmse"], 2), "published RMSE_cal": p["rmse_cal"],
                     "NYUS.1 RMSE_val": round(mv["rmse"], 2), "published RMSE_val": p["rmse_val"],
                     "NYUS.1 bias_val (LTE-CH)": round(mv["bias"], 2), "published bias_val": p["bias_val"],
                     "NYUS.1 r_val": round(mv["r"], 2), "published r_val": p["r_val"],
                     "n_val": mv["n"], "published n_val": p["n_val"],
                     "WAUS.2 RMSE_val": round(mw["rmse"], 2), "published RMSE_WA": p["rmse_wa"],
                     "WAUS.2 bias_val": round(mw["bias"], 2), "published Bias_WA": p["bias_wa"],
                     "WAUS.2 r_val": round(mw["r"], 2), "published r_WA": p["r_wa"]})
    out = pd.DataFrame(rows)
    (ROOT / "docs" / "phase4").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "docs" / "phase4" / "source_check_nyus1_waus2.csv", index=False)
    pd.set_option("display.width", 250)
    print(out.T.to_string(header=False))


if __name__ == "__main__":
    main()
