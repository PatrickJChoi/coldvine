"""Inventory of observed LT50 data for Phase 4 model checks (tasks a-b of the Phase 4 brief).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\lt50_inventory.py

Inputs (data/raw/external/): the NYUS.2.3 standardized LT50 table, the NYUS.1 LTE data, and
docs/phase4/cultivar_pedigrees.csv (scripts/vivc_pedigrees.py). Only counts and data overlaps are computed;
no model is run. Outputs in docs/phase4/:
  lt50_by_cultivar.csv        rows, sites, seasons and sources per cultivar, with V. amurensis ancestry
  lt50_key_cultivars.csv      study cultivars by source and region
  lt50_nyus1_overlap.csv      NYUS.1 per-date means that reappear in NYUS.2.3 (same cultivar, Geneva, date)
  lt50_validation_sets.csv    rows available for independent checks of each process model
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from coldvine.lt50 import match_dates, read_nyus1, read_nyus23

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "data" / "raw" / "external"
OUT = ROOT / "docs" / "phase4"
SRC = {"NYUS.2.2 open training dataset": "NYUS.2.2 compilation", "CCOVI VineAlert Bud Hardiness": "CCOVI VineAlert",
       "British Columbia Wine Grape Council Grape Bud Hardiness Report (AAFC)": "BCWGC (AAFC)",
       "Collaborative monitoring program": "Collaborative 2025-26"}
PRIMARY = ["Concord", "Cabernet Sauvignon", "Riesling"]
HYBRIDS = ["Brianna", "Frontenac", "La Crescent", "Marquette", "Petite Pearl"]
# NYUS.1 seasons (Kovaleski et al. 2023, Table 2; NYUS.1_*.Rmd)
NYUS1_SPLIT = {"Concord": ({2013, 2014, 2017, 2018, 2020}, {2015, 2019, 2021}),
               "Cabernet Sauvignon": ({2017, 2018, 2019, 2021}, {2016, 2020}),
               "Riesling": ({2013, 2015, 2018, 2019, 2020, 2021}, {2014, 2016, 2017})}


def main():
    d = read_nyus23(EXT / "NYUS.2/Training and feature importance quantification/All_training_data_NYUS_2_3_LT50.csv")
    d["source"] = d.Data_source.map(SRC)
    ped = pd.read_csv(OUT / "cultivar_pedigrees.csv", dtype={"vivc": str})

    # (a) per cultivar
    by = d.groupby("Cultivar").agg(rows=("LT50", "size"), sites=("lat", lambda s: d.loc[s.index, ["lat", "lon"]].drop_duplicates().shape[0]),
                                   first_season=("season", "min"), last_season=("season", "max"), n_seasons=("season", "nunique"),
                                   regions=("region", lambda s: "; ".join(f"{k} {v}" for k, v in s.value_counts().items())))
    for s in SRC.values():
        by[s] = d[d.source == s].groupby("Cultivar").size().reindex(by.index, fill_value=0)
    by = by.join(ped.set_index("cultivar")[["vivc", "species", "amurensis_ancestors"]])
    by.sort_values("rows", ascending=False).to_csv(OUT / "lt50_by_cultivar.csv")

    key = d[d.Cultivar.isin(PRIMARY + HYBRIDS + ["Fleurtai", "Soreli"])]
    kt = key.groupby(["Cultivar", "source", "region"]).agg(rows=("LT50", "size"), seasons=("season", lambda s: f"{s.min()}-{s.max()} ({s.nunique()})"))
    kt.to_csv(OUT / "lt50_key_cultivars.csv")

    # (b) overlap with the NYUS.1 fitting data
    n1 = read_nyus1(EXT / "NYUS.1_CHmodel/DataCH_allCVs_allPIs.csv")
    n1["role"] = [("calibration" if s in NYUS1_SPLIT[c][0] else "validation" if s in NYUS1_SPLIT[c][1] else "unused")
                  for c, s in zip(n1.Cultivar, n1.season)]
    gen = d[(d.region == "Geneva NY") & d.Cultivar.isin(PRIMARY)]
    j = match_dates(n1, gen, "LTE", "LT50")
    ov = j.groupby(["Cultivar", "role"]).agg(nyus1_dates=("LTE", "size"), in_nyus23=("in_b", "sum"),
                                             same_value_within_3C=("same_value", "sum")).reset_index()
    ov.to_csv(OUT / "lt50_nyus1_overlap.csv", index=False)
    in_n1 = gen.merge(n1[["Cultivar", "Date"]], on=["Cultivar", "Date"], how="left", indicator=True)
    extra = in_n1[in_n1["_merge"] == "left_only"]

    # proposed independent sets: rows not used to fit each process model
    v = []
    for cv in PRIMARY:
        x = d[d.Cultivar == cv]
        geneva_late = x[(x.region == "Geneva NY") & (x.season >= 2022)]
        away = x[x.region != "Geneva NY"]
        v += [{"model": "NYUS.1", "cultivar": cv, "set": "Geneva, seasons 2022-2026 (after NYUS.1's data; same site)", "rows": len(geneva_late)},
              {"model": "NYUS.1", "cultivar": cv, "set": "all sites except Geneva", "rows": len(away)},
              {"model": "NYUS.1", "cultivar": cv, "set": "Canadian monitoring (CCOVI, BCWGC, AAFC Okanagan, Quebec, Nova Scotia)",
               "rows": len(away[away.region.isin(["Niagara ON", "Lake Erie North Shore ON", "Prince Edward County ON", "Quebec", "Okanagan BC", "Nova Scotia"])])},
              {"model": "WAUS.2 (Ferguson 2014)", "cultivar": cv, "set": "all sites except Prosser WA", "rows": int((x.region != "Prosser WA").sum())}]
    for cv in HYBRIDS:
        x = d[d.Cultivar == cv]
        v.append({"model": "WAUS.2 refit (North et al. 2021)", "cultivar": cv, "set": "all sites except Madison WI", "rows": int((x.region != "Madison WI").sum())})
        v.append({"model": "WAUS.2 refit (North et al. 2021)", "cultivar": cv, "set": "Quebec (CCOVI + compilation)", "rows": int((x.region == "Quebec").sum())})
    pd.DataFrame(v).to_csv(OUT / "lt50_validation_sets.csv", index=False)

    pd.set_option("display.width", 220)
    print(by.loc[PRIMARY + HYBRIDS, ["rows", "sites", "first_season", "last_season", "n_seasons"] + list(SRC.values())].to_string())
    print("\nNYUS.1 overlap:\n" + ov.to_string(index=False))
    print("\nGeneva rows for NYUS.1 cultivars that are not NYUS.1 dates, by season:")
    print(extra.groupby(["Cultivar", "season"]).size().unstack(fill_value=0).to_string())
    print("\nproposed independent sets:\n" + pd.DataFrame(v).to_string(index=False))


if __name__ == "__main__":
    main()
