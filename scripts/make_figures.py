"""Figures for RESULTS.md (no new analysis: every number comes from the committed outputs, and the H-A1 curve is the
registered model refitted exactly as in scripts/historical_analyses.py).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\make_figures.py

Outputs: docs/figures/fig_a_false_spring_change.png, fig_b_midwinter_kill.png, fig_c_hb1_effects.png,
fig_d_ha1_historical.png
Palette: dataviz reference categorical slots 1-3 (validated: CVD and normal-vision separation pass; slot 3 below 3:1
contrast, so every series is also direct-labelled or marker-coded).
"""
from __future__ import annotations

import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "figures"
P6, P6B = ROOT / "docs/phase6", ROOT / "docs/phase6b"
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e6e5e1", "#fcfcfb"
CV = {"Concord": (BLUE, "o"), "Cabernet Sauvignon": (ORANGE, "s"), "Riesling": (AQUA, "^")}
REG = {"primorsky": "Primorsky", "minusinsk": "Minusinsk", "finger_lakes": "Finger Lakes", "mountain_grove": "Mountain Grove",
       "tampa": "Tampa", "santa_cruz_mtns": "Santa Cruz Mtns"}
COLD = ["primorsky", "minusinsk", "finger_lakes", "mountain_grove"]


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def screened():
    s = pd.read_csv(P6 / "screening_rule_a.csv")
    return {(r, p): set(g[~g.excluded].model) for (r, p), g in s.groupby(["region", "product"])}


def fig_a():
    c = pd.read_csv(P6B / "per_model_changes.csv")
    c = c[(c.route == "QDM") & (c.baseline == "station-corrected") & (c.scenario == "ssp245") & (c.period == "2071-2100")]
    scr = screened()
    c = c[[m in scr.get((r, p), set()) for m, r, p in zip(c.model, c.region, c["product"])]]
    am = pd.read_csv(P6B / "amurensis_future.csv")
    am = am[am.screened & (am.scenario == "ssp245") & (am.period == "2071-2100")]
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=200)
    style(ax)
    xs = []
    groups = list(CV.items()) + [("V. amurensis (exploratory)", (YELLOW, "D"))]
    for i, region in enumerate(COLD):
        for j, (cv, (col, mk)) in enumerate(groups):
            for k, prod in enumerate(["NEX", "ISIMIP"]):
                if cv.startswith("V. amurensis"):
                    g = am[(am.region == region) & (am["product"] == prod)].change_fsf
                else:
                    g = c[(c.region == region) & (c.outcome == f"FSF {cv}") & (c["product"] == prod)].change
                if g.empty:
                    continue
                x = i * 5 + j + (k - 0.5) * 0.32
                ax.vlines(x, g.min(), g.max(), color=col, lw=2, alpha=0.45)
                ax.plot(x, g.median(), mk, color=col, ms=7, mec=col if prod == "ISIMIP" else SURF, mew=1.5,
                        mfc=col if prod == "NEX" else SURF, label=f"{cv} ({prod})" if i == 0 else None)
        xs.append(i * 5 + 1.5)
    ax.axhline(0, color=INK2, lw=1)
    for v in (0.10, -0.10):
        ax.axhline(v, color=INK2, lw=0.8, ls=(0, (3, 3)))
    ax.text(len(COLD) * 5 - 1.6, 0.105, "SESOI ±0.10", color=INK2, fontsize=8, ha="right", va="bottom")
    ax.set_xticks(xs, [REG[r] + ("\n(confirmatory H-A3)" if r in ("primorsky", "minusinsk") else "\n(two-sided, reported)")
                       for r in COLD], fontsize=9, color=INK)
    ax.set_ylabel("Change in false-spring frequency\n(share of seasons, 2071–2100 minus 1985–2014)", color=INK, fontsize=9)
    ax.set_title("(a) Projected change in false-spring frequency (V. amurensis: exploratory), SSP2-4.5, 2071–2100\n"
                 "dot = ensemble median (filled NEX, open ISIMIP); line = range of screened models", fontsize=10, color=INK, loc="left")
    ax.legend(fontsize=7.5, ncol=3, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / "fig_a_false_spring_change.png", facecolor=SURF)


def fig_b():
    m = pd.read_csv(P6B / "midwinter_kill.csv")
    m = m[(m.scenario == "ssp245") & (m.period == "2071-2100") & m.region.isin(COLD)]
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=200)
    style(ax)
    ticks, labels = [], []
    for i, region in enumerate(COLD):
        for j, (cv, (col, mk)) in enumerate(CV.items()):
            g = m[(m.region == region) & (m.cultivar == cv)]
            if g.empty:
                continue
            x = i * 4 + j
            base, fut = g.baseline_share.iloc[0], g.future_share_median.median()
            ax.plot([x, x], [base, fut], color=col, lw=2)
            ax.plot(x, base, mk, color=col, ms=7, mfc=SURF, mec=col, mew=1.5)
            ax.plot(x, fut, mk, color=col, ms=7, mec=SURF, mew=1.2)
        ticks.append(i * 4 + 1)
        labels.append(REG[region])
    ax.set_xticks(ticks, labels, fontsize=9, color=INK)
    ax.set_ylim(-0.03, 1.05)
    ax.set_ylabel("Share of seasons with predicted\nmidwinter kill (uncovered vines)", color=INK, fontsize=9)
    ax.set_title("(b) Midwinter kill alongside the spring results: open = 1985–2014, filled = 2071–2100 (SSP2-4.5, model median)",
                 fontsize=10, color=INK, loc="left")
    handles = [plt.Line2D([], [], color=c, marker=mk, ls="-", label=cv) for cv, (c, mk) in CV.items()]
    ax.legend(handles=handles, fontsize=8, frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / "fig_b_midwinter_kill.png", facecolor=SURF)


def fig_c():
    e = pd.read_csv(P6B / "projB_effects.csv")
    rb = pd.read_csv(P6 / "screening_rule_b.csv")
    keep = {r: set(g[~g.excluded].model) for r, g in rb.groupby("region")}
    p = e[(e.scenario == "ssp245") & (e.period == "2071-2100") & (e.layer == "soil2") & e.threshold.str.startswith("LT50")
          & e["mask"].isin(["none", "500 m (primary)"])]
    p = p[[m in keep.get(r, set()) for m, r in zip(p.model, p.region)]]
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
    style(ax)
    parts = [("S1_air", "air-temperature effect", BLUE, "o"), ("S1_snow", "snow-insulation effect", ORANGE, "s"),
             ("S1_total", "net change", INK, "D")]
    for i, region in enumerate(COLD):
        g = p[p.region == region]
        for j, (col, lab, c, mk) in enumerate(parts):
            x = i * 4 + j
            ax.vlines(x, g[col].min(), g[col].max(), color=c, lw=2, alpha=0.45)
            ax.plot(x, g[col].median(), mk, color=c, ms=7, mec=SURF, mew=1.2, label=lab if i == 0 else None)
        note = " (per-model only)" if region == "mountain_grove" else ""
        ax.text(i * 4 + 1, ax.get_ylim()[1] if False else -24, f"baseline {g.E_hist.iloc[0]:.1f} d{note}", ha="center",
                fontsize=7.5, color=INK2)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks([i * 4 + 1 for i in range(len(COLD))], [REG[r] for r in COLD], fontsize=9, color=INK)
    ax.set_ylabel("Change in root-zone exposure\n(days per winter below −5.8 °C, layer 2)", color=INK, fontsize=9)
    ax.set_title("(c) H-B1 (descriptive; corrected QDM): air vs snow effects for buried vines, SSP2-4.5, 2071–2100 (S1 snow)\n"
                 "dot = median, line = range of Rule B-screened models", fontsize=10, color=INK, loc="left")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "fig_c_hb1_effects.png", facecolor=SURF)


def fig_d():
    site = pd.read_pickle(ROOT / "outputs/phase6/outcomes_site.pkl")
    d = site[(site.series == "station-corrected") & (site.daydef == "local")].copy()
    y = "fs|NYUS.1 Concord LT50"
    d["yy"] = d[y].astype(float)
    d["zw"] = (d.wvi - d.wvi.mean()) / d.wvi.std(ddof=1)
    d["zm"] = (d.mdst - d.mdst.mean()) / d.mdst.std(ddof=1)
    groups = pd.factorize(d.region.astype(str) + "|" + d.season.astype(str))[0]
    res = smf.logit("yy ~ zw + zm + C(region)", d).fit(cov_type="cluster", cov_kwds={"groups": groups}, disp=0)
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
    style(ax)
    grid = np.linspace(-2.2, 2.6, 60)
    base = d.copy()
    curves = []
    for z in grid:
        base["zw"] = z
        curves.append(res.predict(base).mean())
    ax.plot(grid, curves, color=BLUE, lw=2, label="registered model (average over sites and seasons)")
    d["bin"] = pd.cut(d.zw, np.arange(-2.5, 3.1, 0.5))
    b = d.groupby("bin", observed=True).agg(z=("zw", "mean"), p=("yy", "mean"), n=("yy", "size"))
    b = b[b.n >= 20]
    ax.plot(b.z, b.p, "o", color=ORANGE, ms=6, mec=SURF, label="observed share (bins of 0.5 SD, n ≥ 20)")
    ax.set_xlabel("Winter temperature variability (WVI), standardized (SD units)", color=INK, fontsize=9)
    ax.set_ylabel("Probability of a false spring\n(Concord, NYUS.1, LT50)", color=INK, fontsize=9)
    ax.set_title("(d) H-A1 (confirmatory, historical 1951–2025, 14 station-corrected sites): supported at site level\n"
                 "+0.068 per SD (95% CI 0.028–0.108); area level not supported", fontsize=10, color=INK, loc="left")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "fig_d_ha1_historical.png", facecolor=SURF)


def main():
    warnings.simplefilter("ignore")
    OUT.mkdir(parents=True, exist_ok=True)
    fig_a(); fig_b(); fig_c(); fig_d()


if __name__ == "__main__":
    main()
