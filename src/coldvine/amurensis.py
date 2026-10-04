"""*V. amurensis* bud cold-hardiness data received 2026-10-02 (Amendment 2): readers and cleaning rules.

- Lab deacclimation (A. Kovaleski; Kovaleski, Reisch & Londo 2018, AoB PLANTS 10:ply066). `DeaccAmur.csv`: one row
  per bud LTE, CR-only line endings, LTE stored as a positive magnitude (23.3 = -23.3 degC), 'Chill' in North
  Carolina chill units (Shaltout & Unrath 1983). Day 0 is field hardiness at collection and is repeated under every
  temperature treatment of that collection (paper, Methods). `Experimental Plan_Patrick.xlsx` gives each
  collection's date and chill portions.
- Field LTE (J. Londo; Londo & Kovaleski 2017, AJEV 68:203-212). `amurensis_LTE_2012-2015.xlsx`, sheet 'exotherms':
  one row per exotherm (degC), two accessions, three winters.

Nothing here fits a model.
"""
from __future__ import annotations

import numpy as np
import openpyxl
import pandas as pd

# Londo & Kovaleski 2017, p. 205: first and last sampling dates of each winter (all genotypes)
PUBLISHED_PERIODS = {"2012-13": ("2012-11-06", "2013-03-31"), "2013-14": ("2013-11-14", "2014-04-17"),
                     "2014-15": ("2014-11-14", "2015-04-01")}


def read_deacc(path) -> pd.DataFrame:
    """Lab data with `clone` ('PI 588632') and `LTE_C` (negative degC) added."""
    d = pd.read_csv(path, lineterminator="\r")
    if (d.LTE < 0).any():
        raise ValueError("LTE is expected as positive magnitudes")
    d["clone"] = "PI " + d.Cultivar.astype(str)
    d["LTE_C"] = -d.LTE.astype(float)
    return d


def split_day0(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(field rows at collection, once per collection; treatment rows, Day > 0). Raises if a collection's day-0
    rows differ between temperature treatments, since they should be the same field measurements."""
    field = []
    for (clone, chill), g in d[d.Day == 0].groupby(["clone", "Chill"]):
        sets = {t: tuple(sorted(x.LTE_C)) for t, x in g.groupby("Temperature")}
        if len(set(sets.values())) > 1:
            raise ValueError(f"day-0 rows of {clone} at chill {chill} differ between temperatures")
        field.append(g[g.Temperature == min(sets)].drop(columns="Temperature"))
    return pd.concat(field, ignore_index=True), d[d.Day > 0].reset_index(drop=True)


def read_plan(path) -> pd.DataFrame:
    """One row per row of the plan sheet: experiment, date, chill (NC units), portions, temperatures (as written)
    and the V. amurensis clones listed. Clone columns are found from the species-label row (the row holding
    'Amurensis', a merged label over its clone columns); that row is kept and marked `label_row`."""
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    label = next(i for i, r in enumerate(rows) if "Amurensis" in [str(v) for v in r])
    col = [str(v) for v in rows[label]].index("Amurensis")
    span = next((rg for rg in ws.merged_cells.ranges if rg.min_row == label + 1 and rg.min_col == col + 1), None)
    cols = range(col, span.max_col if span else col + 1)
    out = []
    for i, r in enumerate(rows[1:], start=1):
        if all(v is None for v in r):
            continue
        clones = [f"PI {r[c]}" for c in cols if isinstance(r[c], (int, float))]
        out.append({"experiment": r[0], "date": pd.Timestamp(r[1]) if r[1] is not None else pd.NaT,
                    "chill_nc": r[2], "portions": r[3], "temperatures": None if r[4] is None else str(r[4]),
                    "amurensis_clones": ";".join(clones), "label_row": i == label})
    return pd.DataFrame(out)


def read_field(path) -> pd.DataFrame:
    """Field exotherms (sheet 'exotherms'), with sampling_date as a timestamp and PI as 'PI 588634'."""
    e = pd.read_excel(path, sheet_name="exotherms")
    e["sampling_date"] = pd.to_datetime(e.sampling_date)
    e["PI"] = "PI " + e.PI.astype(str)
    return e


def field_means(e: pd.DataFrame, how: str = "mean", by_accession: bool = False,
                exclude: list[tuple[str, str]] = ()) -> pd.DataFrame:
    """LTE per sampling date ('mean' or 'median' of all exotherms, or 'original': mean of the exotherms inside the
    original workbook ranges), pooled over accessions unless by_accession. `exclude` lists (PI, 'YYYY-MM-DD') to drop."""
    x = e.copy()
    for pi, date in exclude:
        x = x[~((x.PI == pi) & (x.sampling_date == pd.Timestamp(date)))]
    if how == "original":
        x, how = x[x.in_original_mean.astype(bool)], "mean"
    keys = ["season", "PI", "sampling_date"] if by_accession else ["season", "sampling_date"]
    g = x.groupby(keys).LTE_C
    return pd.DataFrame({"LTE_C": getattr(g, how)(), "n": g.size()}).reset_index()


def species_means(e: pd.DataFrame, how: str = "original", exclude: list[tuple[str, str]] = ()) -> pd.DataFrame:
    """LTE per sampling date as the mean of the accession values (`field_means` by accession), as in Londo &
    Kovaleski 2017. `n_accessions` counts the accessions averaged; `n` sums their exotherms."""
    a = field_means(e, how=how, by_accession=True, exclude=exclude)
    g = a.groupby(["season", "sampling_date"])
    return pd.DataFrame({"LTE_C": g.LTE_C.mean(), "n_accessions": g.size(), "n": g.n.sum()}).reset_index()


def in_published_period(x: pd.DataFrame, periods: dict = PUBLISHED_PERIODS) -> pd.Series:
    """True where `sampling_date` lies inside its season's published sampling period, both ends included. Raises
    KeyError for a season without a period."""
    lo = pd.to_datetime(x.season.map(lambda s: periods[s][0]))
    hi = pd.to_datetime(x.season.map(lambda s: periods[s][1]))
    return (x.sampling_date >= lo) & (x.sampling_date <= hi)
