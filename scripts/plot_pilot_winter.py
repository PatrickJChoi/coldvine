"""Figure: winter variability in NEX-GDDP-CMIP6 vs ISIMIP3b historical runs against ERA5-Land (pilot).

    .venv\\Scripts\\python scripts\\plot_pilot_winter.py      # reads docs/phase3/pilot_winter_summary.csv

Small multiples, one axis per metric. Rows = models; colour = product (categorical slots 1-2 of the dataviz
reference palette); grey vertical lines = ERA5-Land with local-standard-time days (solid) and UTC days (dashed).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
COLORS = {"NEX": "#2a78d6", "ISIMIP": "#eb6834"}
METRICS = [("sd_dtmin", "Day-to-day SD of Tmin (°C)"), ("sd_tmin", "SD of daily Tmin (°C)"),
           ("coldest_night", "Coldest night (°C)")]

s = pd.read_csv(ROOT / "docs" / "phase3" / "pilot_winter_summary.csv", index_col="source")
models = sorted({i.split(" ", 1)[1] for i in s.index if not i.startswith("ERA5")})
fig, axs = plt.subplots(1, 3, figsize=(11.5, 3.9), sharey=True, facecolor=SURFACE)
for ax, (col, label) in zip(axs, METRICS):
    ax.set_facecolor(SURFACE)
    ax.axvline(s.loc["ERA5-Land local", col], color=INK_2, lw=1.4, zorder=1)
    ax.axvline(s.loc["ERA5-Land UTC", col], color=INK_2, lw=1.4, ls=(0, (4, 3)), zorder=1)
    for k, (prod, c) in enumerate(COLORS.items()):
        y = [i + (k - 0.5) * 0.28 for i in range(len(models))]
        ax.scatter([s.loc[f"{prod} {m}", col] for m in models], y, s=64, color=c, edgecolor=SURFACE,
                   linewidth=2, zorder=3, label=f"{prod} (bias-adjusted)")
    ax.set_title(label, fontsize=10, color=INK, loc="left")
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(colors=INK_2, labelsize=8.5)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
axs[0].set_yticks(range(len(models)), models, color=INK)
axs[0].invert_yaxis()
axs[0].plot([], [], color=INK_2, lw=1.4, label="ERA5-Land, local days")
axs[0].plot([], [], color=INK_2, lw=1.4, ls=(0, (4, 3)), label="ERA5-Land, UTC days")
fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False, fontsize=9,
           labelcolor=INK, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("Finger Lakes box, DJF winters 1986–2014: historical runs vs ERA5-Land", x=0.01, ha="left",
             fontsize=11.5, color=INK)
fig.tight_layout(rect=(0, 0.08, 1, 0.95))
out = ROOT / "docs" / "phase3" / "pilot_winter_variability.png"
fig.savefig(out, dpi=170, facecolor=SURFACE); plt.close(fig)
print(out)
