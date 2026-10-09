"""Decisions for H-A2b, H-A3 and H-A4b, with sensitivities (PREREGISTRATION sections 2, 6, 8, 9; amendment 1).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\future_decisions.py

Inputs: outputs/phase6b/projA_<region>.pkl (future_projectA.py), docs/phase6b/wvi_changes.csv (future_wvi.py),
docs/phase6/screening_rule_a.csv and screening_rule_a_metrics.csv.
Region value of a site metric (interpretation, logged): the mean over the region's anchor sites, per season; the
30-season mean is the period value. A model's change = future period minus its baseline: QDM route, the site
baseline (same historical sequence); direct route, the same model's 1985-2014 run. sigma = interannual SD of the
linearly detrended baseline series of that metric (QDM: the baseline region series; direct: the model's own).
Ensembles: screened (Rule A, primary), unscreened, ClimWIP-weighted (PI's specification of 2026-10-09) and the
matched-model subset (the ISIMIP models, through both products).
Outputs: docs/phase6b/decisions.csv (one row per hypothesis, region, scenario, period, route, ensemble, outcome),
docs/phase6b/per_model_changes.csv, docs/phase6b/midwinter_kill.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.robust import detrended_sd, product_class, tier

ROOT = Path(__file__).resolve().parents[1]
P6, OUT = ROOT / "docs" / "phase6", ROOT / "docs" / "phase6b"
PRIMARY = ("ssp245", "2071-2100")
SESOI_FSF, SESOI_WVI_REL = 0.10, 0.05
STEADY_COLD, FLUCT = ["primorsky", "minusinsk"], ["finger_lakes", "mountain_grove"]
VIN = ["Cabernet Sauvignon", "Riesling"]
FLAGS = {("NEX", "minusinsk", "direct"): "NEX direct route in Minusinsk unreliable (shared cold bias; section 5)",
         ("*", "santa_cruz_mtns", "direct"): "direct route affected by the hourly rebuild (stage 2 failed)",
         ("*", "mountain_grove", "direct"): "direct route affected by the hourly rebuild (stage 2 failed)"}


def flag(product, region, route):
    return "; ".join(v for (p, r, rt), v in FLAGS.items() if (p in ("*", product)) and r == region and rt == route)


def climwip_weights(region: str, product: str) -> pd.Series:
    """ClimWIP weights from the four Rule A metrics (PI's specification): D_i distance to ERA5-Land, S_ij between
    models, each metric scaled by its SD across models; sigma_D = sigma_S = median pairwise S."""
    m = pd.read_csv(P6 / "screening_rule_a_metrics.csv")
    m = m[(m.region == region) & (m["product"] == product)]
    x = m.pivot_table(index="model", columns="metric", values="model_value")
    ref = m.groupby("metric").era5land_utc.first()[x.columns]
    s = x.std(ddof=1).replace(0, 1.0)
    z, zr = x / s, ref / s
    D = np.sqrt(((z - zr) ** 2).mean(axis=1))
    S = np.sqrt((((z.values[:, None, :] - z.values[None, :, :]) ** 2).mean(axis=2)))
    iu = np.triu_indices(len(x), 1)
    sig = float(np.median(S[iu])) if len(iu[0]) else 1.0
    num = np.exp(-(D.values / sig) ** 2)
    den = 1 + (np.exp(-(S / sig) ** 2).sum(axis=1) - 1)
    w = num / den
    return pd.Series(w / w.sum(), index=x.index)


def weighted_class(d, s, w) -> dict:
    d, s, w = (np.asarray(a, float) for a in (d, s, w))
    w = w / w.sum()
    order = np.argsort(d)
    cw = np.cumsum(w[order])
    med = float(d[order][np.searchsorted(cw, 0.5)])
    sig = np.abs(d) > np.sqrt(2 / 30) * 1.645 * s
    share_sig = float((w * sig).sum())
    agree = float((w * (np.sign(d) == np.sign(med))).sum()) if med != 0 else 0.0
    cls = ("robust increase" if med > 0 else "robust decrease") if share_sig >= 0.66 and agree >= 0.80 else \
        ("conflicting" if share_sig >= 0.66 else "no robust change")
    return {"n": len(d), "median": med, "share_significant": share_sig, "share_agree": agree, "class": cls}


def region_series(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Per-season region mean (over sites) of a site metric for every model run."""
    keys = ["route", "baseline", "product", "model", "scenario", "period", "season"]
    return df.groupby(keys)[col].mean().reset_index()


def changes(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Per model: change of the 30-season mean against the baseline, sigma, for each route/baseline/scenario/period."""
    rs = region_series(df, col)
    out = []
    for (route, base), g in rs.groupby(["route", "baseline"]):
        if route == "QDM":
            b = g[g["product"] == "baseline"].sort_values("season")[col]
            bm, bs = b.mean(), detrended_sd(b)
            for (p, m, sc, per), f in g[g["product"] != "baseline"].groupby(["product", "model", "scenario", "period"]):
                out.append({"route": route, "baseline": base, "product": p, "model": m, "scenario": sc, "period": per,
                            "base_mean": bm, "fut_mean": f[col].mean(), "change": f[col].mean() - bm, "sigma": bs})
        else:
            for (p, m), gm in g.groupby(["product", "model"]):
                h = gm[gm.scenario == "historical"].sort_values("season")[col]
                if h.empty:
                    continue
                for (sc, per), f in gm[gm.scenario != "historical"].groupby(["scenario", "period"]):
                    out.append({"route": route, "baseline": base, "product": p, "model": m, "scenario": sc, "period": per,
                                "base_mean": h.mean(), "fut_mean": f[col].mean(), "change": f[col].mean() - h.mean(),
                                "sigma": detrended_sd(h)})
    return pd.DataFrame(out)


def ensembles(ch: pd.DataFrame, region: str, screened: dict) -> dict:
    """{ensemble name: {product: (changes, sigmas, weights)}}"""
    isimip = set(ch[ch["product"] == "ISIMIP"].model)
    out = {}
    for name in ["screened", "unscreened", "weighted (ClimWIP)", "matched-model subset"]:
        out[name] = {}
        for p in ["NEX", "ISIMIP"]:
            c = ch[ch["product"] == p]
            if name == "screened":
                c = c[c.model.isin(screened.get((region, p), set()))]
            if name == "matched-model subset":
                c = c[c.model.str.lower().isin({m.lower() for m in isimip})]
            w = climwip_weights(region, p).reindex(c.model).fillna(0).to_numpy() if name.startswith("weighted") else np.ones(len(c))
            out[name][p] = (c.change.to_numpy(), c.sigma.to_numpy(), w)
    return out


def classify(trip, weighted: bool) -> dict:
    d, s, w = trip
    if len(d) == 0:
        return {"n": 0, "median": np.nan, "share_significant": np.nan, "share_agree": np.nan, "class": "no data"}
    return weighted_class(d, s, w) if weighted else product_class(d, s)


def main():
    warnings.simplefilter("ignore")
    scr = pd.read_csv(P6 / "screening_rule_a.csv")
    screened = {(r, p): set(g[~g.excluded].model) for (r, p), g in scr.groupby(["region", "product"])}
    dec, per_model, mk = [], [], []
    regions = [f.stem.replace("projA_", "") for f in sorted((ROOT / "outputs/phase6b").glob("projA_*.pkl"))]
    for region in regions:
        df = pd.read_pickle(ROOT / f"outputs/phase6b/projA_{region}.pkl")
        outcomes = {f"FSF {c}": f"fs|NYUS.1 {c} LT50" for c in ["Concord"] + VIN}
        outcomes.update({f"FSF Concord LT{l}": f"fs|NYUS.1 Concord LT{l}" for l in (10, 90)})
        outcomes.update({f"FSF {c} LT{l}": f"fs|NYUS.1 {c} LT{l}" for c in VIN for l in (10, 90)})
        outcomes.update({"FSF Concord (WAUS.2)": "fs|WAUS.2 Concord LT50", "FSF Sunbelt (WAUS.2)": "fs|WAUS.2 Sunbelt LT50",
                         "thaw days": "thaw_days"})
        outcomes.update({f"FSF {h} (WAUS.2 hybrid; dormant-bud, lower bound)": f"fs|WAUS.2 {h} LT50"
                         for h in ["Brianna", "Frontenac", "La Crescent", "Marquette", "Petite Pearl"]})
        if region == "minusinsk":
            outcomes.update({f"FSF after uncovering {u} ({c})": f"fsu|{u}|NYUS.1 {c} LT50"
                             for u in ["15 Apr", "1 Apr", "30 Apr", "condition"] for c in ["Concord"] + VIN})
        chs = {}
        for name, col in outcomes.items():
            if col not in df:
                continue
            ch = changes(df, col)
            ch["region"], ch["outcome"] = region, name
            chs[name] = ch
            per_model.append(ch)
        # H-A4b: paired differences Concord minus each vinifera (same weather); the change and sigma are those of
        # the per-season difference series (Concord indicator minus vinifera indicator)
        for lvl in ("LT50", "LT10", "LT90"):
            for v in VIN:
                col = f"diff|{v}|{lvl}"
                df[col] = df[f"fs|NYUS.1 Concord {lvl}"].astype(float) - df[f"fs|NYUS.1 {v} {lvl}"].astype(float)
                d = changes(df, col)
                name = f"Concord minus {v}" + ("" if lvl == "LT50" else f" {lvl}")
                d["region"], d["outcome"] = region, name
                chs[name] = d
                per_model.append(d)
        # tiers
        for name, ch in chs.items():
            if name.startswith("FSF") and "WAUS" not in name and "uncovering" not in name and "LT" not in name:
                hyp = "H-A3" if name == "FSF Concord" else "H-A3 (cultivar, descriptive)"
            elif name.startswith("Concord minus"):
                hyp = "H-A4b"
            else:
                hyp = "sensitivity / secondary"
            for (route, base, sc, per), g in ch.groupby(["route", "baseline", "scenario", "period"]):
                for ens, prods in ensembles(g, region, screened).items():
                    cl = {p: classify(prods[p], ens.startswith("weighted")) for p in prods}
                    dirs = [+1] if region in STEADY_COLD else [+1, -1]
                    for direction in dirs:
                        t = tier(cl["NEX"], cl["ISIMIP"], direction, SESOI_FSF) if all(c["n"] for c in cl.values()) else "no data"
                        dec.append({"hypothesis": hyp, "region": region, "outcome": name, "route": route, "baseline": base,
                                    "scenario": sc, "period": per, "ensemble": ens, "direction": direction,
                                    "primary": (sc, per) == PRIMARY and route == "QDM" and base == "station-corrected" and ens == "screened",
                                    **{f"{p}_{k}": v for p in cl for k, v in cl[p].items()}, "tier": t,
                                    "flag": "; ".join(filter(None, [flag(p, region, route) for p in ("NEX", "ISIMIP")]))})
        # midwinter kill alongside (steady-cold and all regions), QDM station-corrected
        for c in ["Concord"] + VIN:
            col = f"mk|NYUS.1 {c} LT50"
            ch = changes(df, col)
            q = ch[(ch.route == "QDM") & (ch.baseline == "station-corrected")]
            for (sc, per, p), g in q.groupby(["scenario", "period", "product"]):
                g = g[g.model.isin(screened.get((region, p), set()))]
                mk.append({"region": region, "cultivar": c, "scenario": sc, "period": per, "product": p,
                           "baseline_share": g.base_mean.iloc[0] if len(g) else np.nan,
                           "future_share_median": g.fut_mean.median(), "change_median": g.change.median(), "models": len(g)})
        print(region, "done", flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(dec).to_csv(OUT / "decisions.csv", index=False, float_format="%.4f")
    pd.concat(per_model).to_csv(OUT / "per_model_changes.csv", index=False, float_format="%.4f")
    pd.DataFrame(mk).to_csv(OUT / "midwinter_kill.csv", index=False, float_format="%.4f")
    wvi_decisions(screened)


def wvi_decisions(screened: dict):
    """H-A2b: WVI increase (Mountain Grove, Finger Lakes confirmatory; others descriptive); thaw days descriptive."""
    f = OUT / "wvi_changes.csv"
    if not f.exists():
        return
    w = pd.read_csv(f)
    rows = []
    for (region, mask, window, sc, per, metric), g in w.groupby(["region", "mask_m", "window", "scenario", "period", "metric"], dropna=False):
        for ens in ["screened", "unscreened"]:
            cl = {}
            for p in ["NEX", "ISIMIP"]:
                gp = g[g["product"] == p]
                if ens == "screened":
                    gp = gp[gp.model.isin(screened.get((region, p), set()))]
                c = product_class(gp.change, gp.sigma)
                c["median_rel"] = float(gp.rel_change.median()) if len(gp) else np.nan
                cl[p] = c
            if metric == "wvi":
                rel = {p: {**cl[p], "median": cl[p]["median_rel"]} for p in cl}          # SESOI on the relative change
                t = tier(rel["NEX"], rel["ISIMIP"], +1, SESOI_WVI_REL)
            else:
                t = "descriptive"
            rows.append({"hypothesis": "H-A2b" if (metric == "wvi" and region in FLUCT) else f"{metric} (descriptive)",
                         "region": region, "mask_m": mask, "window": window, "scenario": sc, "period": per, "ensemble": ens,
                         **{f"{p}_{k}": v for p in cl for k, v in cl[p].items()}, "tier": t,
                         "primary": (sc, per) == PRIMARY and window == "DJF" and ens == "screened" and (mask in (500, None) or pd.isna(mask))})
    pd.DataFrame(rows).to_csv(OUT / "decisions_wvi.csv", index=False, float_format="%.4f")


def hb1_decisions():
    """H-B1 (descriptive): "snow effect dominates" where snow effect > -(air effect) in >= 80% of the Rule B-screened
    models and S1 and S2 agree on the sign; otherwise "not robust". Mountain Grove: per-model only (Rule B).
    Interpretation (logged): "agree on sign" compares the sign of the screened-ensemble median of (snow + air effect)
    in S1 and in S2."""
    f = OUT / "projB_effects.csv"
    if not f.exists():
        return
    e = pd.read_csv(f)
    rb = pd.read_csv(P6 / "screening_rule_b.csv")
    keep = {r: set(g[~g.excluded].model) for r, g in rb.groupby("region")}
    status = {r: s for r, s in pd.read_csv(P6 / "screening_rule_b_summary.csv")[["region", "status"]].itertuples(index=False)}
    rows = []
    for (region, sc, per, mask, layer, thr), g in e.groupby(["region", "scenario", "period", "mask", "layer", "threshold"]):
        g = g[g.model.isin(keep.get(region, set()))]
        if g.empty:
            continue
        dom = (g.S1_snow > -g.S1_air)
        s1 = float(np.sign(np.median(g.S1_snow + g.S1_air)))
        s2 = float(np.sign(np.median(g.S2_snow + g.S2_air))) if "S2_snow" in g and g.S2_snow.notna().any() else np.nan
        per_model_only = "per-model" in str(status.get(region, ""))
        verdict = ("per-model results only (Rule B)" if per_model_only else
                   "snow effect dominates" if dom.mean() >= 0.8 and s1 == s2 else "not robust")
        rows.append({"hypothesis": "H-B1", "region": region, "scenario": sc, "period": per, "mask": mask, "layer": layer,
                     "threshold": thr, "models": len(g), "share_snow_dominates": float(dom.mean()),
                     "S1_air_median": g.S1_air.median(), "S1_snow_median": g.S1_snow.median(),
                     "S1_total_median": g.S1_total.median(), "S2_air_median": g.get("S2_air", pd.Series(dtype=float)).median(),
                     "S2_snow_median": g.get("S2_snow", pd.Series(dtype=float)).median(),
                     "E_hist": g.E_hist.iloc[0], "S1_S2_sign_agree": s1 == s2, "verdict": verdict,
                     "primary": (sc, per) == PRIMARY and layer == "soil2" and thr.startswith("LT50") and mask in ("none", "500 m (primary)")})
    pd.DataFrame(rows).to_csv(OUT / "decisions_hb1.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
    hb1_decisions()
