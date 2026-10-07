"""Confirmatory historical analyses, as registered (PREREGISTRATION sections 2, 6, 8, 9; amendment 1):
H-A1, H-A2a (Mountain Grove; raw-station sensitivity) and H-A4a, with the pre-specified sensitivity analyses and
midwinter kill alongside.

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\historical_analyses.py

Inputs: outputs/phase6/outcomes_site.pkl and outcomes_area.pkl (scripts/historical_outcomes.py); ERA5-Land hourly
(box means for H-A2); GHCN-Daily raw TMIN (Mountain Grove 2 N).
H-A1: logit(false spring, Concord, NYUS.1, LT50) ~ z(WVI) + z(MDST) + region fixed effects, standard errors clustered
by region x season; effect = average marginal effect of 1 SD of WVI on the probability (statsmodels get_margeff).
H-A4a: the same model on the three NYUS.1 cultivars stacked, with cultivar and cultivar x z(WVI); per-cultivar
average marginal effects of z(WVI) and the contrasts Concord minus each vinifera cultivar, delta-method SEs from the
clustered covariance.
H-A2a: Sen's slope and the Hamed-Rao modified Mann-Kendall test (coldvine.trend) on DJF WVI, winters 1951-2025.
Interpretations of the registration (logged): see INTERPRETATIONS below.
Outputs: docs/phase6/*.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from coldvine.config import load_config
from coldvine.era5land import open_variable, region_tiles
from coldvine.stations import read_ghcnd_csv
from coldvine.trend import modified_mk
from coldvine.winter import winter_metrics
from pilot_compare import inside, masked

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "phase6"
SESOI_FS = 0.05            # per 1 SD of WVI (H-A1, H-A4a)
SESOI_WVI_FRAC = 0.05      # 5% of the 1985-2014 mean WVI (H-A2a)
CVS = ["Concord", "Cabernet Sauvignon", "Riesling"]
INTERPRETATIONS = [
    "H-A1/H-A4a: the site-level (station-corrected) result decides the verdict; the area-level result is reported "
    "beside it with its own criteria (PREREGISTRATION section 8: 'the site-level result is decisive'); applied to "
    "H-A4a as well, which uses 'the H-A1 model'.",
    "H-A1/H-A4a: WVI and MDST are standardized over the analysis sample (all units and seasons in the model).",
    "MDST: mean of daily (Tmax + Tmin) / 2 over 1 Nov - 30 Apr.",
    "Area level: every ERA5-Land land cell in the box; Minusinsk cells above 500 m excluded (primary mask).",
    "H-A2a primary series: the mean, per winter, of the station-corrected DJF WVI of Mountain Grove's two anchors "
    "(one test, as in section 8); each anchor is reported alongside.",
    "H-A2a total change = Sen's slope x 74 years (winters 1951-2025); its 95% CI from the slope's rank-based CI "
    "with the Hamed-Rao variance. Refuted if slope <= 0 and the CI's upper end < +SESOI.",
    "ERA5-Land box mean (H-A2, alongside): WVI of the box-mean local-day series (land cells; Minusinsk masked).",
]


def ame_logit(df: pd.DataFrame, y: str, wvi: str = "wvi", mdst: str = "mdst") -> dict:
    """H-A1 model: average marginal effect of 1 SD of WVI on the false-spring probability, with its 95% CI."""
    d = df[[y, wvi, mdst, "region", "season"]].dropna().copy()
    d["y"] = d[y].astype(float)
    d["zw"] = (d[wvi] - d[wvi].mean()) / d[wvi].std(ddof=1)
    d["zm"] = (d[mdst] - d[mdst].mean()) / d[mdst].std(ddof=1)
    groups = pd.factorize(d.region.astype(str) + "|" + d.season.astype(str))[0]
    form = "y ~ zw + zm" + (" + C(region)" if d.region.nunique() > 1 else "")
    res = smf.logit(form, d).fit(cov_type="cluster", cov_kwds={"groups": groups}, disp=0)
    me = res.get_margeff(at="overall", method="dydx").summary_frame().loc["zw"]
    return {"n": int(len(d)), "clusters": int(groups.max() + 1), "events": int(d.y.sum()),
            "fsf": float(d.y.mean()), "ame_per_sd_wvi": float(me["dy/dx"]), "se": float(me["Std. Err."]),
            "ci_lo": float(me["Conf. Int. Low"]), "ci_hi": float(me["Cont. Int. Hi."]),
            "beta_wvi": float(res.params["zw"]), "p_beta_wvi": float(res.pvalues["zw"])}


def ame_by_cultivar(stack: pd.DataFrame) -> dict:
    """H-A4a model; per-cultivar AME of z(WVI) and the contrasts Concord minus each vinifera, delta method."""
    d = stack[["y", "wvi", "mdst", "region", "season", "cultivar"]].dropna().copy()
    d["y"] = d.y.astype(float)
    d["zw"] = (d.wvi - d.wvi.mean()) / d.wvi.std(ddof=1)
    d["zm"] = (d.mdst - d.mdst.mean()) / d.mdst.std(ddof=1)
    groups = pd.factorize(d.region.astype(str) + "|" + d.season.astype(str))[0]
    form = "y ~ C(cultivar, Treatment('Concord')) * zw + zm" + (" + C(region)" if d.region.nunique() > 1 else "")
    res = smf.logit(form, d).fit(cov_type="cluster", cov_kwds={"groups": groups}, disp=0, maxiter=200)
    X = res.model.exog
    names = res.model.exog_names
    b0, V = res.params.to_numpy(), res.cov_params().to_numpy()
    iw = names.index("zw")

    def ames(b):
        p = 1 / (1 + np.exp(-(X @ b)))
        out = {}
        for c in CVS:
            sel = (d.cultivar == c).to_numpy()
            slope = b[iw] + (b[names.index(f"C(cultivar, Treatment('Concord'))[T.{c}]:zw")] if c != "Concord" else 0.0)
            out[c] = float(np.mean(slope * p[sel] * (1 - p[sel])))
        return np.array([out[c] for c in CVS] + [out["Concord"] - out["Cabernet Sauvignon"], out["Concord"] - out["Riesling"]])

    est = ames(b0)
    J = np.empty((len(est), len(b0)))
    for k in range(len(b0)):
        h = 1e-6 * max(1.0, abs(b0[k]))
        e = np.zeros_like(b0); e[k] = h
        J[:, k] = (ames(b0 + e) - ames(b0 - e)) / (2 * h)
    se = np.sqrt(np.einsum("ij,jk,ik->i", J, V, J))
    labels = [f"AME {c}" for c in CVS] + ["Concord - Cabernet Sauvignon", "Concord - Riesling"]
    return {"n": int(len(d)), "clusters": int(groups.max() + 1),
            "rows": [{"quantity": l, "estimate": float(v), "se": float(s), "ci_lo": float(v - 1.96 * s),
                      "ci_hi": float(v + 1.96 * s)} for l, v, s in zip(labels, est, se)]}


def verdict_effect(est, lo, hi, sesoi) -> str:
    if est > 0 and lo > 0 and est >= sesoi:
        return "supported"
    if hi < sesoi:
        return "refuted"
    return "inconclusive"


def ha2_verdict(t: dict, sesoi: float, years: int) -> str:
    total, lo, hi = t["slope"] * years, t["slope_lo"] * years, t["slope_hi"] * years
    if t["slope"] > 0 and t["p"] < 0.05 and total >= sesoi:
        return "supported"
    if t["slope"] <= 0 and hi < sesoi:
        return "refuted"
    return "inconclusive"


def box_mean_wvi(region: str, reg: dict, window: str) -> pd.Series:
    h = open_variable([z for z in region_tiles(region, ROOT) if "t2m" in z.name], "t2m")
    h = h.sel(valid_time=slice("1950-07-30", "2025-08-02"))
    box = masked(inside(h.to_dataset(name="t2m"), reg["box"])["t2m"], reg, region)
    s = pd.Series(box.mean(["latitude", "longitude"]).load().values - 273.15, index=pd.DatetimeIndex(h.valid_time.values))
    s.index = s.index + pd.Timedelta(hours=reg["utc_offset_h"])
    g = s.groupby(s.index.normalize())
    d = pd.DataFrame({"tasmax": g.max(), "tasmin": g.min()})[g.count() == 24]
    return wvi_from_daily(d.tasmin, window)


def wvi_from_daily(tmin: pd.Series, window: str) -> pd.Series:
    """WVI per winter (labelled by the January/spring year): SD of day-to-day Tmin changes between consecutive days
    that are both present, over DJF or 1 Nov - 30 Apr."""
    t = tmin.asfreq("D")
    wl = np.where(t.index.month >= 8, t.index.year + 1, t.index.year)
    m = t.index.month
    sel = m.isin([12, 1, 2]) if window == "DJF" else m.isin([11, 12, 1, 2, 3, 4])
    out = {}
    for w in np.unique(wl[sel]):
        x = t[sel & (wl == w)]
        out[int(w)] = x.diff().dropna().std(ddof=1)
    return pd.Series(out)


def wmo_53_ok(x: pd.Series, months) -> bool:
    """WMO '5/3' rule for every month: <= 5 missing days and no run of > 3 consecutive missing days."""
    for mo in months:
        v = x[x.index.month == mo]
        miss = v.isna().to_numpy()
        if miss.sum() > 5:
            return False
        run = 0
        for f in miss:
            run = run + 1 if f else 0
            if run > 3:
                return False
    return True


def raw_station_wvi(path, window: str) -> tuple[pd.Series, pd.DataFrame, int]:
    raw = read_ghcnd_csv(path)
    tn = raw[(raw.element == "TMIN") & raw.qflag.isna()].set_index("date").value / 10.0
    tn = tn[~tn.index.duplicated()].asfreq("D")
    months = [12, 1, 2] if window == "DJF" else [11, 12, 1, 2, 3, 4]
    wl = np.where(tn.index.month >= 8, tn.index.year + 1, tn.index.year)
    q = {}
    for w in range(1951, 2026):
        sel = (wl == w) & tn.index.month.isin(months)
        x = tn[sel]
        q[w] = len(x) > 0 and x.index.month.nunique() == len(months) and wmo_53_ok(x, months)
    wvi = wvi_from_daily(tn, window)
    qual = pd.Series(q)
    obs = raw[raw.element.isin(["TMIN", "TMAX"]) & (raw.date.dt.year >= 1950) & (raw.date.dt.year <= 2025)]
    obs = obs.assign(decade=(obs.date.dt.year // 10) * 10).groupby("decade").obs_time.agg(
        lambda s: ";".join(sorted({str(v) for v in s.dropna()})) or "none recorded").reset_index()
    return wvi[qual[qual].index.intersection(wvi.index)], obs, int(qual.sum())


def main():
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    site = pd.read_pickle(ROOT / "outputs/phase6/outcomes_site.pkl")
    area = pd.read_pickle(ROOT / "outputs/phase6/outcomes_area.pkl")
    rows, a4 = [], []

    def data(level, series="primary", daydef="local", mask="mask500"):
        if level == "site":
            s = {"primary": "station-corrected"}.get(series, series)
            return site[(site.series == s) & (site.daydef == daydef)]
        a = area[area.daydef == daydef]
        if mask == "none":
            return a
        return a[(a.region != "minusinsk") | a[mask]]

    analyses = [("primary", {}, "fs|NYUS.1 Concord LT50", "wvi")]
    analyses += [("frost threshold LT10", {}, "fs|NYUS.1 Concord LT10", "wvi"),
                 ("frost threshold LT90", {}, "fs|NYUS.1 Concord LT90", "wvi"),
                 ("WVI window 1 Nov-30 Apr", {}, "fs|NYUS.1 Concord LT50", "wvi_novapr"),
                 ("UTC days", {"daydef": "UTC"}, "fs|NYUS.1 Concord LT50", "wvi"),
                 ("model: WAUS.2 Concord", {}, "fs|WAUS.2 Concord LT50", "wvi"),
                 ("cultivar: Sunbelt (WAUS.2)", {}, "fs|WAUS.2 Sunbelt LT50", "wvi")]
    for level in ["site", "area"]:
        extra = []
        if level == "site":
            extra = [("station correction: raw ERA5-Land at anchor cells", {"series": "raw ERA5-Land at anchor cell"},
                      "fs|NYUS.1 Concord LT50", "wvi")]
        else:
            extra = [(f"Minusinsk mask {m}", {"mask": k}, "fs|NYUS.1 Concord LT50", "wvi")
                     for m, k in [("off", "none"), ("400 m", "mask400"), ("600 m", "mask600")]]
        for name, kw, y, w in analyses + extra:
            d = data(level, **kw)
            r = ame_logit(d, y, wvi=w)
            rows.append({"hypothesis": "H-A1", "analysis": name, "level": level, "outcome": y.split("|")[1], **r,
                         "rule": verdict_effect(r["ame_per_sd_wvi"], r["ci_lo"], r["ci_hi"], SESOI_FS)})
        # H-A4a: primary and the sensitivities that apply to the cultivar comparison
        for name, kw, lvl_tag, w in [("primary", {}, "LT50", "wvi"), ("frost threshold LT10", {}, "LT10", "wvi"),
                                     ("frost threshold LT90", {}, "LT90", "wvi"),
                                     ("WVI window 1 Nov-30 Apr", {}, "LT50", "wvi_novapr"),
                                     ("UTC days", {"daydef": "UTC"}, "LT50", "wvi")] + \
                ([("station correction: raw ERA5-Land at anchor cells", {"series": "raw ERA5-Land at anchor cell"}, "LT50", "wvi")]
                 if level == "site" else [(f"Minusinsk mask {m}", {"mask": k}, "LT50", "wvi")
                                          for m, k in [("off", "none"), ("400 m", "mask400"), ("600 m", "mask600")]]):
            d = data(level, **kw)
            stack = pd.concat([d.assign(y=d[f"fs|NYUS.1 {c} {lvl_tag}"], cultivar=c, wvi=d[w]) for c in CVS])
            r = ame_by_cultivar(stack)
            con = {x["quantity"]: x for x in r["rows"]}
            c1, c2 = con["Concord - Cabernet Sauvignon"], con["Concord - Riesling"]
            sup = all(c["estimate"] > 0 and c["ci_lo"] > 0 and c["estimate"] >= SESOI_FS for c in (c1, c2))
            ref = all(c["ci_hi"] < SESOI_FS for c in (c1, c2))
            rule = "supported" if sup else ("refuted" if ref else "inconclusive")
            for x in r["rows"]:
                a4.append({"hypothesis": "H-A4a", "analysis": name, "level": level, "damage_level": lvl_tag,
                           "n": r["n"], "clusters": r["clusters"], **x, "rule": rule})
    pd.DataFrame(rows).to_csv(OUT / "h_a1.csv", index=False, float_format="%.4f")
    pd.DataFrame(a4).to_csv(OUT / "h_a4a.csv", index=False, float_format="%.4f")

    # midwinter kill alongside (a priori rule): share of seasons, per level, region and cultivar (primary data)
    mk = []
    for level in ["site", "area"]:
        d = data(level)
        for region, g in d.groupby("region"):
            for c in CVS:
                k = f"NYUS.1 {c} LT50"
                mk.append({"level": level, "region": region, "cultivar": c, "units": g.iloc[:, 0].nunique() if level == "site" else len(g.drop_duplicates(["lat", "lon"])),
                           "seasons": g.season.nunique(), "false_spring_frequency": g[f"fs|{k}"].mean(),
                           "midwinter_kill_share": g[f"mk|{k}"].mean()})
    pd.DataFrame(mk).to_csv(OUT / "false_spring_and_midwinter_kill.csv", index=False, float_format="%.4f")

    # H-A2a and H-A2 descriptive
    t2 = []
    mg = site[(site.region == "mountain_grove") & (site.series == "station-corrected") & (site.daydef == "local")]
    for window, col in [("DJF", "wvi"), ("1 Nov-30 Apr", "wvi_novapr")]:
        per = mg.pivot_table(index="season", columns="station", values=col)
        series = {"mean of the two anchors (primary)" if window == "DJF" else "mean of the two anchors": per.mean(axis=1),
                  **{f"anchor {s}": per[s] for s in per.columns}}
        for name, v in series.items():
            v = v.dropna()
            t = modified_mk(v.index.to_numpy(float), v.to_numpy())
            sesoi = SESOI_WVI_FRAC * v.loc[1985:2014].mean()
            t2.append({"hypothesis": "H-A2a", "region": "mountain_grove", "series": f"station-corrected, {name}",
                       "window": window, **t, "total_change": t["slope"] * 74, "total_lo": t["slope_lo"] * 74,
                       "total_hi": t["slope_hi"] * 74, "sesoi": sesoi,
                       "rule": ha2_verdict(t, sesoi, 74)})
    for window in ["DJF", "1 Nov-30 Apr"]:
        v, obs, nq = raw_station_wvi(ROOT / "data/raw/ghcnd/by_station/USC00235834.csv.gz", "DJF" if window == "DJF" else "NovApr")
        t = modified_mk(v.index.to_numpy(float), v.to_numpy())
        sesoi = SESOI_WVI_FRAC * v.loc[1985:2014].mean()
        t2.append({"hypothesis": "H-A2a sensitivity", "region": "mountain_grove",
                   "series": f"raw GHCN-Daily TMIN, MTN GROVE 2 N ({nq} of 75 winters qualify)", "window": window, **t,
                   "total_change": t["slope"] * 74, "total_lo": t["slope_lo"] * 74, "total_hi": t["slope_hi"] * 74,
                   "sesoi": sesoi, "rule": ha2_verdict(t, sesoi, 74)})
        if window == "DJF":
            obs.to_csv(OUT / "h_a2a_raw_station_observation_times.csv", index=False)
    for region, reg in regions.items():
        for window in ["DJF", "1 Nov-30 Apr"]:
            v = box_mean_wvi(region, reg, "DJF" if window == "DJF" else "NovApr").loc[1951:2025].dropna()
            t = modified_mk(v.index.to_numpy(float), v.to_numpy())
            sesoi = SESOI_WVI_FRAC * v.loc[1985:2014].mean()
            kind = {"mountain_grove": "H-A2a alongside (ERA5-Land box mean; bias flagged)",
                    "finger_lakes": "H-A2 Finger Lakes (disclosed, non-confirmatory)"}.get(region, "H-A2 descriptive")
            t2.append({"hypothesis": kind, "region": region, "series": "ERA5-Land box mean", "window": window, **t,
                       "total_change": t["slope"] * 74, "total_lo": t["slope_lo"] * 74, "total_hi": t["slope_hi"] * 74,
                       "sesoi": sesoi, "rule": ha2_verdict(t, sesoi, 74)})
    pd.DataFrame(t2).to_csv(OUT / "h_a2.csv", index=False, float_format="%.5f")
    pd.DataFrame({"interpretation": INTERPRETATIONS}).to_csv(OUT / "interpretations.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    for f in ["h_a1", "h_a4a", "h_a2", "false_spring_and_midwinter_kill"]:
        print(pd.read_csv(OUT / f"{f}.csv").round(4).to_string(index=False))


if __name__ == "__main__":
    main()
