"""Extract station soil temperature (observed values only) near each region from the Tran et al. 2024 archive.

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\extract_soil_stations.py

Input: data/raw/soil_stations/Tg.7z and Metadata_Tg.txt (Figshare doi:10.6084/m9.figshare.24136167, CC BY 4.0).
Stations within each region box padded by --pad degrees are extracted; reconstructed values (flag 2, built
from ERA5-Land) are dropped. Output: data/processed/soil_stations/<region>_observed.csv (long: gage_id, date,
depth_m, soil_t) and docs/phase3/soil_stations_summary.csv (coverage only: observed days per depth, first and
last observed date, and observed December-February days; no temperature values).
"""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import pandas as pd
import py7zr

from vitigaps.config import load_config
from vitigaps.soil import read_tran_metadata, read_tran_tg

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "soil_stations"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pad", type=float, default=1.5, help="degrees added around each region box")
    a = ap.parse_args(argv)
    meta = read_tran_metadata(RAW / "Metadata_Tg.txt")
    regions = load_config(ROOT / "configs" / "regions.yaml", "regions")
    with py7zr.SevenZipFile(RAW / "Tg.7z") as z:
        names = {n.split("/")[-1].split("_")[0]: n for n in z.getnames() if n.endswith(".txt")}
    out_dir = ROOT / "data" / "processed" / "soil_stations"; out_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    for region, reg in regions.items():
        n, w, s, e = reg["box"]
        sel = meta[(meta.lat.between(s - a.pad, n + a.pad)) & (meta.lon.between(w - a.pad, e + a.pad))]
        sel = sel[sel.gage_id.isin(names)]
        if sel.empty:
            print(f"{region}: no soil stations within {a.pad} deg"); continue
        with tempfile.TemporaryDirectory() as tmp, py7zr.SevenZipFile(RAW / "Tg.7z") as z:
            z.extract(path=tmp, targets=[names[g] for g in sel.gage_id])
            frames = []
            for _, st in sel.iterrows():
                d = read_tran_tg(Path(tmp) / names[st.gage_id]).assign(gage_id=st.gage_id)
                frames.append(d)
                for depth, g in d.groupby("depth_m"):
                    djf = g[g.date.dt.month.isin([12, 1, 2])]
                    summary.append({"region": region, "gage_id": st.gage_id, "name": st["name"], "lat": st.lat, "lon": st.lon,
                                    "elev_m": st.elev_m, "depth_m": depth, "observed_days": len(g),
                                    "first_observed": g.date.min().date(), "last_observed": g.date.max().date(),
                                    "observed_djf_days": len(djf)})
        obs = pd.concat(frames, ignore_index=True)[["gage_id", "date", "depth_m", "soil_t"]]
        obs.to_csv(out_dir / f"{region}_observed.csv", index=False)
        print(f"{region}: {len(sel)} stations, {len(obs):,} observed station-depth-days", flush=True)
    summ = pd.DataFrame(summary)
    summ.to_csv(ROOT / "docs" / "phase3" / "soil_stations_summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(summ[summ.depth_m.isin([0.2, 0.4, 0.8])].pivot_table(index=["region", "gage_id", "name"], columns="depth_m",
                                                              values="observed_djf_days").to_string())


if __name__ == "__main__":
    main()
