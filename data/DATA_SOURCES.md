# Data sources

Every dataset used, with where it came from, when it was retrieved and how. Raw files live in
`data/raw/` (git-ignored); provenance files next to them record the exact request.

| Dataset | Used for | Source / request | Retrieved (UTC) | Size | Licence / terms | Local path |
|---|---|---|---|---|---|---|
| ERA5-Land daily 2 m Tmax/Tmin, 1 grid cell (42.40 N, 76.50 W; nearest to Ithaca, NY), 1991-01-01 to 2020-12-31 | Phase 2 check of GDD and Huglin (pipeline vs hand loop vs xclim) | Open-Meteo archive API `https://archive-api.open-meteo.com/v1/archive`, `models=era5_land`, `daily=temperature_2m_max,temperature_2m_min`, `timezone=GMT` (days are UTC days) | 2026-09-23/24 (exact time in the `.provenance.json`) | 247 kB JSON; 10,958 days, no gaps | Open-Meteo: free for non-commercial use; underlying data from Copernicus Climate Change Service (ERA5-Land), CC BY 4.0 | `data/raw/check/ithaca_era5land_1991_2020.nc` (+ `.provenance.json`) |
| ERA5-Land hourly **time series**, 2 m temperature, Finger Lakes box (2 tiles), 1950-01-02 to 2026-09-21 | Phase 3 pilot: ERA5-Land reference; UTC-vs-local days; check of the CDS time_zone option | CDS `reanalysis-era5-land-timeseries` (`scripts/fetch_era5land_ts.py`; requests in `data/raw/era5land_ts/manifest.csv`) | 2026-09-26 | 414 MB (2 zips) | CC-BY 4.0 (see README, Data attribution) | `data/raw/era5land_ts/finger_lakes/` |
| ERA5-Land post-processed **daily statistics**, t2m daily maximum, `utc-05:00`, 1985, Finger Lakes box | Speed test of the daily route; cross-check of our own local-day aggregation | CDS `derived-era5-land-daily-statistics` | 2026-09-26 | 145 kB | CC-BY 4.0 | `data/raw/pilot/era5land_test/` |
| ERA5-Land time series, 1-month test boxes (format and area-limit tests) | Establish the ≤1°×1° tile limit | CDS `reanalysis-era5-land-timeseries` | 2026-09-26 | 1.3 MB | CC-BY 4.0 | `data/raw/pilot/ts_format_test/` |
| ERA5-Land hourly 2 m temperature, 1 cell per region (nearest the site), 1984-12-31 to 2015-01-01 | UTC-vs-local-day comparison, all six regions (`scripts/utc_vs_local_days.py`) | Open-Meteo archive API, `models=era5_land`, `timezone=GMT` | 2026-09-26 | 36 MB (6 JSON) | Open-Meteo non-commercial terms; Copernicus data CC-BY 4.0 | `data/raw/openmeteo_hourly/` |
| NEX-GDDP-CMIP6 v2.0 historical tasmax/tasmin, 5 models, 1985–2014, Finger Lakes box | Phase 3 pilot (NEX vs ISIMIP) | NASA NCCS THREDDS NetCDF Subset Service (`scripts/fetch_pilot.py`; requests in `data/raw/pilot/manifest.csv`) | 2026-09-26 | 20.8 MB (300 files) | per model in file metadata | `data/raw/pilot/nex_finger_lakes/` |
| ISIMIP3b bias-adjusted (W5E5) historical tasmax/tasmin, 5 models, 1981–2014 decadal files cut to the Finger Lakes box | Phase 3 pilot (NEX vs ISIMIP) | ISIMIP files API `cutout_bbox` (`scripts/fetch_pilot.py`) | 2026-09-26 | 178.9 MB (40 zips) | CC0 1.0; ISIMIP terms of use (credit data providers) | `data/raw/pilot/isimip_finger_lakes/` |
| NOAA ETOPO1 1 arc-minute relief, 51.0–56.5 N, 88.5–95.0 E | Minusinsk box map (`scripts/map_region_box.py`) | NOAA ERDDAP `etopo180` (griddap) | 2026-09-26 | 269 kB | free use and redistribution (NOAA); Amante & Eakins 2009, NOAA Tech Memo NESDIS NGDC-24 | `data/raw/etopo/` |

Notes
- Open-Meteo reports the chosen cell's elevation as 125 m. Daily max/min are aggregated from hourly
  ERA5-Land in the requested time zone (GMT here). For the Phase 3 analyses, the choice of local vs UTC
  days, and whether to use the Copernicus CDS directly, is still open.
- Regenerate with `.venv\Scripts\python scripts\check_indices_real_cell.py` after deleting the `.nc` file.
