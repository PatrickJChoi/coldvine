# Data sources

Every dataset used, with where it came from, when it was retrieved and how. Raw files live in
`data/raw/` (git-ignored); provenance files next to them record the exact request.

| Dataset | Used for | Source / request | Retrieved (UTC) | Size | Licence / terms | Local path |
|---|---|---|---|---|---|---|
| ERA5-Land daily 2 m Tmax/Tmin, 1 grid cell (42.40 N, 76.50 W; nearest to Ithaca, NY), 1991-01-01 to 2020-12-31 | Phase 2 check of GDD and Huglin (pipeline vs hand loop vs xclim) | Open-Meteo archive API `https://archive-api.open-meteo.com/v1/archive`, `models=era5_land`, `daily=temperature_2m_max,temperature_2m_min`, `timezone=GMT` (days are UTC days) | 2026-09-23/24 (exact time in the `.provenance.json`) | 247 kB JSON; 10,958 days, no gaps | Open-Meteo: free for non-commercial use; underlying data from Copernicus Climate Change Service (ERA5-Land), CC BY 4.0 | `data/raw/check/ithaca_era5land_1991_2020.nc` (+ `.provenance.json`) |

Notes
- Open-Meteo reports the chosen cell's elevation as 125 m. Daily max/min are aggregated from hourly
  ERA5-Land in the requested time zone (GMT here). For the Phase 3 analyses, the choice of local vs UTC
  days, and whether to use the Copernicus CDS directly, is still open.
- Regenerate with `.venv\Scripts\python scripts\check_indices_real_cell.py` after deleting the `.nc` file.
