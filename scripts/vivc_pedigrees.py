"""Which cultivars in the NYUS.2.3 LT50 table have Vitis amurensis in their pedigree (VIVC)?

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\vivc_pedigrees.py

Looks up every cultivar in VIVC (www.vivc.de) by name, reads its species, and for non-vinifera cultivars follows
the pedigree tree to its oldest known ancestors (coldvine.vivc). Pages are cached in data/raw/external/vivc_cache/
and fetched at most once per second. Output: docs/phase4/cultivar_pedigrees.csv. A pedigree in VIVC reflects
the breeder's records and, where noted, marker confirmation; unconfirmed parentages are flagged in VIVC's notes.
"""
from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path

import pandas as pd
import requests

from coldvine.vivc import ancestry, has_species, parse_search, search_url

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "raw" / "external" / "vivc_cache"
LT50 = ROOT / "data/raw/external/NYUS.2/Training and feature importance quantification/All_training_data_NYUS_2_3_LT50.csv"
QUERY = {  # NYUS.2.3 label -> name as spelled in VIVC
    "L.Acadie": "L'ACADIE BLANC", "Gewurztraminer": "GEWUERZTRAMINER", "Tocai Fruliano": "FRIULANO",
    "St Pepin": "ST. PEPIN", "St Croix": "ST. CROIX", "NY Muscat": "NEW YORK MUSCAT",
    "Petit Meunier": "PINOT MEUNIER", "Vidal": "VIDAL BLANC", "Seyval": "SEYVAL BLANC",
    "Gruner Veltliner": "GRUENER VELTLINER", "Lemberger": "BLAUFRAENKISCH",
    # bare names that VIVC also uses as synonyms of other varieties
    "Merlot": "MERLOT NOIR", "Riesling": "RIESLING WEISS",
    "Refosco": "REFOSCO DAL PEDUNCOLO ROSSO",   # assumed: the Refosco grown in the northeastern US
}
OVERRIDE = {  # names shared by several VIVC entries: the entry for the cultivar actually in the LT50 table
    "Aurora": "784",   # AURORE (Seibel 5279), the interspecific hybrid; VIVC 782 and 40845 are other varieties
    "Ives": "5592",    # IVES, the American interspecific hybrid; VIVC 22280 is a vinifera homonym
}
SPECIES = ["AESTIVALIS", "AMURENSIS", "BERLANDIERI", "CANDICANS", "CINEREA", "LABRUSCA", "LINCECUMII",
           "RIPARIA", "ROTUNDIFOLIA", "RUPESTRIS", "VINIFERA"]   # species words searched in ancestor names
_last = [0.0]


def fetch(url: str) -> str:
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".html")
    if f.exists():
        return f.read_text(encoding="utf-8")
    wait = 1.0 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0 (research pedigree lookup)"})
    _last[0] = time.time()
    r.raise_for_status()
    f.write_text(r.text, encoding="utf-8")
    return r.text


def norm(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def main():
    cultivars = sorted(pd.read_csv(LT50).Cultivar.unique())
    rows = []
    for cv in cultivars:
        q = QUERY.get(cv, cv.upper())
        res = parse_search(fetch(search_url(q)))
        hit = res[res.name.map(norm) == norm(q)].drop_duplicates("vivc")
        if hit.empty:
            rows.append({"cultivar": cv, "vivc_query": q, "found": False}); continue
        prime = hit[hit.prime_name.map(norm) == norm(q)]            # prefer the entry whose prime name is the query
        h = hit[hit.vivc == OVERRIDE[cv]].iloc[0] if cv in OVERRIDE else (prime if len(prime) else hit).iloc[0]
        row = {"cultivar": cv, "vivc_query": q, "found": True, "vivc": h.vivc, "prime_name": h.prime_name,
               "species": h.species, "country": h.country, "same_name_entries": ";".join(hit.vivc)}
        # trace every cultivar: VIVC files some interspecific (PIWI) varieties under V. vinifera
        anc = ancestry(h.vivc, fetch)
        wild = sorted({sp for a in anc for sp in SPECIES if sp in a["title"].upper()})
        row.update(n_ancestors_traced=len(anc), amurensis_ancestors="; ".join(has_species(anc)),
                   wild_species_in_pedigree="; ".join(wild))
        rows.append(row)
        print(f"{cv:22s} {row.get('species', 'NOT FOUND')[:30]:30s} amurensis: {row.get('amurensis_ancestors') or '-'}", flush=True)
    out = ROOT / "docs" / "phase4"; out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "cultivar_pedigrees.csv", index=False)


if __name__ == "__main__":
    main()
