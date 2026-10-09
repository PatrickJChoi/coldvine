"""Phase 6b downloads (PI approval 2026-10-09; ~26 GB; no model soil temperature).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\fetch_future.py --source nex|nex_b|isimip|esgf

nex    : NEX-GDDP-CMIP6 tasmax/tasmin, the 29 available models (CMCC-CM2-SR5 unavailable), SSP2-4.5 and SSP5-8.5,
         2041-2100, six regions                                  -> data/raw/future/nex_<region>/<model>/
nex_b  : NEX pr and tas for the four Project B models in NEX (S2 snow cross-check), historical 1984-2014 and both
         SSPs 2041-2100                                          -> same folders
isimip : ISIMIP3b tasmax/tasmin, 12 models, both SSPs, 2041-2100 -> data/raw/future/isimip_<region>/<model>/
esgf   : raw CMIP6 day snw for the five Project B models (both SSPs), and AWI-ESM-1-REcoM tasmax/tasmin/pr
         (historical + both SSPs; it is in neither NEX nor ISIMIP) -> data/raw/esgf_<var>/<model>/
Existing files are skipped; everything is logged in data/raw/future/manifest.csv (ESGF: data/raw/esgf_*/manifest.csv).
"""
from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from coldvine.config import load_config
from coldvine.fetch import fetch_isimip, fetch_nex
from fetch_esgf_snw import download_files

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "future"
SSPS = ["ssp245", "ssp585"]
FUT = (2041, 2100)
UNAVAILABLE = {"CMCC-CM2-SR5"}
PROJECT_B_NEX = {"HadGEM3-GC31-LL": "r1i1p1f3", "IPSL-CM6A-LR": "r1i1p1f1", "MPI-ESM1-2-LR": "r1i1p1f1",
                 "UKESM1-0-LL": "r1i1p1f2"}
PROJECT_B = {"AWI-ESM-1-REcoM": "r1i1p1f1", **PROJECT_B_NEX}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["nex", "nex_b", "isimip", "esgf"], required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    cfg = load_config(ROOT / "configs" / "screening.yaml")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    manifest = OUT / "manifest.csv"
    jobs = []
    if a.source == "nex":
        jobs = [("nex", m, run, v, s, FUT, r) for r in cfg["regions"] for m, run in cfg["nex"].items() if m not in UNAVAILABLE
                for v in ("tasmax", "tasmin") for s in SSPS]
    elif a.source == "nex_b":
        jobs = [("nex", m, run, v, s, yrs, r) for r in cfg["regions"] for m, run in PROJECT_B_NEX.items()
                for v in ("pr", "tas") for s, yrs in [("historical", (1984, 2014))] + [(x, FUT) for x in SSPS]]
    elif a.source == "isimip":
        jobs = [("isimip", m, None, v, s, FUT, r) for r in cfg["regions"]
                for m in cfg["isimip"]["primary"] + cfg["isimip"]["secondary"] for v in ("tasmax", "tasmin") for s in SSPS]
    else:
        for m, run in PROJECT_B.items():
            for s in SSPS:
                download_files(m, run, "snw", "day", s, FUT, ROOT / "data/raw/esgf_snw")
        for v in ("tasmax", "tasmin", "pr"):
            for s, yrs in [("historical", (1984, 2014))] + [(x, FUT) for x in SSPS]:
                download_files("AWI-ESM-1-REcoM", "r1i1p1f1", v, "day", s, yrs, ROOT / f"data/raw/esgf_{v}")
        return
    t0 = time.time()

    def one(job):
        src, m, run, v, s, (y0, y1), r = job
        box = regions[r]["box"]
        if src == "nex":
            return job, fetch_nex(m, s, run, v, range(y0, y1 + 1), box, OUT / f"nex_{r}", manifest)
        return job, fetch_isimip(m, s, v, y0, y1, box, OUT / f"isimip_{r}", manifest)

    done = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(one, j) for j in jobs]
        for f in as_completed(futs):
            try:
                (src, m, _, v, s, _, r), n = f.result()
                msg = f"{src} {r} {m} {v} {s}: {n} new files"
            except Exception as e:                     # report and continue; rerun picks up the rest
                msg = f"FAILED: {type(e).__name__}: {str(e)[:200]}"
            done += 1
            print(f"{time.time() - t0:7.0f}s  [{done}/{len(jobs)}] {msg}", flush=True)


if __name__ == "__main__":
    main()
