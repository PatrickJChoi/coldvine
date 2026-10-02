"""Inventory and consistency checks of the V. amurensis data received 2026-10-02 (Amendment 2, task a-b; no fitting).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\amurensis_inventory.py

Inputs (git-ignored, not committed): data/raw/amurensis/kovaleski_2026-10-02/ (DeaccAmur.csv, Experimental
Plan_Patrick.xlsx), data/raw/amurensis/londo_2026-10-02/amurensis_LTE_2012-2015.xlsx, the AoB PLANTS supplement in
literature/, and NEWA Geneva hourly weather from the NYUS.1 repository (chill portions recomputed with
coldvine.chill, accumulated from 1 August). Outputs hold counts, dates, units, ranges and check results, no per-date or per-bud LTE values:
  docs/phase4/amurensis_lab_inventory.csv    per clone x chill x temperature
  docs/phase4/amurensis_field_inventory.csv  per winter x accession x sampling date
  docs/phase4/amurensis_checks.csv           every check and its result
"""
from __future__ import annotations

import re
import warnings
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.amurensis import field_means, read_deacc, read_field, read_plan, split_day0
from coldvine.chill import dynamic_model

ROOT = Path(__file__).resolve().parents[1]
K = ROOT / "data/raw/amurensis/kovaleski_2026-10-02"
L = ROOT / "data/raw/amurensis/londo_2026-10-02/amurensis_LTE_2012-2015.xlsx"
SUPPL = ROOT / "literature/ply066_suppl_supplementary_information.docx"
NEWA = ROOT / "data/raw/external/NYUS.1_CHmodel/DataWeather.csv"
OUT = ROOT / "docs" / "phase4"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
VALUE = re.compile(r"(?<![\d/])-\d+(?:\.\d+)?(?:\s*°C)?")          # negative temperatures quoted in the source flags


def table_s1_amurensis() -> pd.DataFrame:
    """V. amurensis rows of Supplementary Table S1 (chill rounded as printed, T, length, interval, use codes)."""
    root = ET.fromstring(zipfile.ZipFile(SUPPL).read("word/document.xml"))
    tbl = next(root.iter(W + "tbl"))
    rows, inside = [], False
    for tr in tbl.iter(W + "tr"):
        cells = ["".join(t.text or "" for t in tc.iter(W + "t")).strip() for tc in tr.findall(W + "tc")]
        if cells and cells[0]:
            inside = cells[0] == "V. amurensis"
        if inside and len(cells) >= 8:
            rows.append({"s1_chill": float(cells[1]), "temperature": int(cells[2]), "s1_length_d": int(cells[3]),
                         "s1_interval_d": float(cells[4]), "s1_use": "".join(cells[5:8]) or "none"})
    return pd.DataFrame(rows)


def portions_at(w: pd.DataFrame, date: pd.Timestamp) -> float:
    """Day-mean chill portions on `date`, accumulated hourly from 1 August of that season (NYUS.1 convention)."""
    y0 = date.year if date.month >= 8 else date.year - 1
    s = w[(w.DateTime >= f"{y0}-08-01") & (w.DateTime < date + pd.Timedelta(days=1))]
    cum = dynamic_model(s.TempC.to_numpy())
    return float(cum[(s.DateTime.dt.normalize() == date).to_numpy()].mean())


def main():
    warnings.simplefilter("ignore")                                      # openpyxl: unsupported extensions
    checks = []
    add = lambda c, r, d="": checks.append({"check": c, "result": r, "detail": d})

    # ---- lab data
    raw = (K / "DeaccAmur.csv").read_bytes()
    add("DeaccAmur.csv line endings", "CR only" if b"\n" not in raw else "has LF", f"{raw.count(b'\r')} CR, {raw.count(b'\n')} LF")
    d = read_deacc(K / "DeaccAmur.csv")
    add("DeaccAmur.csv rows", str(len(d)), "Table S2 gives N = 730 for V. amurensis")
    add("species", ";".join(d.Species.unique()))
    add("rows per clone", "; ".join(f"{k} {v}" for k, v in d.clone.value_counts().items()))
    add("LTE stored as positive magnitudes", str(bool((d.LTE > 0).all())), f"range {d.LTE.min()} to {d.LTE.max()} (degC below zero)")
    field0, treat = split_day0(d)                                         # raises if day-0 repeats differ
    add("day-0 rows identical across temperatures within each collection", "True",
        f"{int((d.Day == 0).sum())} day-0 rows -> {len(field0)} field measurements; {len(field0) + len(treat)} rows after deduplication")
    plan = read_plan(K / "Experimental Plan_Patrick.xlsx")
    w = pd.read_csv(NEWA, usecols=["DateTime", "TempC"])
    w["DateTime"] = pd.to_datetime(w.DateTime, format="%m/%d/%y %H:%M")
    plan["portions_recomputed"] = [round(portions_at(w, t), 1) if pd.notna(t) else np.nan for t in plan.date]
    dated = plan[~plan.label_row]
    diff = (dated.portions_recomputed - dated.portions)
    add("plan Portions vs recomputed (NEWA Geneva, from 1 Aug), dated experiments", f"max |diff| {diff.abs().max():.1f} CP",
        "; ".join(f"{e} {p:.1f} vs {q:.1f}" for e, p, q in zip(dated.experiment, dated.portions, dated.portions_recomputed)))
    lab_row = plan[plan.label_row].iloc[0]
    y = lab_row.date.year
    s = w[(w.DateTime >= f"{y}-08-01") & (w.DateTime < f"{y + 1}-01-01")]
    daily = pd.Series(dynamic_model(s.TempC.to_numpy()), index=s.DateTime).groupby(s.DateTime.dt.normalize().values).mean()
    reached = daily[daily >= lab_row.portions].index.min()
    add("363.28 collection date (plan: species-label row)", "suspect",
        f"plan date {lab_row.date.date()} with {lab_row.portions} CP; recomputed CP on that date {lab_row.portions_recomputed:.1f}; "
        f"{lab_row.portions} CP first reached {reached.date()}")

    # map collections to plan rows by chill and clone
    inv = d.groupby(["clone", "Chill", "Temperature"]).agg(rows=("LTE_C", "size"), days_sampled=("Day", "nunique"),
                                                           first_day=("Day", "min"), last_day=("Day", "max")).reset_index()
    inv["day0_rows_repeated"] = d[d.Day == 0].groupby(["clone", "Chill", "Temperature"]).size().reindex(
        pd.MultiIndex.from_frame(inv[["clone", "Chill", "Temperature"]])).fillna(0).astype(int).to_numpy()
    def plan_row(clone, chill):
        m = plan[(plan.chill_nc.round(2) == round(chill, 2)) & plan.amurensis_clones.str.contains(clone)]
        if m.empty:
            m = plan[plan.chill_nc.round(2) == round(chill, 2)]
        return m.iloc[0] if len(m) else None
    for col in ["experiment", "date", "portions", "portions_recomputed", "temperatures"]:
        inv["plan_" + col] = [(lambda r: None if r is None else r[col])(plan_row(c, ch)) for c, ch in zip(inv.clone, inv.Chill)]
    s1 = table_s1_amurensis()
    add("Table S1 V. amurensis experiments", str(len(s1)))
    inv["s1_chill"] = inv.Chill.map(lambda c: s1.s1_chill.iloc[(s1.s1_chill - c).abs().argmin()])
    inv = inv.merge(s1, left_on=["s1_chill", "Temperature"], right_on=["s1_chill", "temperature"], how="left").drop(columns="temperature")
    pooled = inv.groupby(["s1_chill", "Temperature"]).last_day.max().reset_index()
    m = s1.merge(pooled, left_on=["s1_chill", "temperature"], right_on=["s1_chill", "Temperature"], how="left")
    add("every Table S1 experiment present in the data (clones pooled), lengths equal to the last sampling day",
        str(bool(m.last_day.notna().all() and (m.last_day == m.s1_length_d).all())), f"{int(m.last_day.notna().sum())} of {len(s1)} matched")
    inv["flag"] = ""
    inv.loc[inv.Temperature == 13, "flag"] = "13 degC not in the paper's chamber list; plan lists '4/22' for this collection; Table S1: not used in any estimate"
    inv.loc[inv.Chill.round(2) == 363.28, "flag"] = "collection date suspect (plan species-label row 2016-12-25; 9.2 CP reached late Oct 2016)"
    for _, r in plan[~plan.label_row & (plan.amurensis_clones != "")].iterrows():
        for clone in r.amurensis_clones.split(";"):
            listed = [t for t in str(r.temperatures).split(",") if t.isdigit()]
            have = sorted(int(t) for t in d[(d.clone == clone) & (d.Chill.round(2) == round(r.chill_nc, 2))].Temperature.unique())
            missing = [t for t in listed if int(t) not in have]
            if missing:
                add(f"plan {r.experiment} ({r.date.date()}) lists {clone} at {r.temperatures} degC", "not all in data",
                    f"missing temperatures {missing}; data at this chill: {have or 'none'}")
    OUT.mkdir(parents=True, exist_ok=True)
    inv.drop(columns=["s1_interval_d"]).to_csv(OUT / "amurensis_lab_inventory.csv", index=False)

    # ---- field data
    e = read_field(L)
    sheets = pd.read_excel(L, sheet_name=None)
    b, v, fl = sheets["by_date"], sheets["validation"], sheets["flags"]
    add("field exotherms", str(len(e)), "; ".join(f"{k} {n}" for k, n in e.PI.value_counts().items()))
    add("field LTE stored as degC (negative)", str(bool((e.LTE_C < 0).all())), f"range {e.LTE_C.min()} to {e.LTE_C.max()}")
    rc = field_means(e, by_accession=True)
    med = field_means(e, how="median", by_accession=True)
    org = field_means(e, how="original", by_accession=True)
    b["PI"] = "PI " + b.PI.astype(str)
    b["sampling_date"] = pd.to_datetime(b.sampling_date)
    j = b.merge(rc, on=["season", "PI", "sampling_date"]).merge(med, on=["season", "PI", "sampling_date"], suffixes=("", "_med")) \
         .merge(org, on=["season", "PI", "sampling_date"], suffixes=("", "_org"))
    add("by_date groups reproduced from exotherms (n, mean, median, original-method mean)",
        str(bool(len(j) == len(b) == 70 and (j.n == j.n_exotherms).all() and np.allclose(j.LTE_C, j.mean_LTE_all)
                 and np.allclose(j.LTE_C_med, j.median_LTE_all) and np.allclose(j.LTE_C_org, j.mean_LTE_as_original))),
        f"{len(j)} of {len(b)} groups")
    add("original-method means equal the original summary sheets", str(bool(np.allclose(b.mean_LTE_as_original, b.original_value_summary))))
    add("workbook validation sheet", "; ".join(f"{k} {n}" for k, n in v.result.value_counts().items()))
    fi = e.groupby(["season", "PI", "sampling_date"]).agg(
        exotherms=("LTE_C", "size"), in_original_mean=("in_original_mean", "sum"),
        sheet_outlier_flags=("sheet_outlier_flag", lambda s: int((s == "outlier").sum())),
        run_notes=("block_header_note", lambda s: ";".join(sorted(set(s.dropna())))),
        run_dates=("block_header_date", lambda s: ";".join(sorted({str(pd.Timestamp(x).date()) for x in s.dropna()})))).reset_index()
    fl["date"] = fl.date.astype(str)
    def issues(season, pi, date):
        m = fl[(fl.season == season) & (fl.PI.astype(str).isin([pi.replace("PI ", ""), "both"])) & (fl.date == str(date.date()))]
        return " | ".join(VALUE.sub("[value]", t) for t in m.issue)       # no data values in committed files
    fi["source_flags"] = [issues(s_, p, t) for s_, p, t in zip(fi.season, fi.PI, fi.sampling_date)]
    fi.to_csv(OUT / "amurensis_field_inventory.csv", index=False)

    # ---- plausibility across data sets (different accessions; same species, site and winter): differences only
    pooled_f = field_means(e, how="original").set_index("sampling_date").LTE_C
    for clone, chill in [("PI 588632", 709.22), ("PI 588632", 986.04), ("PI 588635", 1016.5), ("PI 588632", 1034.68)]:
        r = plan_row(clone, chill)
        t = r["date"]
        f = pooled_f[(pooled_f.index >= t - pd.Timedelta(days=30)) & (pooled_f.index <= t + pd.Timedelta(days=30))]
        x = np.interp(float((t - f.index[0]).days), (f.index - f.index[0]).days.to_numpy(float), f.to_numpy())
        lab = field0[(field0.clone == clone) & (field0.Chill.round(2) == round(chill, 2))].LTE_C.mean()
        add(f"lab day-0 ({clone}, {t.date()}) minus field accessions' mean interpolated to that date",
            f"{lab - x:+.1f} degC", "different genotypes; plausibility only")
    pd.DataFrame(checks).to_csv(OUT / "amurensis_checks.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 160)
    print(pd.DataFrame(checks).to_string(index=False))


if __name__ == "__main__":
    main()
