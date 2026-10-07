# coldvine

Desk-research toolkit for two contested questions in viticulture:

1. **Does deficit irrigation improve grape quality, and does it depend on cultivar water behaviour?** → systematic search (`openalex`) + meta-analysis (`meta`)
2. **How much wine-growing area does warming remove once cultivar switching is allowed?** → climate indices + suitability scenarios (`climate`)

```
python3 -m venv .venv   # Windows: py -3.12 -m venv .venv
make install     # installs exact versions from requirements-lock.txt into .venv
make test        # unit tests (live API tests: set COLDVINE_LIVE=1, run pytest -m live)
make demo        # runs everything on SYNTHETIC data -> outputs/demo/
```

`requirements.txt` lists the direct dependencies; `requirements-lock.txt` pins every package to the
versions last verified. Without `make` (e.g. plain Windows PowerShell), run the recipes directly:

```
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pytest -q
$env:PYTHONPATH = "src"
.venv\Scripts\python examples\make_demo_data.py
.venv\Scripts\python -m coldvine.meta --config examples/demo_config.yaml
.venv\Scripts\python -m coldvine.climate --config examples/demo_config.yaml
```

## Registrations (OSF)

| Document | Current registration: DOI (page) | Registered (UTC) | Made from project | Registered files (SHA-256) | Replaces (withdrawn) |
|---|---|---|---|---|---|
| Preregistration, `PREREGISTRATION.md` | doi:10.17605/OSF.IO/T39A5 (https://osf.io/t39a5) | 2026-10-04 22:46 | https://osf.io/xke4q | `coldvine_repo_c4a12cf.zip` (167f8c9f…), holding commit `c4a12cf` (tag `prereg-osf`); `PREREGISTRATION_registered_c4a12cf.md` (7b6e8242…) | doi:10.17605/OSF.IO/J2R4T, registered 2026-09-30 23:47 (project https://osf.io/k6ecj): the same zip plus `PREREGISTRATION_registered_99a5ec8.md` (d3ae1111…) |
| Amendment 1, `docs/phase4/AMENDMENT_1.md` | doi:10.17605/OSF.IO/AUWF7 (https://osf.io/auwf7) | 2026-10-05 04:43 | https://osf.io/gqd4r | `AMENDMENT_1_e3736b5.md` (6b71b7f7…), commit `e3736b5` | doi:10.17605/OSF.IO/QZ7SM, registered 2026-10-03 20:57 (project https://osf.io/f52k7): `AMENDMENT_1_879c0e4.md` (4f740389…) |
| Amendment 2, `docs/phase4/AMENDMENT_2.md` | doi:10.17605/OSF.IO/CWUZH (https://osf.io/cwuzh) | 2026-10-05 05:20 | https://osf.io/gmnke | `AMENDMENT_2_3d9f535.md` (b7df7963…), commit `3d9f535` | none: the first Amendment 2 was never registered (only a draft existed) |

Reason for the replacement (author): an upload error in the first base registration, which held the 99a5ec8 copy of
the preregistration besides the c4a12cf repository; the base and Amendment 1 were withdrawn and all three registered
again. No hypothesis or method changed; the replacements stand (author, 2026-10-06).
Both registered amendment files cite the base as https://osf.io/xke4q (doi:10.17605/OSF.IO/XKE4Q): that is the
associated project. **The base registration is doi:10.17605/OSF.IO/T39A5**; the author added OSF updates to AUWF7
and CWUZH saying so. Comparison of the files: RESEARCH_LOG.md, 2026-10-06.

## Repo layout

```
config.yaml                 all settings for real runs
src/coldvine/openalex.py    search -> dedupe -> prioritised screening sheet (+ optional OA PDFs)
src/coldvine/meta.py        lnRR effect sizes, REML random effects, study-clustered meta-regression, forest plots
src/coldvine/climate.py     GST, Winkler GDD, Huglin, heat days, GFV-style veraison, suitability, adaptation comparison
src/coldvine/doi.py         check that cited DOIs resolve:  python -m coldvine.doi NOVELTY_REPORT.md
src/coldvine/config.py      UTF-8 config loader (non-English search terms work on Windows)
configs/phase1_novelty.yaml Phase 1 literature search (EN/RU/ZH); results in NOVELTY_REPORT.md + docs/phase1/
scripts/check_indices_real_cell.py   GDD/Huglin for a real ERA5-Land cell vs a hand loop and xclim (docs/phase2/)
scripts/benchmark_memory.py          peak memory, whole grid vs dask-chunked
data/DATA_SOURCES.md        where every dataset came from, when, and under what terms
DATA_PLAN.md                Phase 3 plan: sources, variables, sizes, access
configs/regions.yaml        the six study regions: site, bounding box, local standard UTC offset (draft)
scripts/estimate_data_sizes.py       download sizes / request counts per region and source
src/coldvine/fetch.py       request builders + runners: ERA5-Land (CDS, incl. <=1x1 deg time-series tiles), NEX (NCSS), ISIMIP (cut-outs)
src/coldvine/winter.py      DJF winter variability metrics (any calendar)
src/coldvine/era5land.py    read ERA5-Land time-series tiles (multi-variable zips), join tiles
src/coldvine/masks.py       elevation mask (ETOPO1 cell mean) at any grid resolution
src/coldvine/stations.py    GHCN-Daily: read, QC, detect each station's observation day window
src/coldvine/daydef.py      find the day boundary (UTC offset) of a gridded daily Tmax/Tmin product
src/coldvine/soil.py        station soil temperature (Tran et al. 2024 compilation), observed values only
src/coldvine/chill.py       Chill Portions (Dynamic model, as in chillR 0.77)
src/coldvine/hourly.py      chillR hourly rebuild from daily Tmin/Tmax; rescaling of real hourly traces
src/coldvine/hardiness.py   bud cold-hardiness models NYUS.1 (LT10/50/90) and WAUS.2, with parameter tables
src/coldvine/falsespring.py false-spring events and midwinter kill from predicted hardiness
src/coldvine/burial.py      Minusinsk uncovering and covering dates; soil input for the burial sensitivity
src/coldvine/amurensis.py   V. amurensis lab and field LTE data: readers and cleaning rules (Amendment 2)
src/coldvine/firewall.py    preregistered firewall as a code guard (configs/firewall.yaml)
src/coldvine/lt50.py        observed LT50 tables (NYUS.2.3, NYUS.1 data)
src/coldvine/vivc.py        pedigrees from the Vitis International Variety Catalogue
scripts/check_models_against_sources.py  NYUS.1/WAUS.2 vs Kovaleski et al. 2023 (error metrics only)
scripts/hourly_check_stage1.py      pre-registered hourly-rebuild check, stage 1 (docs/phase4/)
scripts/lt50_inventory.py, scripts/vivc_pedigrees.py   Phase 4 data inventory (docs/phase4/)
scripts/fetch_validation_weather.py ERA5-Land hourly temperature at the observed-LT50 sites
scripts/validate_hardiness.py       hardiness models vs independent observed LT50 (inputs check; --run in Phase 5)
scripts/minusinsk_covering_cues.py  dates of the local covering cues at the Minusinsk stations (docs/phase4/)
docs/phase4/AMENDMENT_1.md          amendment 1 (registered, doi:10.17605/OSF.IO/AUWF7): hardiness-model details
docs/phase4/AMENDMENT_2.md          amendment 2 (registered, doi:10.17605/OSF.IO/CWUZH): V. amurensis fitting protocol
scripts/amurensis_inventory.py      inventory and checks of the V. amurensis data (docs/phase4/)
scripts/hourly_check_stage2.py      pre-registered hourly-rebuild check, stage 2 (docs/phase5/)
src/coldvine/nyus1fit.py, scripts/fit_amurensis.py   V. amurensis NYUS.1 grid search, as in Amendment 2 (docs/phase5/)
data/RECEIVED_2026-10-02.md, .sha256  provenance and checksums of the files received 2026-10-02
docs/permissions/                   permission letters for third-party data and code
scripts/extract_soil_stations.py     observed soil temperatures near each region (data/processed/)
scripts/station_eligibility.py       which stations can anchor a site (docs/phase3/)
scripts/reference_day_definition.py  GMFD (NEX) and W5E5 (ISIMIP) day-definition tests (docs/phase3/)
scripts/screening_preview.py         what each variant of screening Rule A does on the historical pilot
scripts/station_compare.py, configs/stations.yaml   stations vs ERA5-Land / NEX / ISIMIP on matched day definitions
PREREGISTRATION.md          registered preregistration (doi:10.17605/OSF.IO/T39A5; tag prereg-osf): hypotheses, metrics, screening, decision rules
docs/prereg_PI_items.md     methodological evaluation and rationale for key preregistration decisions
scripts/fetch_era5land_ts.py         ERA5-Land hourly time series per region, tile by tile
scripts/fetch_pilot.py, configs/pilot_finger_lakes.yaml   NEX / ISIMIP pilot downloads
scripts/pilot_compare.py, scripts/plot_pilot_winter.py    pilot comparison table and figure (docs/phase3/)
scripts/utc_vs_local_days.py         UTC vs local-standard-time days: effect on key indices
scripts/map_region_box.py            region box on ETOPO1 elevation (docs/maps/)
RESEARCH_LOG.md, PARAM_SOURCES.md   decision log; every model parameter with its source and status
data/extraction_template.csv + data/CODEBOOK.md    what to extract from each paper, and how
data/cultivar_params.csv    PLACEHOLDER cultivar thresholds (replace before real use)
scripts/metafor_check.R     cross-check in R (metafor + clubSandwich CR2)
examples/                   synthetic data generator + demo config
```

## Workflow 1: systematic review and meta-analysis

1. **Register a protocol first** (OSF). Fix the question, inclusion criteria, outcomes, and moderators before you see results.
2. `make search`. Produces `screening.csv` sorted by a transparent keyword priority score, plus `search_log.csv` for your PRISMA diagram. Works without a key (throttled, 1000 credits/day as of 2026-09); a free OpenAlex key raises the budget 10x. Set it as the environment variable `OPENALEX_API_KEY`, never in `config.yaml`. `mailto` is optional.
3. **Screen by hand.** The score only orders the queue. Also search Web of Science/Scopus if you can, and hand-search reference lists; OpenAlex alone will miss some papers.
4. **Extract** into `data/extraction_template.csv` following `data/CODEBOOK.md`. Every number must be checked against the paper, and 20% should be double-extracted.
5. `make meta`. Outputs per outcome: pooled % change, I², Egger-type small-study test (at ≥10 studies), and moderator tables with cluster-robust tests.
6. Cross-check the headline models with `scripts/metafor_check.R`.

**The key analysis for the literature conflict** is the `hydraulic_class` × `hydraulic_class_source` pair: does the cultivar effect hold only when water behaviour was measured rather than assumed?

## Workflow 2: climate suitability

1. **Get daily Tmax/Tmin** for your region as NetCDF: a baseline (e.g. CHELSA-W5E5 or ERA5-Land, 1981–2010) and bias-adjusted CMIP6 futures (e.g. ISIMIP3b). Use several GCMs per scenario; single-model results are not publishable.
2. **Replace `data/cultivar_params.csv`** with sourced values. Thermal-time thresholds come from the Parker et al. GFV papers; GST ranges come from Jones-style maturity groupings. Check the base temperature and start day match `climate.py` (base 0 °C from season day 60).
3. Set `incumbent_cultivars` to what the region grows now, then `make climate`.
4. Main output is `adaptation_comparison.csv`: the share of today's viable area kept with incumbents only vs with any cultivar in the portfolio.

**Before you trust results:**
- Validate predicted veraison against observed phenology or historical harvest-date records for your region.
- Run sensitivity analysis on `latest_veraison_doy`, `max_heat_days` and `suitable_year_fraction`.

## Known limitations (state these in any write-up)

- Suitability here is thermal only: no water balance, frost, disease pressure, or soils.
- Suitable-area shares use the latitude-weighted grid, not planted area. Mask to vineyard land-cover for realistic numbers.
- Robust tests use the CR1 correction. With fewer than about 20 studies, prefer the CR2 results from the R script.
- The demo outputs are synthetic and mean nothing.

## Data attribution

### ERA5-Land (Copernicus Climate Change Service), licence CC-BY 4.0

Copernicus requires, in addition to the licence: cite the CDS catalogue entry, and give clear, visible
attribution to the Copernicus programme and to each data product used. Wording below is copied from the
"Citation and attribution" boxes on the CDS dataset pages (retrieved 2026-09-26).

**Copernicus programme:** Generated using Copernicus Climate Change Service information 2026. Neither the
European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or
data it contains. *(Use "Contains modified Copernicus Climate Change Service information" for derived
products such as derived indices.)*

**Datasets used**

- Copernicus Climate Change Service, Climate Data Store, (2024): ERA5-land post-processed daily-statistics
  from 1950 to present. Copernicus Climate Change Service (C3S) Climate Data Store (CDS),
  DOI: 10.24381/cds.e9c9c792 (Accessed on 25-SEP-2026)
- Copernicus Climate Change Service (C3S) (2019): ERA5-Land hourly data from 1950 to present. Copernicus
  Climate Change Service (C3S) Climate Data Store (CDS). DOI: 10.24381/cds.e2161bac (Accessed on 26-SEP-2026)

**Data citations** (as given by CDS)

- Muñoz Sabater, J., Comyn-Platt, E., Hersbach, H., Bell, B., Berrisford, P., Biavati, G., Horányi, A.,
  Muñoz Sabater, J., Nicolas, J., Peubey, C., Radu, R., Rozum, I., Schepers, D., Simmons, A., Soci, C.,
  Dee, D., Thépaut, J-N., Cagnazo, C., Cucchi, M. (2024): ERA5-land post-processed daily-statistics from
  1950 to present. C3S CDS, DOI: 10.24381/cds.e9c9c792
- Muñoz Sabater, J. (2019): ERA5-Land hourly data from 1950 to present. C3S CDS,
  DOI: 10.24381/cds.e2161bac

Update the "Accessed on" dates to the final download date before publication. Attribution for the other
sources (NEX-GDDP-CMIP6, ISIMIP3b, raw CMIP6, Open-Meteo) is added here when their data enter an analysis;
see `data/DATA_SOURCES.md`.
