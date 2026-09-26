"""Preview of screening Rule A (PREREGISTRATION.md section 7) on the historical pilot (1985-2014, 5 models).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\screening_preview.py

Historical data only. Shows which pilot models each variant of the rule would exclude, so that the PI can see
what the choice of thresholds does before fixing them. Inputs: docs/phase3/pilot_winter_metrics*.csv (box means
per winter; Minusinsk masked above 500 m) and docs/phase3/stations_<region>_metrics.csv.
Rule A: envelope = range of {ERA5-Land UTC; ERA5-Land UTC corrected by stations} widened by f * sigma / sqrt(30),
sigma = interannual SD in ERA5-Land UTC; the station correction is the mean station-minus-ERA5-Land difference on
matched windows (a ratio for WVI). A model is excluded if >= k of the 4 metrics fall outside.
Primorsky is left out: its box contains sea, and the model grids are not yet land-masked (to do).
Output: docs/phase3/screening_preview.csv (per model and metric) and screening_preview_summary.csv.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P3 = ROOT / "docs" / "phase3"
REGIONS = {"finger_lakes": "pilot_winter_metrics.csv", "minusinsk": "pilot_winter_metrics_minusinsk.csv"}
METRICS = {"sd_dtmin": "ratio", "thaw_days": "diff", "coldest_night": "diff", "mean_tmin": "diff"}
WIDEN = {"2 (draft: 2 SE)": 2.0, "1.96*sqrt2 (recommended)": 1.96 * np.sqrt(2), "3*sqrt2 (lenient)": 3 * np.sqrt(2)}


def station_correction(region: str) -> dict:
    st = pd.read_csv(P3 / f"stations_{region}_metrics.csv")
    s = st[st.source == "station (own window)"].set_index("id")
    e = st[st.source == "ERA5-Land matched window"].set_index("id")
    return {m: float((s[m] / e[m]).mean()) if kind == "ratio" else float((s[m] - e[m]).mean())
            for m, kind in METRICS.items()}


def main():
    rows = []
    for region, fname in REGIONS.items():
        w = pd.read_csv(P3 / fname)
        means = w.groupby("source")[list(METRICS)].mean()
        sigma = w[w.source == "ERA5-Land UTC"][list(METRICS)].std(ddof=1)
        corr = station_correction(region)
        era = means.loc["ERA5-Land UTC"]
        for src in [s for s in means.index if s.startswith(("NEX", "ISIMIP"))]:
            product, model = src.split(" ", 1)
            for m, kind in METRICS.items():
                refs = [era[m], era[m] * corr[m] if kind == "ratio" else era[m] + corr[m]]
                row = {"region": region, "product": product, "model": model, "metric": m, "model_value": means.loc[src, m],
                       "era5land_utc": era[m], "station_corrected": refs[1], "sigma_interannual": sigma[m]}
                for label, f in WIDEN.items():
                    half = f * sigma[m] / np.sqrt(30)
                    for use_st in (True, False):
                        r = refs if use_st else refs[:1]
                        lo, hi = min(r) - half, max(r) + half
                        row[f"outside | widen {label} | stations {'yes' if use_st else 'no'}"] = not (lo <= means.loc[src, m] <= hi)
                rows.append(row)
    per = pd.DataFrame(rows)
    per.to_csv(P3 / "screening_preview.csv", index=False, float_format="%.3f")
    flags = [c for c in per.columns if c.startswith("outside")]
    n_out = per.groupby(["region", "product", "model"])[flags].sum()
    summ = []
    for (region, product), g in n_out.groupby(level=[0, 1]):
        for c in flags:
            for k in (1, 2, 3):
                summ.append({"region": region, "product": product, "variant": c.replace("outside | ", ""), "exclude_if_at_least": k,
                             "n_excluded_of_5": int((g[c] >= k).sum()),
                             "excluded": ", ".join(g.index.get_level_values(2)[(g[c] >= k).to_numpy()])})
    summ = pd.DataFrame(summ)
    summ.to_csv(P3 / "screening_preview_summary.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
    print(per.pivot_table(index=["region", "metric"], columns="product", values="model_value", aggfunc=["min", "max"]).round(2))
    print(per.groupby(["region", "metric"])[["era5land_utc", "station_corrected", "sigma_interannual"]].first().round(2))
    print(summ.pivot_table(index=["region", "product", "variant"], columns="exclude_if_at_least", values="n_excluded_of_5"))


if __name__ == "__main__":
    main()
