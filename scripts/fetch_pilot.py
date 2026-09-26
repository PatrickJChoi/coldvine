"""Download the Phase 3 pilot data described in a pilot config (see configs/pilot_finger_lakes.yaml).

    $env:PYTHONPATH="src"
    .venv\\Scripts\\python scripts\\fetch_pilot.py --config configs/pilot_finger_lakes.yaml --source nex
    .venv\\Scripts\\python scripts\\fetch_pilot.py --config configs/pilot_finger_lakes.yaml --source isimip

Existing files are skipped, so an interrupted run can simply be restarted. Every file is logged in the
manifest CSV named in the config.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

from vitigaps.config import load_config
from vitigaps.fetch import fetch_isimip, fetch_nex

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--source", choices=["nex", "isimip"], required=True)
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    region = load_config(ROOT / "configs" / "regions.yaml", "regions")[cfg["region"]]
    y0, y1 = cfg["years"]
    out = ROOT / cfg["out_dir"] / f"{a.source}_{cfg['region']}"
    manifest = ROOT / cfg["manifest"]
    g = cfg["gcm"]
    t0 = time.time()
    for model, run in g["models"].items():
        for var in g["variables"]:
            if a.source == "nex":
                n = fetch_nex(model, g["scenario"], run, var, range(y0, y1 + 1), region["box"], out, manifest)
            else:
                n = fetch_isimip(model, g["scenario"], var, y0, y1, region["box"], out, manifest)
            print(f"{time.time() - t0:7.0f}s  {a.source} {model} {var}: {n} new files", flush=True)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
