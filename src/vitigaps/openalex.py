"""Search OpenAlex, de-duplicate, and build a screening sheet for a systematic review.

Usage:
    python -m vitigaps.openalex --config config.yaml
    python -m vitigaps.openalex --config config.yaml --download-pdfs

Outputs (in openalex.out_dir):
    records.jsonl   raw OpenAlex records (one per line), for provenance
    search_log.csv  query, date run, hits returned  -> report this in your PRISMA diagram
    screening.csv   one row per unique work, with a priority score and blank
                    include/exclude columns for human screening
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import time
from pathlib import Path

import pandas as pd
import requests

from vitigaps.config import load_config

API = "https://api.openalex.org/works"
SELECT = ",".join([
    "id", "doi", "title", "publication_year", "type", "language",
    "abstract_inverted_index", "primary_location", "best_oa_location",
    "authorships", "cited_by_count", "keywords",
])


def reconstruct_abstract(inv: dict | None) -> str:
    """OpenAlex stores abstracts as {word: [positions]}; rebuild the text."""
    if not inv:
        return ""
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def fetch_query(query: str, cfg: dict, session: requests.Session | None = None) -> list[dict]:
    """Cursor-page through all results for one search query."""
    s = session or requests.Session()
    params = {
        "search": query,
        "filter": f"from_publication_date:{cfg['from_year']}-01-01,"
                  f"to_publication_date:{cfg['to_year']}-12-31,type:article",
        "per-page": cfg.get("per_page", 200),
        "select": SELECT,
        "cursor": "*",
        "mailto": cfg["mailto"],
    }
    if cfg.get("api_key"):
        params["api_key"] = cfg["api_key"]
    out, cap = [], cfg.get("max_records_per_query", 5000)
    while params["cursor"] and len(out) < cap:
        for attempt in range(5):
            r = s.get(API, params=params, timeout=60)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            break
        else:
            raise RuntimeError(f"OpenAlex failed repeatedly for query: {query}")
        data = r.json()
        out.extend(data.get("results", []))
        params["cursor"] = data.get("meta", {}).get("next_cursor")
        time.sleep(0.15)  # stay well under rate limits
    return out[:cap]


def _any(patterns: list[str], text: str) -> int:
    return sum(bool(re.search(p, text, re.I)) for p in patterns)


def score_record(title: str, abstract: str, terms: dict) -> dict:
    """Transparent priority score. It only orders the queue; humans decide inclusion."""
    text = f"{title} {abstract}"
    d, m, o = (_any(terms.get(k, []), text) for k in ("design", "measure", "outcome"))
    x = _any(terms.get("exclude", []), text)
    return {
        "hits_design": d, "hits_measure": m, "hits_outcome": o, "hits_exclude": x,
        # Needs all three facets to rank highly; exclusion terms push down.
        "priority": (min(d, 2) + min(m, 2) + min(o, 3)) * (1 if d and o else 0.3) - 2 * x,
    }


def to_rows(records: list[dict], terms: dict) -> pd.DataFrame:
    rows = []
    for w in records:
        abstract = reconstruct_abstract(w.get("abstract_inverted_index"))
        title = w.get("title") or ""
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
        oa = w.get("best_oa_location") or {}
        rows.append({
            "openalex_id": w.get("id"),
            "doi": (w.get("doi") or "").replace("https://doi.org/", "").lower() or None,
            "year": w.get("publication_year"),
            "title": title,
            "journal": src,
            "first_author": ((w.get("authorships") or [{}])[0].get("author") or {}).get("display_name"),
            "cited_by": w.get("cited_by_count"),
            "oa_pdf_url": oa.get("pdf_url"),
            "abstract": abstract,
            **score_record(title, abstract, terms),
        })
    return pd.DataFrame(rows)


def _norm_title(t) -> str:
    """Case-folded letters and digits of any script (so Cyrillic/CJK titles don't collapse to '')."""
    return "".join(ch for ch in t.casefold() if ch.isalnum()) if isinstance(t, str) else ""


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    """Drop duplicates by OpenAlex ID, then DOI, then normalised title+year (titled records only)."""
    df = df.drop_duplicates("openalex_id")
    has_doi = df["doi"].notna()
    df = pd.concat([df[has_doi].drop_duplicates("doi"), df[~has_doi]])
    norm = df["title"].map(_norm_title)
    dup = (norm + "|" + df["year"].astype(str)).duplicated() & (norm != "")
    return df.loc[~dup].reset_index(drop=True)


def download_pdfs(df: pd.DataFrame, out_dir: Path, mailto: str) -> pd.Series:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    headers = {"User-Agent": f"viti-gaps/0.1 (mailto:{mailto})"}
    for _, row in df.iterrows():
        url, path = row.get("oa_pdf_url"), None
        if isinstance(url, str) and url:
            fn = out_dir / (re.sub(r"[^\w.-]", "_", row["doi"] or row["openalex_id"].split("/")[-1]) + ".pdf")
            if not fn.exists():
                try:
                    r = requests.get(url, headers=headers, timeout=60)
                    if r.ok and r.content[:4] == b"%PDF":
                        fn.write_bytes(r.content)
                except requests.RequestException:
                    pass
                time.sleep(0.5)
            path = str(fn) if fn.exists() else None
        paths.append(path)
    return pd.Series(paths, index=df.index)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--download-pdfs", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config(a.config, "openalex")
    if not cfg.get("mailto") or "example" in cfg["mailto"]:
        raise SystemExit("Set openalex.mailto in config.yaml to your real email first.")
    out = Path(cfg["out_dir"]); out.mkdir(parents=True, exist_ok=True)

    all_recs, log = [], []
    with requests.Session() as s, open(out / "records.jsonl", "w") as fh:
        for q in cfg["queries"]:
            recs = fetch_query(q, cfg, s)
            for r in recs:
                r["_query"] = q
                fh.write(json.dumps(r) + "\n")
            all_recs.extend(recs)
            log.append({"query": q, "run_utc": dt.datetime.utcnow().isoformat(timespec="seconds"), "hits": len(recs)})
            print(f"{len(recs):>6}  {q}")

    df = to_rows(all_recs, cfg["screening_terms"])
    n_raw = len(df)
    df = dedupe(df).sort_values("priority", ascending=False)
    if a.download_pdfs or cfg.get("download_oa_pdfs"):
        df["local_pdf"] = download_pdfs(df, out / "pdfs", cfg["mailto"])
    for col in ("screen_title_abstract", "screen_full_text", "exclusion_reason", "screener"):
        df[col] = ""
    df.to_csv(out / "screening.csv", index=False)
    pd.DataFrame(log).to_csv(out / "search_log.csv", index=False)
    print(f"\n{n_raw} records -> {len(df)} unique. Screening sheet: {out/'screening.csv'}")


if __name__ == "__main__":
    main()
