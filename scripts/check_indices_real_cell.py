"""Phase 2 check: GDD and Huglin index for one real grid cell, pipeline vs an independent calculation.

    .venv\\Scripts\\python scripts\\check_indices_real_cell.py            # fetch (once) + compare
    <xclim-venv>\\python scripts\\check_indices_real_cell.py --xclim     # add xclim's values

Data: ERA5-Land daily 2 m Tmax/Tmin for the cell nearest Ithaca, NY, 1991-2020, from the Open-Meteo
archive API (models=era5_land, daily aggregation in GMT). Provenance goes in data/raw/check/.
The "hand" calculation is a plain day-by-day loop written from the published formulas and does not
import vitigaps.climate. xclim (Ouranos) is run in a separate environment as a second, external check.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "check"
NC = RAW / "ithaca_era5land_1991_2020.nc"
OUT = ROOT / "docs" / "phase2" / "index_check_ithaca.csv"
QUERY = {"latitude": 42.44, "longitude": -76.50, "start_date": "1991-01-01", "end_date": "2020-12-31",
         "daily": "temperature_2m_max,temperature_2m_min", "models": "era5_land", "timezone": "GMT"}
URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch():
    import requests
    import xarray as xr
    RAW.mkdir(parents=True, exist_ok=True)
    r = requests.get(URL, params=QUERY, timeout=120)
    r.raise_for_status()
    j = r.json()
    d = j["daily"]
    t = pd.to_datetime(d["time"])
    shape = (len(t), 1, 1)
    ds = xr.Dataset(
        {"tasmax": (("time", "lat", "lon"), np.array(d["temperature_2m_max"], float).reshape(shape)),
         "tasmin": (("time", "lat", "lon"), np.array(d["temperature_2m_min"], float).reshape(shape))},
        coords={"time": t, "lat": [j["latitude"]], "lon": [j["longitude"]]})
    for v in ds.data_vars:
        ds[v].attrs["units"] = "degC"
    ds.attrs.update(source=URL, query=json.dumps(QUERY),
                    retrieved_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    note="ERA5-Land via Open-Meteo; Copernicus Climate Change Service data (CC BY 4.0)")
    ds.to_netcdf(NC)
    meta = {k: v for k, v in j.items() if k != "daily"} | {"query": QUERY, "url": URL,
                                                             "retrieved_utc": ds.attrs["retrieved_utc"]}
    (RAW / "ithaca_era5land_1991_2020.provenance.json").write_text(json.dumps(meta, indent=2))
    print(f"fetched {len(t)} days for cell {j['latitude']}, {j['longitude']} -> {NC}")


def huglin_k_by_hand(lat: float) -> float:
    """Latitude bands of the Huglin day-length coefficient (see PARAM_SOURCES.md)."""
    a = abs(lat)
    for upper, k in ((40, 1.00), (42, 1.02), (44, 1.03), (46, 1.04), (48, 1.05)):
        if a <= upper:
            return k
    return 1.06


def by_hand(df: pd.DataFrame, lat: float) -> pd.DataFrame:
    """Day-by-day loop. GDD: sum over Apr 1-Oct 31 of max(0, (Tx+Tn)/2 - 10).
    HI: k * sum over Apr 1-Sep 30 of max(0, ((Tmean-10) + (Tx-10)) / 2)."""
    k = huglin_k_by_hand(lat)
    res = {}
    for day, tx, tn in zip(df.index, df.tmax, df.tmin):
        y = res.setdefault(day.year, {"gdd": 0.0, "hi": 0.0})
        tm = (tx + tn) / 2
        if 4 <= day.month <= 10:
            y["gdd"] += max(0.0, tm - 10)
        if 4 <= day.month <= 9:
            y["hi"] += max(0.0, ((tm - 10) + (tx - 10)) / 2)
    return pd.DataFrame({yr: {"GDD_hand": v["gdd"], "HI_hand": v["hi"] * k} for yr, v in res.items()}).T


def pipeline() -> pd.DataFrame:
    sys.path.insert(0, str(ROOT / "src"))
    from vitigaps.climate import add_season_coords, load_scenario, season_indices
    idx = season_indices(add_season_coords(load_scenario(NC)), {})
    return pd.DataFrame({"GDD_pipeline": idx.GDD.values.ravel(), "HI_pipeline": idx.HI.values.ravel()},
                        index=idx.syear.values)


def with_xclim() -> pd.DataFrame:
    import xarray as xr
    import xclim
    from xclim import indices as xi
    ds = xr.open_dataset(NC).isel(lat=0, lon=0)
    tas = ((ds.tasmax + ds.tasmin) / 2).assign_attrs(units="degC")
    tasmax = ds.tasmax.assign_attrs(units="degC")
    tas = tas.assign_attrs(standard_name="air_temperature", cell_methods="time: mean within days")
    # xclim's own month selection (indicator interface), so xclim does the windowing itself.
    gdd = xclim.atmos.growing_degree_days(tas=tas, thresh="10 degC", freq="YS", month=list(range(4, 11)))
    # method="huglin" = stepwise 40-50 deg table. NB xclim 0.62.0: above 50 deg the default
    # cap_value=1.0 gives k = 2.0 (code adds 1); irrelevant here (42.4 N), see RESEARCH_LOG.
    hi = xi.huglin_index(tas, tasmax, lat=ds.lat.assign_attrs(units="degrees_north"), thresh="10 degC",
                         method="huglin", start_date="04-01", end_date="10-01", freq="YS")
    print("xclim", xclim.__version__)
    return pd.DataFrame({"GDD_xclim": gdd.values, "HI_xclim": hi.values},
                        index=gdd.time.dt.year.values), xclim.__version__


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xclim", action="store_true", help="run inside an environment with xclim")
    a = ap.parse_args(argv)
    if a.xclim:
        x, ver = with_xclim()
        res = pd.read_csv(OUT, index_col="year").join(x)
        res.attrs = {}
        res.to_csv(OUT, index_label="year")
        (OUT.parent / "xclim_version.txt").write_text(f"xclim {ver}\n")
    else:
        if not NC.exists():
            fetch()
        import xarray as xr
        ds = xr.open_dataset(NC).isel(lat=0, lon=0)
        lat = float(ds.lat)
        df = pd.DataFrame({"tmax": ds.tasmax.values, "tmin": ds.tasmin.values},
                          index=pd.DatetimeIndex(ds.time.values))
        res = pipeline().join(by_hand(df, lat))
        OUT.parent.mkdir(parents=True, exist_ok=True)
        res.to_csv(OUT, index_label="year")
    res = pd.read_csv(OUT, index_col="year")
    for v in ("GDD", "HI"):
        for other in ("hand", "xclim"):
            if f"{v}_{other}" in res:
                d = (res[f"{v}_pipeline"] - res[f"{v}_{other}"]).abs()
                print(f"{v}: pipeline vs {other:5s}  max |diff| = {d.max():.6f}  "
                      f"(mean {v} = {res[f'{v}_pipeline'].mean():.1f}, n = {len(res)} years)")


if __name__ == "__main__":
    main()
