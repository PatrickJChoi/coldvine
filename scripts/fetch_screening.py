"""Download the historical GCM runs for model screening Rule A (configs/screening.yaml). Historical scenario only.

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\fetch_screening.py --source nex --workers 4
    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\fetch_screening.py --source isimip --workers 2

Existing files are skipped, so an interrupted run can be restarted. Every file is logged in the manifest.
"""
from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from coldvine.config import load_config
from coldvine.fetch import fetch_isimip, fetch_nex

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = "historical"                      # never a future scenario


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["nex", "isimip"], required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    cfg = load_config(ROOT / "configs" / "screening.yaml")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    y0, y1 = cfg["years"]
    assert y1 <= 2014, "historical period only"
    manifest = ROOT / cfg["manifest"]
    if a.source == "nex":
        models = cfg["nex"]
    else:
        models = {m: None for m in cfg["isimip"]["primary"] + cfg["isimip"]["secondary"]}
    jobs = [(m, run, v, r) for r in cfg["regions"] for m, run in models.items() for v in cfg["variables"]]
    t0 = time.time()

    def one(job):
        m, run, v, r = job
        out = ROOT / cfg["out_dir"] / f"{a.source}_{r}"
        box = regions[r]["box"]
        if a.source == "nex":
            return job, fetch_nex(m, SCENARIO, run, v, range(y0, y1 + 1), box, out, manifest)
        return job, fetch_isimip(m, SCENARIO, v, y0, y1, box, out, manifest)

    done = 0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(one, j) for j in jobs]
        for f in as_completed(futs):
            (m, _, v, r), n = f.result()
            done += 1
            print(f"{time.time() - t0:7.0f}s  [{done}/{len(jobs)}] {a.source} {r} {m} {v}: {n} new files", flush=True)


if __name__ == "__main__":
    main()
