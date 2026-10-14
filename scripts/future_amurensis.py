"""V. amurensis future false springs and midwinter kill: EXPLORATORY (Amendment 2, doi:10.17605/OSF.IO/CWUZH, section 5).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\future_amurensis.py

As registered: the four cold regions only (Finger Lakes, Mountain Grove, Primorsky, Minusinsk); events as for the
NYUS.1 cultivars (amendment 1, section 4): damage threshold = predicted LT50, never less hardy than the green-tissue
minimum (-1.2 degC), post-budbreak window to the end of the season; no budbreak threshold exists, so none is used and
no budbreak date is reported (events counted from deacclimation onset to the end of the season); LT50 only.
Parameters: the registered primary fit (docs/phase5/amurensis_fit.csv; individual parameters poorly identified).
Route: the primary QDM route, station-corrected sites, screened ensembles (Rule A), same code as future_projectA.
Label: "exploratory: V. amurensis, NYUS.1 fitted to two accessions at Geneva". Never pooled with other groups.
Outputs: docs/phase6b/amurensis_future.csv (per model), amurensis_future_summary.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.chill import dynamic_model
from coldvine.config import load_config
from coldvine.falsespring import season_events
from coldvine.hardiness import nyus1_season
from coldvine.hourly import rescale_hourly
from coldvine.nyus1fit import ORDER, params
from coldvine.robust import detrended_sd, product_class, tier
from future_projectA import BASE, PERIODS, SSPS, cell_series, load_box, models, qdm_series, site_baselines

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase6b"
COLD = ["finger_lakes", "mountain_grove", "primorsky", "minusinsk"]
LABEL = "exploratory: V. amurensis, NYUS.1 fitted to two accessions at Geneva"


def amur_params():
    f = pd.read_csv(ROOT / "docs/phase5/amurensis_fit.csv").set_index("version").loc["primary"]
    return params({k: float(f[k]) for k in ORDER}, float(f.m))


def season(H, tx, tn, p) -> tuple[np.ndarray, np.ndarray]:
    nd = H.shape[0] // 24
    D = rescale_hourly(H.reshape(nd, 24, -1), tn, tx)
    mx, mn = D.max(axis=1), D.min(axis=1)
    P = dynamic_model(D.reshape(nd * 24, -1)).reshape(nd, 24, -1).mean(axis=1)
    ch = nyus1_season(mx, mn, P, p)
    e = season_events(mn, ch, ch, 50, None)
    return e["false_spring"], e["midwinter_kill"]


def main():
    warnings.simplefilter("ignore")
    p = amur_params()
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    scr = pd.read_csv(ROOT / "docs/phase6/screening_rule_a.csv")
    screened = {(r, pr): set(g[~g.excluded].model) for (r, pr), g in scr.groupby(["region", "product"])}
    rows = []
    for region in COLD:
        sites = site_baselines(region, regions[region])

        def run(series):
            fs, mk = [], []
            idx = sites[0]["corrected_local"].index
            for s in BASE:
                a, b = pd.Timestamp(s - 1, 8, 1), pd.Timestamp(s, 7, 31)
                sel = (idx >= a) & (idx <= b)
                H = np.column_stack([x["hourly_local"].loc[a:b + pd.Timedelta(hours=23)].to_numpy() for x in sites])
                tx = np.column_stack([q[0][sel] for q in series])
                tn = np.column_stack([q[1][sel] for q in series])
                f, k = season(H, tx, tn, p)
                fs.append(np.mean(f)); mk.append(np.mean(k))        # region value: mean over sites
            return np.array(fs), np.array(mk)

        base = [(x["corrected_local"].tasmax.to_numpy(), x["corrected_local"].tasmin.to_numpy(), 0) for x in sites]
        bfs, bmk = run(base)
        for product, mlist in models().items():
            for model in mlist:
                hist = {v: load_box(product, model, "historical", v, region) for v in ("tasmax", "tasmin")}
                if any(h is None for h in hist.values()):
                    continue
                hcell = [{v: cell_series(hist[v], x["lat"], x["lon"]) for v in hist} for x in sites]
                for scen in SSPS:
                    fut = {v: load_box(product, model, scen, v, region) for v in ("tasmax", "tasmin")}
                    if any(f is None for f in fut.values()):
                        continue
                    fcell = [{v: cell_series(fut[v], x["lat"], x["lon"]) for v in fut} for x in sites]
                    for pname, yrs in PERIODS.items():
                        series = [qdm_series(x["corrected_local"], hc, fc, yrs) for x, hc, fc in zip(sites, hcell, fcell)]
                        ffs, fmk = run(series)
                        rows.append({"region": region, "product": product, "model": model, "scenario": scen, "period": pname,
                                     "screened": model in screened.get((region, product), set()),
                                     "base_fsf": bfs.mean(), "fut_fsf": ffs.mean(), "change_fsf": ffs.mean() - bfs.mean(),
                                     "sigma_fsf": detrended_sd(bfs), "base_mk": bmk.mean(), "fut_mk": fmk.mean(),
                                     "change_mk": fmk.mean() - bmk.mean(), "label": LABEL})
            print(region, product, "done", flush=True)
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "amurensis_future.csv", index=False, float_format="%.4f")
    summ = []
    for (region, sc, per), g in df[df.screened].groupby(["region", "scenario", "period"]):
        cl = {pr: product_class(gp.change_fsf, gp.sigma_fsf) for pr, gp in g.groupby("product")}
        summ.append({"region": region, "scenario": sc, "period": per, "base_fsf": g.base_fsf.iloc[0],
                     **{f"{pr}_median_change": cl[pr]["median"] for pr in cl}, **{f"{pr}_class": cl[pr]["class"] for pr in cl},
                     "tier_for_increase (exploratory; same rule as H-A3, decides nothing)":
                         tier(cl["NEX"], cl["ISIMIP"], +1, 0.10) if len(cl) == 2 else "n/a",
                     "base_mk": g.base_mk.iloc[0], "fut_mk_median": g.fut_mk.median(), "label": LABEL})
    pd.DataFrame(summ).to_csv(OUT / "amurensis_future_summary.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
