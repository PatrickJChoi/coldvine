"""Search OpenAlex, de-duplicate, and build a screening sheet for a systematic review.

Usage:
    python -m vitigaps.openalex --config config.yaml
    python -m vitigaps.openalex --config config.yaml --download-pdfs

Access (checked 2026-09-23): no key needed for light use, but keyless search is throttled
(Retry-After ~30 s) and capped at 1000 credits/day (one results page = 10 credits). A free key
(openalex.org/settings/api) gives 10x; set it as env var OPENALEX_API_KEY, never in a tracked file.

Outputs (in openalex.out_dir):
    records.jsonl   raw OpenAlex records (one per line), for provenance
    cache/          one file per query; reruns reuse it (delete to re-query)
    search_log.csv  topic, query, date run, total hits, records fetched -> PRISMA diagram
    screening.csv   one row per unique work, with a priority score and blank
                    include/exclude columns for human screening
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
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


MAX_RETRY_WAIT_S = 300   # a longer Retry-After means the daily budget is spent, not a busy server


def retry_wait(resp, attempt: int) -> float:
    """Seconds to wait before retrying: the server's Retry-After if given, else capped backoff."""
    ra = (getattr(resp, "headers", None) or {}).get("Retry-After")
    if ra is not None and str(ra).strip().isdigit():
        wait = int(ra) + 1
        if wait > MAX_RETRY_WAIT_S:
            raise RuntimeError(f"OpenAlex daily budget exhausted; resets in {int(ra) / 3600:.1f} h. "
                               "A free API key (env OPENALEX_API_KEY) raises the budget 10x.")
        return wait
    return min(2 ** attempt, 60)


def fetch_query(query: str, cfg: dict, session: requests.Session | None = None,
                info: dict | None = None, max_attempts: int = 8) -> list[dict]:
    """Cursor-page through results for one search query (relevance order), up to
    max_records_per_query. If `info` is given it receives the total hit count and budget left."""
    s = session or requests.Session()
    params = {
        "search": query,
        "filter": f"from_publication_date:{cfg['from_year']}-01-01,"
                  f"to_publication_date:{cfg['to_year']}-12-31,"
                  f"type:{'|'.join(cfg.get('types', ['article']))}",
        "per-page": cfg.get("per_page", 200),
        "select": SELECT,
        "cursor": "*",
    }
    if cfg.get("mailto") and "example" not in cfg["mailto"]:
        params["mailto"] = cfg["mailto"]      # no longer in OpenAlex docs (2026) but harmless
    # Key goes in a header, not the URL: requests puts the URL (and so any api_key param) into
    # HTTPError messages, which end up in logs and tracebacks.
    headers = {"Authorization": f"Bearer {cfg['api_key']}"} if cfg.get("api_key") else {}
    out, cap = [], cfg.get("max_records_per_query", 5000)
    while params["cursor"] and len(out) < cap:
        for attempt in range(max_attempts):
            try:
                r = s.get(API, params=params, headers=headers, timeout=60)
            except requests.RequestException:
                r = None
            if r is not None and r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                break
            time.sleep(retry_wait(r, attempt))
        else:
            raise RuntimeError(f"OpenAlex failed repeatedly for query: {query}")
        data = r.json()
        if info is not None:
            info.setdefault("count", data.get("meta", {}).get("count"))
            info["budget_remaining"] = (getattr(r, "headers", None) or {}).get("X-RateLimit-Remaining")
        out.extend(data.get("results", []))
        params["cursor"] = data.get("meta", {}).get("next_cursor")
        time.sleep(0.15)  # stay well under rate limits
    return out[:cap]


def _any(patterns: list[str], text: str) -> int:
    """Count patterns found. A pattern must start at a word start when preceded by Latin text,
    so 'RDI' no longer matches 'accordingly'; suffixes still match ('yield' -> 'yields').
    Cyrillic/CJK text is still matched anywhere (Chinese has no spaces between words)."""
    return sum(bool(re.search(rf"(?<![a-z0-9])(?:{p})", text, re.I)) for p in patterns)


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


def iter_queries(queries) -> list[tuple[str, str]]:
    """(topic, query) pairs from either a plain list or a {topic: [queries]} mapping."""
    if isinstance(queries, dict):
        return [(topic, q) for topic, qs in queries.items() for q in qs]
    return [("", q) for q in queries]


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
            "topic": w.get("_topic", ""),
            "type": w.get("type"),
            "language": w.get("language"),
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


def download_pdfs(df: pd.DataFrame, out_dir: Path, mailto: str | None) -> pd.Series:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    headers = {"User-Agent": f"viti-gaps/0.1 (mailto:{mailto})" if mailto else "viti-gaps/0.1"}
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
    # Keep keys out of git: prefer the environment variable over the config file.
    cfg["api_key"] = os.environ.get("OPENALEX_API_KEY") or cfg.get("api_key")
    out = Path(cfg["out_dir"]); out.mkdir(parents=True, exist_ok=True)
    cache = out / "cache"; cache.mkdir(exist_ok=True)
    filt = {k: cfg.get(k) for k in ("from_year", "to_year", "types", "per_page", "max_records_per_query")}

    all_recs, log = [], []
    with requests.Session() as s, open(out / "records.jsonl", "w", encoding="utf-8") as fh:
        for topic, q in iter_queries(cfg["queries"]):
            # Cached per query+settings, so a rerun after a budget stop resumes instead of re-spending.
            key = hashlib.sha1(json.dumps([q, filt], sort_keys=True).encode()).hexdigest()[:16]
            cf = cache / f"{key}.json"
            from_cache = cf.exists()
            if from_cache:
                entry = json.loads(cf.read_text(encoding="utf-8"))
            else:
                info = {}
                recs = fetch_query(q, cfg, s, info=info)
                entry = {"query": q, "run_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                         "total_hits": info.get("count"), "budget_remaining": info.get("budget_remaining"),
                         "records": recs}
                cf.write_text(json.dumps(entry), encoding="utf-8")
            for r in entry["records"]:
                r["_query"], r["_topic"] = q, topic
                fh.write(json.dumps(r) + "\n")
            all_recs.extend(entry["records"])
            log.append({"topic": topic, "query": q, "run_utc": entry["run_utc"], "total_hits": entry["total_hits"],
                        "fetched": len(entry["records"]), "budget_remaining": entry["budget_remaining"],
                        "from_cache": from_cache})
            print(f"{len(entry['records']):>5} / {entry['total_hits']!s:>7}  [{topic}] {q}")

    df = to_rows(all_recs, cfg["screening_terms"])
    n_raw = len(df)
    # A work found by several queries keeps all its topics.
    topics = df.groupby("openalex_id")["topic"].agg(lambda t: ";".join(sorted(set(t) - {""})))
    df = dedupe(df)
    df["topic"] = df["openalex_id"].map(topics)
    df = df.sort_values("priority", ascending=False)
    if a.download_pdfs or cfg.get("download_oa_pdfs"):
        df["local_pdf"] = download_pdfs(df, out / "pdfs", cfg["mailto"])
    for col in ("screen_title_abstract", "screen_full_text", "exclusion_reason", "screener"):
        df[col] = ""
    df.to_csv(out / "screening.csv", index=False)
    pd.DataFrame(log).to_csv(out / "search_log.csv", index=False)
    print(f"\n{n_raw} records -> {len(df)} unique. Screening sheet: {out/'screening.csv'}")


if __name__ == "__main__":
    main()
