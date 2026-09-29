"""Random-effects meta-analysis of deficit-irrigation effects on grape outcomes.

Usage:
    python -m coldvine.meta --config config.yaml

Reads the extraction sheet (one row per treatment-vs-control comparison), computes
log response ratios, and for each outcome fits:
  * an overall REML random-effects model
  * one mixed-effects meta-regression per moderator (e.g. stress timing, cultivar
    hydraulic class), with standard errors clustered by study because most papers
    contribute several non-independent comparisons.

For a publication, cross-check key models against R's metafor (rma.mv with
study/effect random effects); see README.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, stats

from coldvine.config import load_config


# ---------------------------------------------------------------- effect sizes
def fill_sd(mean_sd, se, n):
    """Use the SD if reported, otherwise convert SE -> SD."""
    sd = pd.to_numeric(mean_sd, errors="coerce")
    se = pd.to_numeric(se, errors="coerce")
    return sd.fillna(se * np.sqrt(pd.to_numeric(n, errors="coerce")))


def log_response_ratio(df: pd.DataFrame) -> pd.DataFrame:
    """lnRR = ln(Xt/Xc); var = SDt^2/(nt Xt^2) + SDc^2/(nc Xc^2) (Hedges et al. 1999)."""
    d = df.copy()
    for c in ("mean_t", "mean_c", "n_t", "n_c"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["sd_t_f"] = fill_sd(d.get("sd_t"), d.get("se_t"), d["n_t"])
    d["sd_c_f"] = fill_sd(d.get("sd_c"), d.get("se_c"), d["n_c"])
    ok = (d["mean_t"] > 0) & (d["mean_c"] > 0) & (d["n_t"] > 1) & (d["n_c"] > 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        d["yi"] = np.where(ok, np.log(d["mean_t"] / d["mean_c"]), np.nan)
        d["vi"] = np.where(ok, d["sd_t_f"] ** 2 / (d["n_t"] * d["mean_t"] ** 2)
                           + d["sd_c_f"] ** 2 / (d["n_c"] * d["mean_c"] ** 2), np.nan)
    d["effect_excluded_reason"] = np.select(
        [~ok, d["vi"].isna()], ["non-positive mean or n<2", "no SD/SE reported"], "")
    return d


# ---------------------------------------------------------------- models
def reml_tau2(y, v, X) -> float:
    """Between-study variance by restricted maximum likelihood."""
    def neg_rll(log_t2):
        t2 = np.exp(log_t2)
        w = 1.0 / (v + t2)
        XtWX = X.T @ (X * w[:, None])
        beta = np.linalg.solve(XtWX, X.T @ (w * y))
        r = y - X @ beta
        return 0.5 * (np.sum(np.log(v + t2)) + np.linalg.slogdet(XtWX)[1] + np.sum(w * r ** 2))
    res = optimize.minimize_scalar(neg_rll, bounds=(-20, 5), method="bounded")
    t2 = float(np.exp(res.x))
    return 0.0 if t2 < 1e-8 else t2


def fit(y, v, X, cluster=None) -> dict:
    """Mixed-effects model: y = X b + u + e,  u~N(0,tau2), e~N(0,v).
    Returns model-based and (if cluster given) cluster-robust inference."""
    y, v, X = np.asarray(y, float), np.asarray(v, float), np.asarray(X, float)
    k, p = X.shape
    t2 = reml_tau2(y, v, X)
    w = 1.0 / (v + t2)
    bread = np.linalg.inv(X.T @ (X * w[:, None]))
    beta = bread @ X.T @ (w * y)
    V = bread
    df_t = np.inf
    if cluster is not None:
        cl = pd.factorize(np.asarray(cluster))[0]
        m = cl.max() + 1
        if m > p:
            e = y - X @ beta
            meat = np.zeros((p, p))
            for j in range(m):
                idx = cl == j
                g = X[idx].T @ (w[idx] * e[idx])
                meat += np.outer(g, g)
            V = bread @ meat @ bread * m / (m - p)   # CR1 small-sample correction
            df_t = m - p
    se = np.sqrt(np.diag(V))
    # Heterogeneity (fixed-effect Q, I^2 for intercept-only interpretability)
    w0 = 1.0 / v
    b0 = np.linalg.solve(X.T @ (X * w0[:, None]), X.T @ (w0 * y))
    Q = float(np.sum(w0 * (y - X @ b0) ** 2))
    c = np.sum(w0) - np.sum(w0 ** 2) / np.sum(w0)
    I2 = max(0.0, (Q - (k - p)) / Q) * 100 if Q > 0 else 0.0
    tcrit = stats.t.ppf(0.975, df_t) if np.isfinite(df_t) else stats.norm.ppf(0.975)
    pvals = 2 * (stats.t.sf(np.abs(beta / se), df_t) if np.isfinite(df_t) else stats.norm.sf(np.abs(beta / se)))
    return {"beta": beta, "se": se, "lo": beta - tcrit * se, "hi": beta + tcrit * se,
            "p": pvals, "V": V, "tau2": t2, "Q": Q, "df_Q": k - p, "I2": I2, "k": k, "df_t": df_t}


def pct(lnrr):
    """Back-transform lnRR to % change vs control."""
    return (np.exp(lnrr) - 1) * 100


# ---------------------------------------------------------------- analyses
def overall(d: pd.DataFrame) -> dict:
    X = np.ones((len(d), 1))
    r = fit(d["yi"], d["vi"], X, cluster=d["study_id"])
    return {"k_effects": r["k"], "n_studies": d["study_id"].nunique(),
            "lnRR": r["beta"][0], "ci_lo": r["lo"][0], "ci_hi": r["hi"][0], "p": r["p"][0],
            "pct_change": pct(r["beta"][0]), "pct_lo": pct(r["lo"][0]), "pct_hi": pct(r["hi"][0]),
            "tau2": r["tau2"], "I2": r["I2"], "Q": r["Q"]}


def moderator(d: pd.DataFrame, mod: str, min_studies: int) -> pd.DataFrame | None:
    """Subgroup means via a no-intercept meta-regression; drops thin levels."""
    d = d[d[mod].notna() & (d[mod].astype(str).str.strip() != "")].copy()
    counts = d.groupby(mod)["study_id"].nunique()
    keep = counts[counts >= min_studies].index
    d = d[d[mod].isin(keep)]
    if len(keep) < 2:
        return None
    X = pd.get_dummies(d[mod]).astype(float)
    r = fit(d["yi"], d["vi"], X.values, cluster=d["study_id"])
    # Omnibus Wald test that all levels are equal, using the cluster-robust vcov
    q = len(keep) - 1
    L = np.hstack([-np.ones((q, 1)), np.eye(q)])
    diff = L @ r["beta"]
    W = float(diff @ np.linalg.pinv(L @ r["V"] @ L.T) @ diff)
    # F approximation with cluster df is more honest than chi2 when studies are few
    p_omni = stats.f.sf(W / q, q, r["df_t"]) if np.isfinite(r["df_t"]) else stats.chi2.sf(W, q)
    rows = []
    for i, lvl in enumerate(X.columns):
        rows.append({"moderator": mod, "level": lvl,
                     "n_studies": int(counts[lvl]), "k_effects": int((d[mod] == lvl).sum()),
                     "pct_change": pct(r["beta"][i]), "pct_lo": pct(r["lo"][i]), "pct_hi": pct(r["hi"][i]),
                     "tau2_residual": r["tau2"], "omnibus_p": p_omni})
    return pd.DataFrame(rows)


def small_study_test(d: pd.DataFrame) -> float:
    """Egger-type test: regress yi on sqrt(vi) in the RE model; returns p for the slope."""
    X = np.column_stack([np.ones(len(d)), np.sqrt(d["vi"])])
    r = fit(d["yi"], d["vi"], X, cluster=d["study_id"])
    return float(r["p"][1])


def forest(d: pd.DataFrame, ov: dict, title: str, path: Path, max_rows=60):
    d = d.sort_values("yi").tail(max_rows)
    lab = d["study_id"].astype(str) + " | " + d.get("cultivar", "").astype(str)
    h = max(3, 0.22 * len(d) + 1.5)
    fig, ax = plt.subplots(figsize=(7, h))
    yv = np.arange(len(d))
    se = np.sqrt(d["vi"])
    ax.errorbar(pct(d["yi"]), yv, xerr=[pct(d["yi"]) - pct(d["yi"] - 1.96 * se),
                                        pct(d["yi"] + 1.96 * se) - pct(d["yi"])],
                fmt="s", ms=3, lw=0.8, color="0.3")
    ax.axvline(0, color="k", lw=0.6)
    ax.axvspan(ov["pct_lo"], ov["pct_hi"], color="C3", alpha=0.15, label="Pooled 95% CI")
    ax.axvline(ov["pct_change"], color="C3", lw=1.2)
    ax.set_yticks(yv, lab, fontsize=6)
    ax.set_xlabel("% change vs well-watered control")
    ax.set_title(f"{title}  (k={ov['k_effects']}, studies={ov['n_studies']}, I²={ov['I2']:.0f}%)", fontsize=9)
    ax.legend(fontsize=7, loc="lower right")
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)


def run(df: pd.DataFrame, moderators: list[str], min_studies: int, out: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    out.mkdir(parents=True, exist_ok=True)
    d = log_response_ratio(df)
    d[d["effect_excluded_reason"] != ""].to_csv(out / "excluded_effects.csv", index=False)
    d = d[d["effect_excluded_reason"] == ""]
    summ, mods = [], []
    for outcome, g in d.groupby("outcome"):
        if g["study_id"].nunique() < 3:
            continue
        ov = overall(g); ov["outcome"] = outcome
        ov["egger_p"] = small_study_test(g) if g["study_id"].nunique() >= 10 else np.nan
        summ.append(ov)
        forest(g, ov, outcome, out / f"forest_{outcome}.png")
        for m in moderators:
            if m in g.columns:
                r = moderator(g, m, min_studies)
                if r is not None:
                    r.insert(0, "outcome", outcome); mods.append(r)
    S = pd.DataFrame(summ)
    M = pd.concat(mods, ignore_index=True) if mods else pd.DataFrame()
    S.to_csv(out / "overall_effects.csv", index=False)
    M.to_csv(out / "moderator_effects.csv", index=False)
    return S, M


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--input", help="override meta.input_csv")
    a = ap.parse_args(argv)
    cfg = load_config(a.config, "meta")
    df = pd.read_csv(a.input or cfg["input_csv"])
    S, M = run(df, cfg["moderators"], cfg["min_studies_per_level"], Path(cfg["out_dir"]))
    pd.set_option("display.width", 160)
    print(S.round(3).to_string(index=False))
    if len(M):
        print("\nModerators:\n", M.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
