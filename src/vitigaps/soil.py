"""Station soil temperature from the Tran et al. 2024 compilation (Figshare doi:10.6084/m9.figshare.24136167).

One tab-separated file per station: Time (e.g. 01-Jan-1960), Depth_<m> and Flag_<m> for each depth. Flag 1 =
observed, 2 = reconstructed by the authors' LSTM from ERA5-Land. Only observed values may be used to check
ERA5-Land (the reconstructions would make the check circular), so `observed_only=True` is the default.
Russian stations (RIHMI-WDC): in snowy winters a single reading near 14:00 local time, not a daily minimum.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

OBSERVED, RECONSTRUCTED = 1, 2


def read_tran_tg(path: Path, observed_only: bool = True) -> pd.DataFrame:
    """Long table: date, depth_m, soil_t (degC), flag. Missing values dropped."""
    d = pd.read_csv(path, sep="\t")
    d["date"] = pd.to_datetime(d.pop("Time"), format="%d-%b-%Y")
    depths = [c.split("_", 1)[1] for c in d.columns if c.startswith("Depth_")]
    parts = [pd.DataFrame({"date": d["date"], "depth_m": float(z), "soil_t": d[f"Depth_{z}"], "flag": d[f"Flag_{z}"]})
             for z in depths]
    out = pd.concat(parts, ignore_index=True).dropna(subset=["soil_t", "flag"])
    out["flag"] = out["flag"].astype(int)
    if observed_only:
        out = out[out.flag == OBSERVED]
    return out.sort_values(["depth_m", "date"]).reset_index(drop=True)


def read_tran_metadata(path: Path) -> pd.DataFrame:
    """Station list (Metadata_Tg.txt): gage_id, name, lat, lon, elev_m, depths (list of metres)."""
    rows = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines()[4:]:
        f = [x for x in line.split("\t") if x.strip() != ""]
        try:
            name, gid, lat, lon, elev, nd = f[0], f[1], float(f[2]), float(f[3]), float(f[4]), int(float(f[5]))
        except (IndexError, ValueError):
            continue
        rows.append({"gage_id": gid, "name": name, "lat": lat, "lon": lon, "elev_m": elev,
                     "depths": [float(x) for x in f[6:6 + nd]]})
    return pd.DataFrame(rows)
