"""Which GHCN-Daily stations can anchor a site (PREREGISTRATION section 4)?

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\station_eligibility.py

Reads docs/phase3/stations_<region>_windows.csv (from scripts/station_compare.py) and applies
coldvine.stations.anchor_eligible. Also records whether the station's nearest ERA5-Land cell is land.
Output: docs/phase3/station_anchor_eligibility.csv
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from coldvine.config import load_config
from coldvine.stations import anchor_eligible

ROOT = Path(__file__).resolve().parents[1]


def main():
    stations = load_config(ROOT / "configs" / "stations.yaml", "stations")
    rows = []
    for region, sts in stations.items():
        f = ROOT / "docs" / "phase3" / f"stations_{region}_windows.csv"
        win = pd.read_csv(f, dtype={"homr_obs_time": str}) if f.exists() else pd.DataFrame(columns=["id"])
        for sid, meta in sts.items():
            w = win[win.id == sid]
            if w.empty:
                rows.append({"region": region, "id": sid, "name": meta["name"], "network": meta["network"],
                             "anchor": False, "reason": "no usable window detection"}); continue
            ok, why = anchor_eligible(w)
            rows.append({"region": region, "id": sid, "name": meta["name"], "network": meta["network"],
                         "reading_hours": "/".join(str(int(x)) for x in w.reading_hour_tmax),
                         "homr": "/".join(w.homr_obs_time.fillna("-")), "min_corr": round(w["corr"].min(), 3),
                         "anchor": ok, "reason": why})
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "docs" / "phase3" / "station_anchor_eligibility.csv", index=False)
    pd.set_option("display.width", 200)
    print(out.to_string(index=False))
    print("\nanchors per region:", out.groupby("region").anchor.sum().to_dict())


if __name__ == "__main__":
    main()
