"""Build and run data requests: ERA5-Land (Copernicus CDS), NEX-GDDP-CMIP6 (NASA NCSS), ISIMIP3b (cut-outs).

The request builders are pure functions (tested); the runners do the network work, skip files that
already exist, and append one line per file to a CSV manifest (source, request, size, UTC time).
Boxes are [north, west, south, east] with longitudes -180..180, as in configs/regions.yaml.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import time
from pathlib import Path

import requests

NCSS = "https://ds.nccs.nasa.gov/thredds/ncss/grid/AMES/NEX/GDDP-CMIP6"
NEX_CATALOG = "https://ds.nccs.nasa.gov/thredds/catalog/AMES/NEX/GDDP-CMIP6"
ISIMIP_DATA = "https://data.isimip.org/api/v1"
ISIMIP_FILES = "https://files.isimip.org/api/v2"


# ---------------------------------------------------------------- pure builders
def tz_string(offset_h: int) -> str:
    """CDS time_zone value for a whole-hour UTC offset, e.g. -5 -> 'utc-05:00'."""
    if offset_h != int(offset_h) or not -12 <= offset_h <= 14:
        raise ValueError(f"CDS supports whole-hour offsets -12..+14, got {offset_h}")
    return f"utc{'+' if offset_h >= 0 else '-'}{abs(int(offset_h)):02d}:00"


def cds_daily_request(variable: str, statistic: str, year: int, box, offset_h: int) -> dict:
    """One CDS daily-statistics request (the product allows 1 variable x 1 statistic x 1 year)."""
    return {"variable": [variable], "year": str(year), "month": [f"{m:02d}" for m in range(1, 13)],
            "day": [f"{d:02d}" for d in range(1, 32)], "daily_statistic": statistic,
            "time_zone": tz_string(offset_h), "frequency": "1_hourly", "area": list(box)}


def lon360(lon: float) -> float:
    """-180..180 -> 0..360 (NEX-GDDP-CMIP6 longitudes)."""
    return lon % 360


def nex_ncss_params(var: str, year: int, box) -> dict:
    """NCSS subset of one yearly file. `temporal=all` rather than dates: each file holds one year, and
    in 360_day models (e.g. UKESM1-0-LL) Dec 31 does not exist, so an explicit end date is rejected (HTTP 400)."""
    n, w, s, e = box
    return {"var": var, "north": n, "south": s, "west": lon360(w), "east": lon360(e), "horizStride": 1,
            "temporal": "all", "accept": "netcdf4"}


def pick_latest_versions(names: list[str]) -> dict[int, str]:
    """{year: file name} keeping the highest '_vX.Y' version per year (unversioned = v0)."""
    best: dict[int, tuple[float, str]] = {}
    for nm in names:
        m = re.search(r"_(\d{4})(?:_v(\d+(?:\.\d+)?))?\.nc$", nm)
        if not m:
            continue
        yr, ver = int(m.group(1)), float(m.group(2) or 0)
        if yr not in best or ver > best[yr][0]:
            best[yr] = (ver, nm)
    return {yr: nm for yr, (_, nm) in sorted(best.items())}


def isimip_bbox(box) -> list[float]:
    """ISIMIP cutout_bbox order: [west, east, south, north]."""
    n, w, s, e = box
    return [w, e, s, n]


def files_overlapping(names: list[str], y0: int, y1: int) -> list[str]:
    """ISIMIP files named ..._YYYY_YYYY.nc or ..._YYYYMMDD-YYYYMMDD.nc (W5E5) that overlap [y0, y1]."""
    out = []
    for nm in names:
        m = re.search(r"_(\d{4})(?:\d{4})?[_-](\d{4})(?:\d{4})?\.nc$", nm)
        if m and int(m.group(1)) <= y1 and int(m.group(2)) >= y0:
            out.append(nm)
    return sorted(out)


# ---------------------------------------------------------------- manifest
def log_manifest(manifest: Path, **row):
    manifest.parent.mkdir(parents=True, exist_ok=True)
    new = not manifest.exists()
    row = {"utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **row}
    with open(manifest, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["utc", "source", "file", "bytes", "request"])
        if new:
            w.writeheader()
        w.writerow({k: row.get(k) for k in w.fieldnames})


def _get(url, params=None, tries=6, timeout=300):
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            if r.status_code < 500 and r.status_code != 429:
                r.raise_for_status()
                return r
        except requests.RequestException:
            if i == tries - 1:
                raise
        time.sleep(min(2 ** i * 5, 120))
    raise RuntimeError(f"failed repeatedly: {url}")


# ---------------------------------------------------------------- NEX-GDDP-CMIP6
def nex_files(model: str, scenario: str, run: str, var: str) -> dict[int, str]:
    xml = _get(f"{NEX_CATALOG}/{model}/{scenario}/{run}/{var}/catalog.xml").text
    return pick_latest_versions(re.findall(r'name="([^"]+\.nc)"', xml))


def fetch_nex(model, scenario, run, var, years, box, out_dir: Path, manifest: Path) -> int:
    files = nex_files(model, scenario, run, var)
    n = 0
    for yr in years:
        if yr not in files:
            raise FileNotFoundError(f"NEX {model} {scenario} {var}: no file for {yr}")
        dest = out_dir / model / f"{var}_{scenario}_{yr}.nc"
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        url = f"{NCSS}/{model}/{scenario}/{run}/{var}/{files[yr]}"
        params = nex_ncss_params(var, yr, box)
        r = _get(url, params)
        dest.write_bytes(r.content)
        log_manifest(manifest, source="NEX-GDDP-CMIP6 v2.0 (NASA NCSS)", file=str(dest), bytes=len(r.content),
                     request=json.dumps({"url": url, **params}))
        n += 1
    return n


# ---------------------------------------------------------------- ISIMIP3b
def isimip_dataset_files(model: str, scenario: str, var: str) -> list[str]:
    """Paths of the bias-adjusted daily global files (primary or secondary tier)."""
    for product in ("InputData", "SecondaryInputData"):
        r = _get(f"{ISIMIP_DATA}/datasets/", {"simulation_round": "ISIMIP3b", "product": product,
                 "climate_forcing": model.lower(), "climate_scenario": scenario, "climate_variable": var,
                 "time_step": "daily", "page_size": 10}).json()
        for d in r.get("results", []):
            if d["specifiers"].get("region") == "global":
                full = _get(f"{ISIMIP_DATA}/datasets/{d['id']}/").json()
                return sorted(f["path"] for f in full.get("files", []))
    raise FileNotFoundError(f"ISIMIP3b {model} {scenario} {var}")


def fetch_isimip(model, scenario, var, y0, y1, box, out_dir: Path, manifest: Path, poll_s=15) -> int:
    paths = files_overlapping(isimip_dataset_files(model, scenario, var), y0, y1)
    n = 0
    for p in paths:
        dest = out_dir / model.lower() / (Path(p).stem + "_cutout.zip")
        if dest.exists():
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        body = {"paths": [p], "operations": [{"operation": "cutout_bbox", "bbox": isimip_bbox(box)}]}
        job = requests.post(ISIMIP_FILES, json=body, timeout=120).json()
        while job.get("status") in ("queued", "started", "deferred", "scheduled"):
            time.sleep(poll_s)
            job = _get(job["job_url"]).json()
        if job.get("status") != "finished":
            raise RuntimeError(f"ISIMIP cutout failed for {p}: {job}")
        r = _get(job["file_url"])
        dest.write_bytes(r.content)
        log_manifest(manifest, source="ISIMIP3b (files API cutout_bbox)", file=str(dest), bytes=len(r.content),
                     request=json.dumps(body))
        n += 1
    return n


# ---------------------------------------------------------------- ERA5-Land (CDS)
def cds_client():
    """ecmwf-datastores client using the url/key in ~/.cdsapirc (the cdsapi config file)."""
    from ecmwf.datastores import Client
    cfg = dict(line.split(":", 1) for line in open(os.path.expanduser("~/.cdsapirc")) if ":" in line)
    return Client(url=cfg["url"].strip(), key=cfg["key"].strip())


def cds_timeseries_request(variables: list[str], box, start: str, end: str, fmt: str = "netcdf") -> dict:
    """ERA5-Land time-series product: hourly record from start to end (YYYY-MM-DD) for a box.
    `date` is required although the process description omits it (form.json lists it; without it the job
    fails with MultiAdaptorNoDataError). Available range on 2026-09-26: 1950-01-02 .. 2026-09-21.
    Cost = variables x grid points (limit 500 per request, from the CDS costing endpoint 2026-09-26)."""
    return {"variable": list(variables), "area": list(box), "date": [f"{start}/{end}"], "data_format": fmt}


def fetch_cds(dataset: str, request: dict, dest: Path, manifest: Path, poll_s: int = 30) -> Path:
    """Submit one CDS request, wait, download to dest (skipped if dest exists), log it."""
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    c = cds_client()
    t0 = time.time()
    remote = c.submit(dataset, request)
    while (st := remote.status) not in ("successful", "failed", "rejected", "dismissed", "deleted"):
        time.sleep(poll_s)
    if st != "successful":
        raise RuntimeError(f"CDS {dataset} request ended as {st}: {request}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    remote.download(str(tmp))          # time-series product delivers a zip holding one NetCDF
    tmp.replace(dest)
    log_manifest(manifest, source=f"Copernicus CDS {dataset}", file=str(dest), bytes=dest.stat().st_size,
                 request=json.dumps({"dataset": dataset, **request, "elapsed_s": round(time.time() - t0)}))
    return dest


def grid_box(lats, lons, pad_cells: int = 1, res: float = 0.1) -> list[float]:
    """[north, west, south, east] around the grid points nearest the given sites, plus pad_cells on each side.
    Edges lie half a cell outside the outermost grid points, so the product's half-open boxes include exactly
    those points (ERA5-Land grid points lie on multiples of 0.1 degree)."""
    la = [round(x / res) * res for x in lats]
    lo = [round(x / res) * res for x in lons]
    m = (pad_cells + 0.5) * res
    return [round(max(la) + m, 4), round(min(lo) - m, 4), round(min(la) - m, 4), round(max(lo) + m, 4)]


def tiles(box, max_deg: float = 1.0) -> list[list[float]]:
    """Split [north, west, south, east] into tiles of at most max_deg x max_deg.
    The time-series product fails (MultiAdaptorNoDataError) for boxes larger than 1 x 1 deg, although the
    costing endpoint accepts them (tested 2026-09-26: 1.0x1.0 ok; 1.0x1.2 and 1.1x1.0 fail). Its boxes are
    half-open (south and east edges included, north and west excluded), so adjacent tiles don't overlap."""
    n, w, s, e = box
    out, lat = [], n
    while lat - s > 1e-9:
        lat2 = round(max(s, lat - max_deg), 6)
        lon = w
        while e - lon > 1e-9:
            lon2 = round(min(e, lon + max_deg), 6)
            out.append([lat, lon, lat2, lon2])
            lon = lon2
        lat = lat2
    return out
