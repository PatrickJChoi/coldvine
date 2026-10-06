"""V. amurensis NYUS.1 fit, exactly as registered in Amendment 2 (doi:10.17605/OSF.IO/CWUZH), sections 2-4.

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\fit_amurensis.py

Field data (J. Londo; Londo & Kovaleski 2017): the primary version is the data as published (mean of the two
accession means, original workbook ranges, published sampling periods); six sensitivity versions (section 3).
Weather: NEWA Geneva hourly from the NYUS.1 repository (local clock time, as in the authors' code), daily inputs
with coldvine.hardiness.daily_inputs (season from 1 August, chill portions accumulated hourly from 1 August).
Fit: the registered grid (coldvine.nyus1fit.GRID, 10,160,640 combinations), lowest RMSE on per-date values, ties to
the lowest mean per-winter RMSE (then grid order), m from the fitting data, edge rule applied once.
Validation: leave one winter out (primary version; each fit with the same procedure), Concord's NYUS.1 parameters
as a benchmark, and the lab check (Kovaleski et al. 2018 data; a check only).
Outputs (parameters and error metrics only): docs/phase5/amurensis_fit.csv, amurensis_validation.csv,
amurensis_lab_check.csv.
"""
from __future__ import annotations

import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.amurensis import field_means, in_published_period, read_deacc, read_field, species_means, split_day0
from coldvine.hardiness import NYUS1, daily_inputs, nyus1_kdeacc, nyus1_season
from coldvine.nyus1fit import (GRID, ORDER, TLIME, Winter, edges, extend, grid_size, inside_original, m_from,
                               params, search)

ROOT = Path(__file__).resolve().parents[1]
FIELD = ROOT / "data/raw/amurensis/londo_2026-10-02/amurensis_LTE_2012-2015.xlsx"
LAB = ROOT / "data/raw/amurensis/kovaleski_2026-10-02/DeaccAmur.csv"
NEWA = ROOT / "data/raw/external/NYUS.1_CHmodel/DataWeather.csv"
OUT = ROOT / "docs" / "phase5"
SEASONS = {"2012-13": 2013, "2013-14": 2014, "2014-15": 2015}
BAD_RUN = [("PI 588634", "2013-03-31")]
APRIL_2014 = pd.to_datetime(["2014-04-14", "2014-04-17", "2014-04-30"])


def versions(e: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Primary and the six registered sensitivity versions: season, sampling_date, LTE_C (one row per value)."""
    pub = lambda x: x[in_published_period(x)].reset_index(drop=True)
    sm = species_means(e)
    v = {"primary": pub(sm),
         "S1 without the April 2014 samples": pub(sm)[lambda x: ~x.sampling_date.isin(APRIL_2014)],
         "S2 with 30 April 2014": sm,
         "S3 all exotherms pooled": pub(field_means(e)),
         "S4 accession medians": pub(species_means(e, how="median")),
         "S5 one value per accession and date": pub(field_means(e, how="original", by_accession=True)),
         "S6 without PI 588634's 2013-03-31 run": pub(species_means(e, exclude=BAD_RUN))}
    return {k: x[["season", "sampling_date", "LTE_C"]].reset_index(drop=True) for k, x in v.items()}


def weather() -> pd.DataFrame:
    w = pd.read_csv(NEWA, usecols=["DateTime", "TempC"])
    return daily_inputs(pd.Series(w.TempC.to_numpy(), index=pd.to_datetime(w.DateTime, format="%m/%d/%y %H:%M")))


def build_winters(daily: pd.DataFrame, vers: dict) -> list[Winter]:
    names = list(vers)
    last = pd.concat(vers.values()).groupby("season").sampling_date.max()
    out = []
    for season, spring in SEASONS.items():
        start = pd.Timestamp(spring - 1, 8, 1)
        x = daily.loc[start:last[season]]
        assert len(x) == (last[season] - start).days + 1 and not x.isna().any().any()
        obs = []
        for k in names:
            o = vers[k][vers[k].season == season]
            obs.append(((o.sampling_date - start).dt.days.to_numpy(), o.LTE_C.to_numpy()))
        out.append(Winter(x.MaxC.to_numpy(), x.MinC.to_numpy(), x.Portions.to_numpy(), obs))
    return out


def predict(daily: pd.DataFrame, o: pd.DataFrame, p) -> pd.Series:
    """NYUS.1 (reference implementation) at the observation dates, season from 1 August."""
    pred = pd.Series(np.nan, index=o.index)
    for season, spring in SEASONS.items():
        sel = o.season == season
        if not sel.any():
            continue
        start = pd.Timestamp(spring - 1, 8, 1)
        x = daily.loc[start:o.loc[sel, "sampling_date"].max()]
        ch = nyus1_season(x.MaxC.to_numpy(), x.MinC.to_numpy(), x.Portions.to_numpy(), p)
        pred[sel] = ch[(o.loc[sel, "sampling_date"] - start).dt.days.to_numpy()]
    return pred


def metrics(obs, pred) -> dict:
    obs, pred = np.asarray(obs, float), np.asarray(pred, float)
    err = obs - pred
    r = float(np.corrcoef(obs, pred)[0, 1]) if len(obs) > 2 and obs.std() > 0 and pred.std() > 0 else np.nan
    return {"n": int(len(obs)), "rmse": float(np.sqrt((err ** 2).mean())), "bias_obs_minus_pred": float(err.mean()), "r": r}


def fit(targets: list[tuple[str, tuple, float]], names: list[str], winters: list[Winter]) -> dict:
    """Registered procedure for each (version, fitting winters, m): full grid, then the edge rule once."""
    res = {}
    for m in sorted({t[2] for t in targets}):
        tg = [(names.index(v), s) for v, s, mm in targets if mm == m]
        t0 = time.time()
        found = search(GRID, m, winters, tg)
        print(f"  m = {m:g}: {len(tg)} fit(s) over {grid_size(GRID):,} combinations in {time.time() - t0:.0f} s", flush=True)
        for (vi, s), f in zip(tg, found):
            e = edges(f["combo"], GRID)
            rec = {"first": f, "edges": e, "final": f, "grid": GRID}
            if e:
                g2 = extend(GRID, e)
                t0 = time.time()
                f2 = search(g2, m, winters, [(vi, s)])[0]
                print(f"    edge rule for {names[vi]} {s}: {e} -> {grid_size(g2):,} combinations, {time.time() - t0:.0f} s",
                      flush=True)
                rec.update(final=f2, grid=g2)
            res[(names[vi], s)] = rec
    return res


def lab_check(p, plan: pd.DataFrame) -> pd.DataFrame:
    """Observed lab deacclimation rates vs the rates implied by the fitted NYUS.1 terms (Amendment 2, section 4)."""
    d = read_deacc(LAB)
    field0, treat = split_day0(d)
    rows = []
    for (chill, T), t in treat[treat.Temperature != 13].groupby(["Chill", "Temperature"]):
        clones = t.clone.unique()
        x = pd.concat([t[["Day", "LTE_C"]], field0[(field0.Chill == chill) & field0.clone.isin(clones)][["Day", "LTE_C"]]])
        X = np.c_[np.ones(len(x)), x.Day.to_numpy(float)]
        y = x.LTE_C.to_numpy(float)
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        # externally studentized residuals (R rstudent); points with |t| >= 2.5 removed, slope refitted once
        res = y - X @ beta
        h = np.einsum("ij,jk,ik->i", X, np.linalg.inv(X.T @ X), X)
        n, k = X.shape
        s2 = (res ** 2).sum() / (n - k)
        r_int = res / np.sqrt(s2 * (1 - h))
        t_ext = r_int * np.sqrt((n - k - 1) / (n - k - r_int ** 2))
        keep = np.abs(t_ext) < 2.5
        beta2, *_ = np.linalg.lstsq(X[keep], y[keep], rcond=None)
        pp = plan.loc[round(chill, 2)]
        rows.append({"chill_nc": chill, "temperature": T, "clones": ";".join(sorted(clones)), "points": n,
                     "points_removed": int((~keep).sum()), "rate_obs": beta[1], "rate_obs_no_outliers": beta2[1],
                     "portions_plan": pp.plan_portions, "portions_recomputed": pp.portions_recomputed})
    lab = pd.DataFrame(rows)
    out = []
    variants = {"primary (plan portions; all points)": ("portions_plan", "rate_obs"),
                "sensitivity: portions recomputed from NEWA Geneva": ("portions_recomputed", "rate_obs"),
                "sensitivity: studentized residual >= 2.5 removed": ("portions_plan", "rate_obs_no_outliers")}
    for name, (pc, rc) in variants.items():
        P = lab[pc].to_numpy(float)
        T = lab.temperature.to_numpy(float)
        psi = 1 / (1 + np.exp(-p.tlimb * (np.log(P) - np.log(TLIME))))
        tth = p.tliml + (p.tlimh - p.tliml) / (1 + np.exp(p.tlimb * (np.log(P) - np.log(TLIME))))
        implied = psi * nyus1_kdeacc(T, T, p)
        for grp, sel in [("all experiments", np.ones(len(T), bool)), ("T >= fitted T_th", T >= tth),
                         ("T < fitted T_th", T < tth)]:
            if not sel.any():
                out.append({"variant": name, "group": grp, "n": 0})
                continue
            o, i = lab[rc].to_numpy(float)[sel], implied[sel]
            mtr = metrics(o, i)
            slope = float(np.polyfit(i, o, 1)[0]) if sel.sum() > 1 and i.std() > 0 else np.nan
            out.append({"variant": name, "group": grp, **mtr, "slope_obs_on_implied": slope})
    return pd.DataFrame(out), lab


def main():
    warnings.simplefilter("ignore")
    t_start = time.time()
    e = read_field(FIELD)
    vers = versions(e)
    names = list(vers)
    daily = weather()
    winters = build_winters(daily, vers)
    m_all = {k: m_from(v.LTE_C) for k, v in vers.items()}
    seasons = list(SEASONS)
    targets = [(k, (0, 1, 2), m_all[k]) for k in names]
    prim = vers["primary"]
    lowo_m = {}
    for w in range(3):
        keep = tuple(x for x in range(3) if x != w)
        lowo_m[w] = m_from(prim[prim.season.isin([seasons[x] for x in keep])].LTE_C)
        targets.append(("primary", keep, lowo_m[w]))
    print("m per version:", m_all, "| leave-one-winter-out m:", lowo_m, flush=True)
    res = fit(targets, names, winters)

    rows = []
    for k in names:
        r = res[(k, (0, 1, 2))]
        p = params(r["final"]["combo"], m_all[k])
        o = vers[k]
        pred = predict(daily, o, p)
        mt = metrics(o.LTE_C, pred)
        assert abs(mt["rmse"] - r["final"]["rmse"]) < 1e-9, (k, mt["rmse"], r["final"]["rmse"])
        per = {f"rmse_{s}": metrics(o.LTE_C[o.season == s], pred[o.season == s])["rmse"] for s in seasons}
        inside = inside_original(r["final"]["combo"])
        rows.append({"version": k, "values": len(o), "m": m_all[k], **{x: r["final"]["combo"][x] for x in ORDER},
                     **mt, **per, "combos_with_equal_rmse": r["final"]["combos_with_equal_rmse"],
                     "edge_rule": "; ".join(f"{a} {b}" for a, b in r["edges"].items()) or "not needed",
                     "at_edge_after_rule": "; ".join(f"{a} {b}" for a, b in edges(r["final"]["combo"], r["grid"]).items())
                     if r["edges"] else "",
                     "outside_original_ranges": "; ".join(x for x in ORDER if not inside[x]) or "none"})
    fitdf = pd.DataFrame(rows)

    val = []
    held = []
    for w in range(3):
        keep = tuple(x for x in range(3) if x != w)
        r = res[("primary", keep)]
        p = params(r["final"]["combo"], lowo_m[w])
        o = prim[prim.season == seasons[w]]
        pred = predict(daily, o, p)
        held.append((o.LTE_C, pred))
        val.append({"analysis": "leave one winter out (V. amurensis fit)", "held_out": seasons[w], "m": lowo_m[w],
                    **{x: r["final"]["combo"][x] for x in ORDER},
                    "edge_rule": "; ".join(f"{a} {b}" for a, b in r["edges"].items()) or "not needed",
                    **metrics(o.LTE_C, pred)})
    val.append({"analysis": "leave one winter out (V. amurensis fit)", "held_out": "pooled",
                **metrics(pd.concat([h[0] for h in held]), pd.concat([h[1] for h in held]))})
    conc = NYUS1[("Concord", 50)]
    pc = predict(daily, prim, conc)
    for s in seasons:
        sel = prim.season == s
        val.append({"analysis": "benchmark: Concord NYUS.1 parameters", "held_out": s, **metrics(prim.LTE_C[sel], pc[sel])})
    val.append({"analysis": "benchmark: Concord NYUS.1 parameters", "held_out": "pooled", **metrics(prim.LTE_C, pc)})
    valdf = pd.DataFrame(val)

    inv = pd.read_csv(ROOT / "docs/phase4/amurensis_lab_inventory.csv")
    plan = inv.groupby(inv.Chill.round(2)).agg(plan_portions=("plan_portions", "first"),
                                               portions_recomputed=("plan_portions_recomputed", "first"))
    plan.loc[363.28, "portions_recomputed"] = plan.loc[363.28, "plan_portions"]   # plan date queried; not used
    final = params(res[("primary", (0, 1, 2))]["final"]["combo"], m_all["primary"])
    labdf, labexp = lab_check(final, plan)

    OUT.mkdir(parents=True, exist_ok=True)
    fitdf.to_csv(OUT / "amurensis_fit.csv", index=False, float_format="%.4f")
    valdf.to_csv(OUT / "amurensis_validation.csv", index=False, float_format="%.4f")
    labdf.to_csv(OUT / "amurensis_lab_check.csv", index=False, float_format="%.4f")
    (ROOT / "outputs/phase5").mkdir(parents=True, exist_ok=True)          # per-experiment rates: not committed
    labexp.to_csv(ROOT / "outputs/phase5/amurensis_lab_rates.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
    print(fitdf.to_string(index=False)); print(valdf.to_string(index=False)); print(labdf.to_string(index=False))
    print(f"total {time.time() - t_start:.0f} s")


if __name__ == "__main__":
    main()
