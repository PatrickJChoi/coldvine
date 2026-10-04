"""Check that DOIs resolve before they are cited (brief, Rule 2).

Usage:
    python -m coldvine.doi NOVELTY_REPORT.md          # every DOI found in a text/markdown file
    python -m coldvine.doi 10.5344/ajev.2013.13098    # or DOIs given directly

Uses the doi.org Handle API, which covers every registration agency (Crossref, DataCite,
Chinese and Russian agencies, ...): responseCode 1 = registered, 100 = not found.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests

HANDLE_API = "https://doi.org/api/handles/"
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s|\]>\"'`,;]+", re.I)   # may contain "(...)", e.g. S0022-1694(97)00125-X


def normalize_doi(doi: str) -> str:
    """Bare lower-case DOI without URL/'doi:' prefix, trailing punctuation or Markdown emphasis (**bold**)."""
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi.strip(), flags=re.I).rstrip(".:*")
    while d.endswith(")") and d.count(")") > d.count("("):      # "(doi:10.x/y)" in prose
        d = d[:-1].rstrip(".:*")
    return d.lower()


def find_dois(text: str) -> list[str]:
    """Unique DOIs in order of first appearance."""
    return list(dict.fromkeys(normalize_doi(m) for m in DOI_RE.findall(text)))


def doi_resolves(doi: str, session: requests.Session | None = None) -> tuple[bool, str | None]:
    """(registered?, target URL). Raises on network/server errors so 'unknown' is never 'no'."""
    s = session or requests.Session()
    r = s.get(HANDLE_API + quote(normalize_doi(doi), safe="/"), timeout=30)
    if r.status_code == 404:
        return False, None
    r.raise_for_status()
    j = r.json()
    url = next((v["data"]["value"] for v in j.get("values", []) if v.get("type") == "URL"), None)
    return j.get("responseCode") == 1, url


def check_dois(dois: list[str], session: requests.Session | None = None) -> pd.DataFrame:
    s = session or requests.Session()
    rows = []
    for d in dois:
        try:
            ok, url = doi_resolves(d, s)
            status = "resolves" if ok else "NOT FOUND"
        except requests.RequestException as e:
            url, status = None, f"error: {type(e).__name__}"
        rows.append({"doi": normalize_doi(d), "status": status, "target": url,
                     "checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
        time.sleep(0.2)
    return pd.DataFrame(rows, columns=["doi", "status", "target", "checked_utc"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="+", help="files to scan for DOIs, or DOIs")
    ap.add_argument("--out", help="write results CSV here")
    a = ap.parse_args(argv)
    dois = []
    for it in a.items:
        p = Path(it)
        dois += find_dois(p.read_text(encoding="utf-8")) if p.is_file() else [normalize_doi(it)]
    res = check_dois(list(dict.fromkeys(dois)))
    if a.out:
        res.to_csv(a.out, index=False)
    print(res[["doi", "status"]].to_string(index=False))
    bad = res[res.status != "resolves"]
    print(f"\n{len(res)} DOIs checked, {len(bad)} not resolving.")
    return 1 if len(bad) else 0


if __name__ == "__main__":
    sys.exit(main())
