"""Download raw CMIP6 daily snow water equivalent (snw, day table) for the five Project B models, historical only
(files overlapping 1984-2014), from ESGF (PREREGISTRATION section 4; DATA_PLAN 3b). Whole files over HTTP; regions
are cut locally. Size checked before download: 2.62 GB in 9 files (ESGF search, 2026-10-08), below the 5 GB limit the
PI set.

    .venv\\Scripts\\python scripts\\fetch_esgf_snw.py
"""
from __future__ import annotations

import csv
import hashlib
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
SEARCH = "https://esgf-data.dkrz.de/esg-search/search"
OUT = ROOT / "data" / "raw" / "esgf_snw"
EXPERIMENT = "historical"                       # never a future scenario
MODELS = {"AWI-ESM-1-REcoM": "r1i1p1f1", "HadGEM3-GC31-LL": "r1i1p1f3", "IPSL-CM6A-LR": "r1i1p1f1",
          "MPI-ESM1-2-LR": "r1i1p1f1", "UKESM1-0-LL": "r1i1p1f2"}


def files(model: str, member: str) -> dict[str, list[dict]]:
    r = requests.get(SEARCH, params={"type": "File", "project": "CMIP6", "experiment_id": EXPERIMENT, "variable_id": "snw",
                                     "table_id": "day", "source_id": model, "member_id": member, "latest": "true",
                                     "format": "application/solr+json", "limit": 500, "distrib": "true"}, timeout=120).json()
    out = {}
    for d in r["response"]["docs"]:
        y = re.findall(r"_(\d{4})\d{4}-(\d{4})\d{4}\.nc$", d["title"])
        if y and int(y[0][1]) >= 1984 and int(y[0][0]) <= 2014:
            out.setdefault(d["title"], []).append(d)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUT / "manifest.csv"
    for model, member in MODELS.items():
        for title, replicas in files(model, member).items():
            dest = OUT / model / title
            if dest.exists():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            ok = False
            for d in replicas:
                url = next((u.split("|")[0] for u in d.get("url", []) if u.endswith("HTTPServer")), None)
                if not url:
                    continue
                try:
                    t0 = time.time()
                    with requests.get(url, stream=True, timeout=600) as r:
                        r.raise_for_status()
                        h = hashlib.sha256()
                        with open(dest.with_suffix(".part"), "wb") as f:
                            for chunk in r.iter_content(1 << 20):
                                f.write(chunk); h.update(chunk)
                    want = (d.get("checksum") or [None])[0]
                    if want and (d.get("checksum_type") or ["SHA256"])[0].upper() == "SHA256" and want != h.hexdigest():
                        raise ValueError("checksum mismatch")
                    dest.with_suffix(".part").rename(dest)
                    with open(manifest, "a", newline="") as f:
                        csv.writer(f).writerow([model, member, title, url, dest.stat().st_size, h.hexdigest(),
                                                time.strftime("%Y-%m-%d %H:%M")])
                    print(f"{model} {title}: {dest.stat().st_size / 1e6:.0f} MB in {time.time() - t0:.0f} s", flush=True)
                    ok = True
                    break
                except Exception as e:  # try the next replica
                    print(f"  {url}: {type(e).__name__} {str(e)[:120]}", flush=True)
                    dest.with_suffix(".part").unlink(missing_ok=True)
            if not ok:
                print(f"FAILED {model} {title}", flush=True)


if __name__ == "__main__":
    main()
