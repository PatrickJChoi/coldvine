"""POST HOC diagnostic for figure (d) (not registered; decides nothing; H-A1 stays as registered).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\posthoc_fig_d_by_region.py

Question: does the flattening of the pooled binned false-spring shares at high WVI reflect region composition (which
regions supply the high-WVI winters) or a non-linear relationship within regions?
Same data and standardization as figure (d): station-corrected sites, local days, Concord NYUS.1 LT50, WVI standardized
over all site-seasons. Left: binned shares within each region (bins of 0.5 SD, n >= 10 shown). Right: residualized for
region (outcome minus its region mean, WVI minus its region mean), binned over all regions (n >= 20).
Outputs: docs/figures/posthoc_fig_d_by_region.png, docs/phase6/posthoc_fig_d_bins.csv (counts and shares only)
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from make_figures import AQUA, BLUE, INK, INK2, ORANGE, REG, SURF, YELLOW, style

ROOT = Path(__file__).resolve().parents[1]
COL = {"finger_lakes": (BLUE, "o"), "mountain_grove": (ORANGE, "s"), "minusinsk": (AQUA, "^"), "primorsky": (YELLOW, "D")}
EDGES = np.arange(-2.5, 3.1, 0.5)


def data() -> pd.DataFrame:
    site = pd.read_pickle(ROOT / "outputs/phase6/outcomes_site.pkl")
    d = site[(site.series == "station-corrected") & (site.daydef == "local")].copy()
    d["yy"] = d["fs|NYUS.1 Concord LT50"].astype(float)
    d["zw"] = (d.wvi - d.wvi.mean()) / d.wvi.std(ddof=1)
    d["y_res"] = d.yy - d.groupby("region").yy.transform("mean")
    d["zw_res"] = d.zw - d.groupby("region").zw.transform("mean")
    return d


def bins(d: pd.DataFrame, x: str, y: str) -> pd.DataFrame:
    return d.assign(bin=pd.cut(d[x], EDGES)).groupby("bin", observed=True).agg(z=(x, "mean"), share=(y, "mean"),
                                                                                n=(y, "size")).reset_index()


def main():
    d = data()
    rows = []
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4), dpi=200)
    for ax in (a1, a2):
        style(ax)
    for region, (c, mk) in COL.items():
        b = bins(d[d.region == region], "zw", "yy")
        rows += [{"panel": "within region", "region": region, **r} for r in b.to_dict("records")]
        b = b[b.n >= 10]
        a1.plot(b.z, b.share, "-", color=c, lw=1.5, alpha=0.6)
        a1.plot(b.z, b.share, mk, color=c, ms=6, mec=SURF, label=f"{REG[region]} (n = {(d.region == region).sum()})")
    pooled = bins(d, "zw", "yy")
    rows += [{"panel": "pooled (figure d)", "region": "all", **r} for r in pooled.to_dict("records")]
    p = pooled[pooled.n >= 20]
    a1.plot(p.z, p.share, "x", color=INK, ms=7, label="pooled, as in figure (d)")
    a1.set_xlabel("WVI, standardized (SD units)", color=INK, fontsize=9)
    a1.set_ylabel("Share of seasons with a false spring\n(Concord, NYUS.1, LT50)", color=INK, fontsize=9)
    a1.set_title("Binned shares within each region (n ≥ 10)", fontsize=9.5, color=INK, loc="left")
    a1.legend(fontsize=7.5, frameon=False, loc="upper left")
    r = bins(d, "zw_res", "y_res")
    rows += [{"panel": "residualized for region", "region": "all", **x} for x in r.to_dict("records")]
    r = r[r.n >= 20]
    a2.axhline(0, color=INK2, lw=1)
    a2.plot(r.z, r.share, "o", color=BLUE, ms=6, mec=SURF, label="binned mean (n ≥ 20)")
    k = np.polyfit(d.zw_res, d.y_res, 1)
    g = np.linspace(r.z.min(), r.z.max(), 20)
    a2.plot(g, np.polyval(k, g), color=INK2, lw=1, ls=(0, (3, 3)), label=f"least-squares line (slope {k[0]:+.3f} per SD)")
    a2.set_xlabel("WVI minus its region mean (SD units)", color=INK, fontsize=9)
    a2.set_ylabel("False spring minus its region share", color=INK, fontsize=9)
    a2.set_title("Residualized for region", fontsize=9.5, color=INK, loc="left")
    a2.legend(fontsize=7.5, frameon=False, loc="upper left")
    fig.suptitle("Post hoc diagnostic for figure (d) (not registered; decides nothing): region composition vs within-region shape",
                 fontsize=10, color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(ROOT / "docs/figures/posthoc_fig_d_by_region.png", facecolor=SURF)
    out = pd.DataFrame(rows).assign(bin=lambda x: x.bin.astype(str))
    out.to_csv(ROOT / "docs/phase6/posthoc_fig_d_bins.csv", index=False, float_format="%.4f")
    print(out[out.n >= 10].to_string())


if __name__ == "__main__":
    main()
