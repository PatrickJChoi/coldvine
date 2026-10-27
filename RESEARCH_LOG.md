# Research log

Newest entries at the bottom. Each entry: date, decision, reason, open questions.
Entries marked **[decision pending]** track methodological questions to evaluate and resolve.

---

## 2026-09-23: Phase 0: orient

### Environment
- Machine: Windows 11, Python 3.12.7 in a project virtualenv (`.venv`), git 2.45.
- `make` and R are **not installed**. `python3` on this machine is the Microsoft Store stub, not real Python.
- Exact package versions pinned in `requirements-lock.txt` (numpy 2.5.3, pandas 3.0.6, xarray 2026.7.0, scipy 1.18.1, ...).

### Decisions
| Decision | Reason |
|---|---|
| Treat `C:\src\viti-gaps\viti-gaps` (inner folder) as the repo root and `git init` there. | It holds README, Makefile, src/. The outer folder only wraps it (probably from unzipping). |
| First commit = files exactly as received. | Gives an untouched baseline to diff against. |
| Project virtualenv instead of installing into the global Python. | Isolates this project's package versions; makes the environment reproducible (Rule 6). |
| Add `requirements-lock.txt` (exact versions) alongside the loose `requirements.txt`. | Rule 6: pin versions. `make install` now installs from the lock file. |
| Add `.gitattributes` forcing LF line endings. | This machine's git converts to CRLF, which can break Makefiles/shell scripts on Linux/Mac. |
| Ran the Makefile recipes directly instead of via `make`. | `make` is not installed on this machine; running recipes directly in PowerShell avoids adding unnecessary system dependencies. |
| Fixed: config files now read as UTF-8 (`vitigaps/config.py`). | On Windows, Russian/Chinese text in config.yaml crashed (UnicodeDecodeError). Needed for Phase 1 multilingual searches. Pure bug fix, no method change. |
| Fixed: `openalex.dedupe` no longer merges distinct non-Latin-title papers. | Title matching kept only a-z/0-9, so all Cyrillic/CJK titles (no DOI) from the same year collapsed into one record. Would silently drop Russian/Chinese literature in Phase 1. |

### Results
- `make test` equivalent: 13/13 original tests passed on arrival; 16/16 after fixes (3 tests added).
- `make demo` equivalent: runs end-to-end on synthetic data; outputs in `outputs/demo/`. Numbers are meaningless by design.

### Weaknesses confirmed by small probes (not yet fixed; scheduled)
1. `climate.add_season_coords` crashes on cftime / `noleap` calendars used by most CMIP6 data. -> Phase 2.
2. `climate.load_scenario` fails on the new Copernicus ERA5 NetCDF layout (`valid_time`, not `time`). -> Phase 2/3.
3. Masked cells (ocean/NaN, common in ERA5-Land at coastal sites like Tampa, Vladivostok, Santa Cruz) get GDD = 0, Huglin = 0, heat days = 0 instead of "missing", which biases regional means downward. -> Phase 2.
4. In leap years every season day-of-year after Feb 28 is shifted by one (Apr 1 = day 92, and Dec 30/31 share day 365). Growing-season windows are off by one day in leap years. -> Phase 2.
5. No dask chunking: whole grids are loaded into memory. -> Phase 2.
6. Screening keyword `RDI` has no word boundaries (matches "accordingly"). Affects screening order only. -> revisit with the deficit-irrigation work.
7. The climate code is growing-season-only (Apr-Oct) and temperature-only; Projects A/B need a dormant-season year (autumn -> spring), snow depth and soil temperature. None of the Phase 4 modules exist yet.
8. `data/cultivar_params.csv` is entirely PLACEHOLDER values (the file says so).

### Open questions
- **[decision pending]** Install GNU make (e.g. via `winget`), or keep running recipes directly in PowerShell?
- **[decision pending]** Flatten the nested `viti-gaps/viti-gaps` folder?
- Kovacs et al. 2003 figures in initial notes (37-93% shoot loss; V. amurensis to about -45 °C) are not yet verified against the source. -> Phase 1.
- The README still frames the repo around deficit irrigation and suitable-area loss (the "Later" project). Rewrite after the Phase 1 novelty check settles the framing.

---

## 2026-09-23: Phase 0 decisions

- Keep running commands directly in PowerShell; do not install `make`.
- Flattened the folder: the repo now lives at `C:\src\viti-gaps`. Rebuilt the virtualenv from `requirements-lock.txt` (a from-scratch reproducibility check): 16/16 tests pass, demo output identical.
- OpenAlex email: left email unconfigured for now; no email sent to OpenAlex.
- Prioritized bug fixes: fixed the "RDI" keyword bug immediately since it affects search ranking; deferred the sea-cell bug to Phase 2 since it resides in the climate processing code.

## 2026-09-23: Phase 1: novelty check

### OpenAlex access rules (checked live and on help.openalex.org, page updated 2026-08-19)
- No key needed for light use. A free key gives 10x the budget. Keyless budget = **1000 credits/day ($0.10)**; one results page = **10 credits**. Hard limit of 100 requests/second.
- Keyless *search* was being throttled ("under elevated load", Retry-After of about 30 s). Single-record lookups were not throttled.
- `mailto` is no longer mentioned in the docs.
- Budget used today: about 470 credits (45 queries plus probes).

### Decisions
| Decision | Reason |
|---|---|
| openalex.py: honour Retry-After; stop with a message if the budget is spent; retry network errors; mailto optional; key read from env var `OPENALEX_API_KEY`; configurable work types; topic-grouped queries; per-query cache; fuller search log. | Needed to run the Phase 1 search at all under the 2026 rules. The key comes from the environment so it never gets committed. |
| Screening keywords must start at a word boundary in Latin text (the "RDI" bug fix). Cyrillic and CJK still match anywhere. | "RDI" matched "accordingly". CJK text has no spaces, so word boundaries would break Chinese matching. Affects reading order only, not inclusion. |
| New `vitigaps/doi.py` checker using the doi.org Handle API. | Rule 2. Covers every registration agency, including the Chinese ones and arXiv's DataCite DOIs. Network errors are never reported as "not found". |
| Search: 45 queries in EN/RU/ZH, top 200 per query, 1970-2026, 6 work types (`configs/phase1_novelty.yaml`). | Balances coverage against the keyless budget. |
| Did not use CyberLeninka's search or API. | Its robots.txt disallows them. Article pages found via web search were read. |
| Small open-access PDFs were fetched to a local scratch folder to read them. | Kept temporary downloads under 1 GB; nothing committed to the repo. |
| Citation details taken from Crossref, not from memory; every DOI in NOVELTY_REPORT.md resolves (38/38, `docs/phase1/doi_check.csv`). | Rules 1-2. |

### Results
- 6,347 records -> 4,534 unique. 25 closest papers plus 13 supplementary: 31 were found by the OpenAlex search, 7 only through follow-up.
- **Project A: partly done.** Closest paper: Campos-Arguedas et al. 2026 (*New Phytologist*). Mechanism already stated by Ferguson et al. 2014 and Kovács et al. 2003.
- **Project B: open**, but the Russian and Chinese databases could not be searched.
- Kovács et al. 2003 figure (37-93%) **confirmed**. Wikipedia's "-45 °C" and "roots -16 °C" **not confirmed**; the best primary figure is LT50 as low as -40.4 °C (Zhao et al. 2020).
- OpenAlex is nearly blind to Russian and Chinese agronomy: 0 hits for *амурский виноград*; Chinese queries matched Japanese papers.

### Open questions
- **[decision pending]** Whether to configure a free OpenAlex API key to avoid search throttling, or continue with keyless queries.
- **[decision pending]** Project A scope: *V. amurensis*-specific (data risk) vs cold-hardy hybrids as proxies; selection of winter-variability metric.
- **[decision pending]** Project B: how to represent the burial mound, given that ERA5-Land soil layers are natural ground.
- Check whether institutional access to eLIBRARY.ru / CNKI can be arranged to rerun Russian and Chinese queries.
- Read in full (need to obtain PDFs): Zhu et al. 2019 (*Nature Climate Change*), Brown & DeGaetano 2011, Groffman et al. 2001; also Leolini et al. 2018 (abstract truncated).
- Environment note: the `.venv` base interpreter is Python 3.12.7 from the Mambaforge install (the `py -3.12` launcher target).

---

## 2026-09-23: Phase 1 decisions and synthesis

| Decision | Consequence / follow-up |
|---|---|
| **Project A reframed:** the question is now about **winter temperature variability (steady vs fluctuating)**. Use **cold-hardy hybrids as stand-ins**; use *V. amurensis* only if data turn up. | Winter-variability metric to be defined before Phase 4. Stand-in cultivars should be hybrids with measured hardiness data (NYUS.2 / VineColD). Whether they have *amurensis* ancestry needs a pedigree check (VIVC) in Phase 4. |
| Check whether Campos-Arguedas et al. 2026 shared code/data. | **Yes:** github.com/apkovaleski/VitisPhenology (R; NYUS.1 + PhenoFlex; 329 budbreak records from 8 sites, 1955-2023; weather). **No licence file**, so reuse needs permission. Can implement NYUS.1 independently from the published description (Kovaleski et al. 2023). Pipeline uses the Dynamic chill model (chillR). Sites: Lower Franconia, Colmar, Niagara, Lewisburg PA, Vassal, Montreuil-Bellay, Portland NY, Bordeaux. None in Asia or Russia. |
| Drafted inquiry email to the Cornell/USDA group. | Draft at `drafts/email_londo_kovaleski_amurensis_data.md` (git-ignored). Asks for *V. amurensis* LTE data, a licence or permission for VitisPhenology, and hybrid datasets. Note: Kovaleski is now at UW-Madison (OpenAlex metadata). |
| **Project B is now the priority**, pending acquisition of Zhu et al. 2019 PDF. | Mound representation deferred to Phase 4. **Candidate calibration source: Wang Jing et al. 2022** (Ningxia burial trial: +0.2 to +2.7 °C at 20 cm under 60 cm of soil). Already listed in PARAM_SOURCES.md. |
| PDFs go in `literature/` (git-ignored). Direct eLIBRARY/CNKI access unavailable; search CyberLeninka manually. | `.gitignore` updated. |
| Tested `OPENALEX_API_KEY` configuration. | Key was initially set only in a transient terminal session; verified searches continue to work keyless within budget. |

## 2026-09-24: Phase 2: harden the existing code

### Decisions
| Decision | Reason |
|---|---|
| OpenAlex key sent as `Authorization: Bearer` header, not `api_key=` URL parameter. | `requests` puts the full URL into HTTPError messages, so the key would leak into logs and tracebacks. OpenAlex accepts both (docs, 2026-08-19). |
| Opt-in live tests (`VITIGAPS_LIVE=1`): one 5-record OpenAlex query plus the DOI resolver. Both passed 2026-09-23 (keyless). | Aim: test against the live API. Kept out of the default suite because they cost budget and need a network. |
| Season windows defined by **calendar month** (Apr-Oct etc.) instead of day-of-year numbers. Season day-of-year reported on a 365-day scale (Feb 29/30 fold onto Feb 28). | Works for standard, noleap, all_leap and 360_day calendars, and fixes the leap-year off-by-one. **Old vs new on demo data: identical in common years; leap years differ by 1 day (veraison), <=7.3 (GDD), <=13.5 (HI) °C-days.** In 360_day data a window has 210 days instead of 214, which is inherent to that calendar. |
| Southern-hemisphere seasons shifted by exactly 6 months (was +182 days). | Exact Oct 1-Apr 30 window; the old shift gave about Oct 1-May 2. No southern site in the project yet. |
| A cell with more than `tol_missing_days` (2) missing days in a window gets NaN for every index (was 0). | Fixes the sea-cell bias found in Phase 0. The tolerance mirrors the existing season-completeness rule. |
| K vs °C from the CF `units` attribute; if missing, guess from one time step and warn. | The old test (mean of the whole array > 150) forced the full grid into memory and was silent. |
| Handle ERA5 `valid_time`/`latitude`/`longitude`; drop ERA5 extra coordinates; accept a glob or list of files. | Current Copernicus NetCDF layout; CMIP6 ships multi-file. Separate tmax/tmin files: Phase 3. |
| Dask: chunks passed **at open time** and each season-year **computed before the next**. Default chunks {time: 366, lat: 50, lon: 50}. | Measured with `scripts/benchmark_memory.py` (100x100 cells): eager 851 -> 1687 MiB for 10 -> 20 years; chunked 90 -> 94 MiB (flat), identical indices. Chunking alone (without per-year compute) grew 257 -> 493 MiB. |
| netCDF4 1.7.4 "ndarray size changed" notice and the xarray/numpy 2.5 deprecation are filtered in pytest config only. | Traced to netCDF4's abi3 wheel (latest release). Harmless: write/read round-trip tests pass. |
| Real-cell check with ERA5-Land via **Open-Meteo** (no account) rather than the Copernicus CDS. | Same reanalysis; avoids setting up a full CDS account for a single validation cell. Provenance in `data/DATA_SOURCES.md`. |
| xclim installed only in a throwaway scratch environment (667 MB), not in the project. | Independent external check without disturbing pinned versions. |

### Results
- **GDD and Huglin, Ithaca ERA5-Land cell (42.40 N, 76.50 W), 1991-2020: pipeline = plain day-by-day loop = xclim 0.62.0**, max |diff| 0.000000 in all 30 years. Mean GDD 1659.0, mean HI 2018.3 °C-days (`docs/phase2/index_check_ithaca.csv`).
- Tests: 39 pass (+2 live, opt-in). Demo runs; the only change is from the leap-year fix.

### Found along the way
- **xclim 0.62.0 bug:** `huglin_index(method="huglin")` north of 50° uses k = cap_value + 1, so the documented default `cap_value=1.0` gives **k = 2.0 (HI doubled)**. `cap_value=0.06` gives 1.06. My implementation is unaffected. It would matter for anyone computing Minusinsk (53.7 N) with xclim defaults. Deferred reporting upstream until verified.
- Huglin's table stops at 50°, so k above 50° (Minusinsk) is a method choice: my implementation uses 1.06.
- `OPENALEX_API_KEY` was not persistent across terminal sessions; confirmed queries continue to work keyless.

### Deferred / open
- **[decision pending]** Huglin k above 50°: 1.06 (current), 1.0, or the day-length ("jones") method.
- GFV (veraison) model details (base temperature, start date, F* values) are **not yet checked** against Parker et al. They are only used by the Santa Cruz/Tampa ripening module, so the check moves to Phase 4, where the cultivar parameters get sourced.
- Separate per-variable files (CMIP6 tasmax/tasmin, ERA5-Land daily-statistics products), longitude conventions (0-360 vs ±180), and local vs UTC day boundaries: Phase 3.

---

## 2026-09-24: Phase 2 decisions

| Decision | Consequence / follow-up |
|---|---|
| **Huglin k north of 50°: keep 1.06.** Huglin's table stops at 50°, so hold the last tabulated value. | Applies only to Minusinsk (~53.7 N). Recorded in PARAM_SOURCES.md and the `huglin_k` docstring. State it in any write-up that uses Huglin for Minusinsk. |
| xclim: Draft a bug report after checking docs and existing issues. | Draft in `drafts/` (git-ignored) ready to submit upstream. |
| **Daily Tmin/Tmax use local standard time** (fixed UTC offset, no daylight saving) for each region. | The Phase 3 plan must specify how to get this (Copernicus daily-statistics time-zone option vs aggregating hourly data directly) and what each costs in download size. |
| Left email blank for OpenAlex (`mailto` stays blank); set the API key in system environment. | No code change needed; reads `OPENALEX_API_KEY` if present. |
| Sent inquiry email to Kovaleski and Londo. | Awaiting response. |

## 2026-09-24: xclim bug check

- **Genuine and unreported.** In the "huglin" branch of `huglin_day_length_latitude_coefficient`, north of 50° the code sets k = `cap_value + 1`. The function's own docstring, its "interpolated" branch, the `huglin_index` docs, and the intent stated in PR #2207 ("arbitrary value for extreme latitudes (e.g. np.nan, 1.0, 1.08)") all say k = `cap_value`.
- Introduced by PR #2207 (merged 2025-07-29), so **affected releases are 0.58.0-0.62.0 (latest)**. Still present on `main` (`src/xclim/compute/helpers.py`).
- Also affects `biologically_effective_degree_days(method="huglin")`.
- Missed by tests: the helper test uses `cap_value=np.nan` for "huglin" (NaN + 1 = NaN). The `huglin_index` regression values for "huglin" with cap 1.0 were probably produced by the buggy code.
- GitHub search (open and closed issues/PRs for huglin, cap_value, latitude coefficient, day length coefficient, BEDD) found no report.
- Minimal example run as written on 0.62.0. Drafted issue report at `drafts/xclim_issue_huglin_cap_value.md` ready to submit upstream.

## 2026-09-24: Phase 3: data plan (no downloads beyond two small test cut-outs)

Deliverable: `DATA_PLAN.md`. Draft regions: `configs/regions.yaml`. Sizes: `scripts/estimate_data_sizes.py` -> `docs/phase3/size_estimates.csv`.

### Findings
- **Local standard time is available server-side:** CDS `derived-era5-land-daily-statistics` has `time_zone` (UTC-12...+14, whole hours) and `frequency=1_hourly`. It includes t2m, snow depth, SWE and soil temperature levels 1-4.
- CDS request cost (public costing endpoint): daily statistics = days x variables, limit 400; hourly = hours x variables (x2 for NetCDF), limit 12,000. The bounding box doesn't affect cost.
- ERA5-Land has no max/min temperature variables: daily extremes come from 24 hourly values under either route.
- Sizes (6 draft boxes, 1950-2025): daily route **0.74 GB** / 2,280 requests; hourly **7.1 GB** GRIB / **14.1 GB** NetCDF.
- NEX-GDDP-CMIP6 v2.0: 31 of 35 models complete (hist + SSP2-4.5 + SSP5-8.5, tasmax + tasmin). Calendars vary by model (proleptic_gregorian / 365_day / 360_day). Lon 0-360. BCSD to GMFD. NASA NCSS subsetting tested (72 kB/yr/box).
- ISIMIP3b: 12 models (SSP2-4.5 only in the secondary tier); 0.5° (Santa Cruz = 1 cell); proleptic_gregorian; includes prsn; CC0 with credit/co-authorship terms. `cutout_bbox` tested (31 s); ~2 kB/day of storage overhead.
- **No bias-adjusted product has snow depth or soil temperature.** Raw CMIP6 daily: snd 1 model; snw 19-20; tsl 8. Exactly 5 models have both snw and tsl in both SSPs (AWI-ESM-1-REcoM, HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL). (Correction: initial count was four; AWI-ESM-1-REcoM was initially overlooked.)
- Future products are probably on UTC days (references GMFD/W5E5; **not yet confirmed**), unlike the local-standard-time historical data.

### Open decisions
- Finalize region boxes (the Minusinsk box is a first iteration).
- ERA5-Land route: daily statistics (recommended) vs hourly; whether to add soil daily minima and level 3.
- Future product: pilot NEX vs ISIMIP on Finger Lakes 1985-2014 (recommended); model set (suggested: GFDL-ESM4, IPSL-CM6A-LR, MPI-ESM1-2-HR, MRI-ESM2-0, UKESM1-0-LL).
- **Project B future snow/soil method (B1-B4):** select preferred method.
- Day-definition mismatch handling: (i) accept or (ii) re-adjust futures to local-time ERA5-Land. To be decided after confirming the references' day definition.
- Set up CDS account, accept licence, and configure API token.

## 2026-09-25: Copernicus CDS access set up

| Action | Detail |
|---|---|
| Created CDS account and configured API token. | Token obtained from cds.climate.copernicus.eu/how-to-api and saved to `%USERPROFILE%\.cdsapirc` (outside the repo; never committed). |
| Accepted ERA5-Land data licence. | Accepted CC-BY licence on `derived-era5-land-daily-statistics` and `reanalysis-era5-land` pages. Account accepted licences via API: `cc-by` (rev 1), `terms-of-use-cds` (rev 11), `data-protection-privacy-statement` (rev 24). |
| Installed `cdsapi` 0.7.7 (+ `ecmwf-datastores-client` 0.5.3). Pinned in requirements. | Authentication check: OK. Note: `ecmwf-datastores-client` alone looks for `~/.ecmwfdatastoresrc`; using `cdsapi` / passing url+key explicitly avoids needing a second token file. |
| One test request (t2m daily max, Jan 2001, Finger Lakes box, `utc-05:00`) | **188 s** (mostly queue), **35.6 kB**, 176 cells as predicted, K, `valid_time`/`latitude`/`longitude` + `number`. Mean Tmax -0.85 °C. Deleted after inspection. |

### Consequence for the plan
- At ~3 min per request, option A's 2,280 requests would take ~5 days run one after another, so downloads must run in parallel. The CDS per-user concurrency limit is still to be measured in the pilot.
- To verify during the pilot: that `time_zone` really shifts the day window (compare `utc-05:00` vs `utc+00:00` for the same month, and against daily max/min computed from hourly data).

---

## 2026-09-26: Phase 3 decisions, route measurements, and pilot started

### Decisions and action plan
1. Before parallelising, check larger requests and per-user concurrency limit; choose the plan with the least total queue time.
2. Region boxes approved, except Minusinsk: inspect topographic map (Minusinsk and Abakan marked) first.
3. Add daily minimum soil temperature and the 28-100 cm layer.
4. Run the NEX vs ISIMIP pilot. Propose a broad NEX ensemble for Project A and the five snow/soil models for Project B.
5. Adopt B3 with B1 as a cross-check, documenting where B3's future snow comes from and how its bias is handled.
6. Quantify UTC vs local days on historical ERA5-Land (run both ways) instead of assuming.
7. Add ERA5-Land (CC-BY) attribution to the README.
Then start the Finger Lakes pilot.

### Item 1: what the measurements showed
- **Daily-statistics product:** 1 variable x 1 statistic x 1 year per request is the maximum. The server states "Multiple daily statistic values in a single request is not supported"; `year` is single-valued; two years cost 730 > 400. With the added soil statistics: 9 combos -> **4,104 requests**.
- **Concurrency:** 6 requests submitted together (4 daily-stats, 2 hourly) -> only **1 ran**; the rest stayed "accepted". The live dashboard also showed 526 running requests for 566 running users. **But a time-series job started while a daily-stats job was running**, so the limit looks per product/queue, not per user overall.
- **Speed:** one daily-stats request (1 year x 1 variable, Finger Lakes) was still running after **>20 min**. -> Daily route ≈ weeks. **Rejected.**
- **New route: `reanalysis-era5-land-timeseries`**, the hourly record for a box and date range. Cost = variables x grid points (limit 500) and does not depend on dates.
  - `date` is **required** even though the process description omits it (without it: `MultiAdaptorNoDataError`).
  - **Boxes larger than 1° x 1° fail** (1.0x1.2 and 1.1x1.0 fail; 1.0x1.0 works; also with 2 variables; 0.5x0.5 with 5 variables works), although the costing endpoint accepts them.
  - Boxes are half-open (N and W edges excluded).
  - Output: a zip holding one NetCDF, gridded (`valid_time`, `latitude`, `longitude`), float32, 4.35 B/value.
  - One-month test requests returned in 2-48 s.
  - -> Tile each region into <=1°x1° tiles: **15 requests for all 6 regions** with all 5 variables. Local-standard-time daily stats (min/mean/max; frost durations) are computed directly from the hourly series.
- Four queued test jobs (and later a fifth) were cancelled once no longer needed; no data lost.

### Item 2
Generated map `docs/maps/minusinsk_box.png` (ETOPO1 via NOAA ERDDAP; `scripts/map_region_box.py`). Box: 82% below 500 m, 0% >= 1000 m (median 390 m); west strip 90.5-90.8°E median 505 m; lowland continues north of 54.5°N (62% < 500 m). Evaluating elevation threshold.

### Items 4-6
Written into DATA_PLAN.md sections 3b, 4b and 5b.
- **Item 6 result (one cell per region, 1985-2014, hourly ERA5-Land via Open-Meteo):**
  - GDD/HI <= 4%; absolute winter minimum 0; last spring frost <= 1 day.
  - **DJF day-to-day SD of Tmin 7-13%**, and **Minusinsk nights <= -20 °C 8%** (-3.9 of 46.9).
  - Quantile-mapping bias adjustment does not fix day-to-day sequencing. Requires explicit day-definition choice for variability metrics.
- References used in 4b, all checked via Crossref and resolving: Cannon et al. 2015 (QDM); Vrac et al. 2016 (SSR); Muñoz-Sabater et al. 2021 (ERA5-Land).

### Item 7
README "Data attribution" section. Wording copied from the CDS "Citation and attribution" boxes; DOIs 10.24381/cds.e9c9c792 and 10.24381/cds.e2161bac resolve.

### Pilot (running)
- NEX and ISIMIP: 5 models, 1985-2014, tasmax/tasmin, Finger Lakes (`configs/pilot_finger_lakes.yaml`, `scripts/fetch_pilot.py`). NEX ~6 s per file; ISIMIP ~32 s per decadal cut-out.
- ERA5-Land: time-series route, 2 m temperature, full record, 2 tiles (`scripts/fetch_era5land_ts.py`).

### Pilot results (2026-09-26, later the same day)
- **Time-series route works:** Finger Lakes t2m, full record 1950-01-02 to 2026-09-21, 2 tiles in **214 s**, 414 MB.
- **CDS time_zone option confirmed:** its 1985 daily maxima (`utc-05:00`) = aggregation of hourly data shifted -5 h, all 365 days x 150 cells (max |diff| 0.0001 K). The time-series route reproduces the daily product exactly.
- **UTC vs local at box level (150 cells):** same picture as one cell; sign consistent in every cell.
- **NEX vs ISIMIP (5 models, DJF 1986-2014):** ISIMIP3b day-to-day SD of Tmin 4.54-5.04 °C vs ERA5-Land 4.43 (local) / 4.78 (UTC). NEX 5.22-5.78 (+15-25%), and its coldest nights are 1-4 °C too cold. -> Identified ISIMIP3b as the candidate primary Project A ensemble; NEX for change signals only. Test Minusinsk before finalising.
- **Bugs found and fixed:**
  - NEX requests with an explicit 31 Dec end date fail for 360_day models (UKESM1-0-LL: HTTP 400) -> use `temporal=all`.
  - Warm-spell run-length bug in the first version of the pilot script -> metrics moved to the tested module `vitigaps/winter.py`.
- Total downloaded 2026-09-26: ~0.65 GB (ERA5-Land 414 MB, ISIMIP 179 MB, NEX 21 MB, Open-Meteo 36 MB, small tests).

---

## 2026-09-26 (later): Decisions on the Phase 3 checkpoint, and what followed

### Methodological decisions
1. **Minusinsk: keep the box, exclude cells above 500 m in analysis.** Implemented as `max_elevation_m: 500` in configs/regions.yaml. Elevation = ETOPO1 mean over each grid cell (consistent terrain source for all products; `vitigaps.masks`). Keeps 84% of ERA5-Land, 90% of NEX, 87% of ISIMIP cells. (Downloaded ERA5-Land's own geopotential for a cross-check.)
2. **Full ERA5-Land download (~15 GB, all variables, all regions) initiated.** Running: Minusinsk done (6 tiles, 21 min), Primorsky done (4 tiles, 29 min), then Finger Lakes (4 remaining variables), Mountain Grove, Tampa, Santa Cruz.
3. **Ensemble decision paused** until (a) the pilot is repeated for Minusinsk, (b) GHCN-Daily stations are added as an independent reference, and NEX/ISIMIP day definitions are confirmed.
4. Day definition plan: local days for historical analysis; UTC only for model-vs-ERA5 comparisons; futures as each model's change relative to its own historical run.
5. **Adopted B3 with degree-day cross-check.** Formulated screening rule based on published practice.
6. **Drafted PREREGISTRATION.md.**

### Findings
- **Day definitions of the future products:**
  - Raw CMIP6 daily files use 00-24 UTC model days (MPI-ESM1-2-HR `time_bnds` 0.0-1.0 day; units "days since 1850-1-1 00:00:00", no time zone -> UTC by CF default). NEX and ISIMIP take their day-to-day sequence from these.
  - **W5E5 (ISIMIP3b's reference) is on UTC days**, tested empirically: its day-to-day changes best match ERA5-Land hours aggregated at offset 0 (Tmax r = 0.951 vs 0.888 on local days; Tmin peaks at -2 h, flatter). Documentation (ISIMIP page; C3S W5E5 product guide) says "daily max/min of hourly WFDE5" but gives no day boundary.
  - **GMFD (NEX's reference):** day definition undocumented. The NEX tech note confirms GMFD 0.25° daily Tmax/Tmin 1960-2014 as reference, with BCSD quantile mapping (day of year ±15). An empirical test needs one year of GMFD Tmax+Tmin ≈ 1.8 GB (HDF5; no subsetting); decided to download and test.
- **NEX licence is CC0** since Sept 2022 (NASA tech note), not CC-BY-SA as file metadata suggests. DATA_PLAN and DATA_SOURCES corrected.
- **Day-definition cancellation, checked (Finger Lakes box, ERA5-Land):** the local-UTC difference changed by only 0.02-0.14 between 1951-1987 and 1988-2025 (|z| < 1.6) for every metric. This supports the within-model delta approach.
  - **Disclosure:** the same script printed the actual 1951-87 -> 1988-2025 change in the metrics for the Finger Lakes (WVI -0.49 °C; mean Tmin +1.66 °C; DJF warm days +5.1). This is the H-A2 outcome for that region, seen before registration. Disclosed in PREREGISTRATION section 0.
- **GHCN-Daily (11 usable stations; Vladivostok dropped because its nearest ERA5-Land cell is sea):**
  - **Observation windows detected empirically** (`vitigaps.stations`). They agree with NOAA HOMR where available: Finger Lakes COOP readings at 06-08 local; Elmira NWS on calendar days; Minusinsk, Abakan, Timiryazevskij and Pogranichnyj at ~18 local; Idrinskoe and Ermakovskoe on calendar days; Suifenhe at ~20-21 (UTC+10).
  - **ERA5-Land vs stations on the station's own window:**
    - Finger Lakes: ERA5-Land is damped (DJF day-to-day SD of Tmin 8-18% lower; coldest night 0.9-2.5 °C warmer).
    - Minusinsk: strongly damped and warm (SD -22 to -39%; mean Tmin +2.2 to +3.4 °C; coldest night up to +5.3 °C).
    - Primorsky valley station (Timiryazevskij): +2.9 °C mean Tmin, damped. Upland stations: close.
  - **NEX/ISIMIP vs stations on UTC days:** neither is uniformly better. NEX tends to match or exceed station day-to-day variability and is too cold on the coldest nights (Minusinsk by 6-9 °C). ISIMIP tends to damp day-to-day variability (it inherits ERA5 via W5E5) and is closer on extremes. At the Ussuriysk valley station **both are 7-8 °C too warm** in mean Tmin (NEX +7.0, ISIMIP +7.7) (the coarse grids miss the valley cold pool).
- **Minusinsk pilot (500 m mask, box level):** vs ERA5-Land (UTC), ISIMIP is ~3 °C colder in mean Tmin with +9 to +23% day-to-day SD; NEX is ~3.5 °C colder with +42 to +63% and coldest nights 7-13 °C colder. **The "DJF days with Tmax > 5 °C" metric is ~0 in Minusinsk: a region-appropriate threshold is needed.**

### Implications
- ERA5-Land is not a neutral reference in basins and valleys, where vineyards are. This matters for **Project B too**: ERA5-Land root-zone temperatures may be too mild there. Russian station soil-temperature records would be the right check (Phase 5).
- Consequence for the ensemble decision: futures as within-model changes reduce dependence on level biases. The choice then hinges on how credibly each product represents **changes** in variability; see the report.

### Full ERA5-Land download complete (2026-09-26, 11:54)
All six regions, 5 variables, 1950-01-02 to 2026-09-21: 17 tile zips, 15.86 GB zipped, in line with the
15.6 GB estimate in DATA_PLAN.md (measured 4.05 B/value; sea cells are stored as missing values and still
take space). *Correction:* commit e949d88 first recorded 17.86 GB and gave a reason for an overshoot; that
was an addition error, and there was no overshoot. Integrity check: all zips pass `testzip`; every member covers 672,528 hours; no
cell has partial gaps. Always-missing cells are sea, the same in every variable (Primorsky 104 of 400,
Tampa 27 of 100, Santa Cruz 7 of 36), and are dropped by ERA5-Land's own land mask. Sizes in
`data/DATA_SOURCES.md`.

## 2026-09-26 (evening): Decisions on the second Phase 3 checkpoint

### Decisions and methodology
1. Run the GMFD day-definition test (~1.8 GB). **Done; result below.**
2. Ensemble: **both products; conclusions must hold in both.** Defined precise criteria for "hold".
3. Warm spells: **primary = false-spring events from the bud cold-hardiness model** (deacclimation, then frost
   below predicted hardiness); **secondary = thaw days (Tmax > 0 °C)**; local high-percentile threshold =
   sensitivity only.
4. ERA5-Land bias: **report ERA5-Land and station results side by side, no adjustment.** Stations anchor
   site-level claims; ERA5-Land used for maps with the bias flagged. Check Russian station soil temperatures
   (RIHMI-WDC) for Phase 5.
5. H-A2: **keep the original direction.** Finger Lakes historical = disclosed and non-confirmatory. Confirmatory
   tests only on unseen data (other regions, future runs). **False-spring frequency = primary Project A
   outcome; variability secondary.** Add the literature on warming and mid-latitude winter variance to the
   preregistration background.
6. Document each open item: plain-language explanation, recommended value with basis, and what changes otherwise.

### GMFD day definition (item 1)
- Downloaded GMFD v3 daily tmax/tmin for 2000 (1.79 GB; DATA_SOURCES). New `vitigaps.daydef.offset_scores`
  (tested on synthetic data with known day boundaries) and `scripts/reference_day_definition.py`, which
  also re-runs the W5E5 test so both are reproducible from the repo (the first W5E5 test was an ad-hoc
  one-cell run; its CSV is replaced by the script's output: same conclusion, Tmax r 0.949 UTC vs 0.885 local).
- **GMFD is on UTC days:** best offset within 2 h of UTC in 138 of 212 cell x variable cases, within 2 h of
  local time in none. So NEX, ISIMIP and the raw models all use UTC days, and the delta approach
  (futures as each model's change against its own historical run) is consistent across products.

### Items 2-6 (same evening)
- **"Hold" (item 2):** adopted IPCC AR6 Approach C per product (Gutiérrez et al. 2021, Atlas, Cross-Chapter
  Box Atlas.1; chapter text read): a model's change is significant if |Δ| > √(2/30)·1.645·σ; robust if >= 66% of
  models are significant and >= 80% agree on sign. A conclusion holds if both NEX and ISIMIP are robust in the
  same direction and both medians >= SESOI. AR6 explicitly rejects the 66% sign-agreement rule originally drafted;
  replaced.
- **Warm spells (item 3):** `winter_metrics` gains `thaw_days` (Tmax > 0 °C), with a test. Historical pilots
  and station comparisons re-run to add it; all previous values reproduced exactly (max difference 0.0).
- **Soil temperature (item 4):** RIHMI-WDC "soil temperature at depths up to 320 cm" (daily, 1963-2024,
  version 3) is open but served through AISORI, which requires an account. Under
  snow >= 15 cm, readings are **once a day near 14:00 local**, not daily minima. The same station data are in
  the Tran et al. 2024 compilation (Figshare, CC BY 4.0, 240 MB, to 2021) with observed (flag 1) vs
  ERA5-Land-based reconstructions (flag 2) separated; only flag 1 may be used. All 7 of the Russian GHCN stations
  in the study have 0.2/0.4/0.8 m records, plus 21 more stations around Minusinsk and 8 in Primorye.
- **Variance literature (item 5), all opened (abstracts or publisher text) and DOIs verified:** Karl et al.
  1995; Screen 2014; Schneider et al. 2015; Holmes et al. 2016; Dai & Deng 2021; Tamarin-Brodsky et al. 2020;
  Cohen et al. 2014; Blackport & Screen 2020; Zohner et al. 2020; Chamberlain et al. 2019. The weight of
  evidence is for **decreasing** winter variability with warming, the opposite of H-A2's registered direction.
  Added as PREREGISTRATION section 1b.
- **NYUS.1 full text:** obtained abstract (ScienceDirect CAPTCHA blocked immediate web access); confirmed
  parameters are published for Concord, Cabernet Sauvignon and Riesling only. Added PDF to `literature/`.
- **PREREGISTRATION.md revision 2** and `docs/prereg_PI_items.md` (explanations and recommendations for each
  open item). Key methodological updates: AR6 robustness rule; screening envelope without the products' own references
  (circular) but with station-corrected ERA5-Land; 95% widening for a difference of means; logistic H-A1 with region x
  season clustering; H-A2b (future WVI); QDM vs direct route for false springs; uncovered vines in Project A.
- **Screening preview** (`scripts/screening_preview.py`; historical pilot only; Finger Lakes and Minusinsk,
  Primorsky left out until model grids are land-masked). Without the station-corrected reference, every
  model in both products fails in Minusinsk (ERA5-Land ~2.7 °C too warm there; the products are closer to the
  stations). With the recommended rule (1.96·√2·σ/√30, station-corrected reference, >= 2 of 4), 0 of 5 are
  excluded in the Finger Lakes (both products) and Minusinsk ISIMIP, but **4 of 5 NEX models in Minusinsk**:
  coldest nights -44.5 to -46.8 °C vs -36.1 station-corrected, and WVI just above the envelope. That bias is
  shared across NEX (likely inherited from GMFD through BCSD), so it is a product limitation rather than a
  model defect. Adopted after the preview (disclosed in PREREGISTRATION section 0): a shared-bias clause
  (a metric failing for >= 80% of a product's models is reported, not used to exclude models) and a minimum
  of 5 models per product and region.

## 2026-09-27: Decisions on preregistration revision 2, and what followed

### Methodological decisions
1. "Hold": keep AR6 thresholds; pre-register tiers (a) robust in both products + SESOI = supported, (b) robust in
   one product, (c) no robust change; designated primary scenario and period as SSP2-4.5, 2071-2100. Others
   secondary (direction consistency only).
2. SESOIs approved. 3. Screening approved (shared-bias clause, minimum of 5, disclosure); flag NEX Minusinsk as
   unreliable in the direct route. 4. **Station-correction decision: station-corrected values primary wherever
   a station anchors a site; raw ERA5-Land for maps only, bias flagged.** 5. Day definitions approved (QDM
   primary, direct run sensitivity). 6. H-A2a/H-A2b approved. 7. H-A1 logistic model approved.
8. Root zone: 7-28 cm, -5.8 °C, no burial primary; sensitivity 28-100 cm, sourced hardier root thresholds,
   Chinese-trial burial offset. 9. Project A: uncovered everywhere, labelled "potential if uncovered";
   Minusinsk also counts frost after the usual uncovering date (to be sourced). 10. Add GHCN stations for
   Mountain Grove, Tampa, Santa Cruz. 11. Download the Tran et al. 2024 compilation (observed only).
12. Check Ferguson et al. 2014 for cold-hardy hybrid parameters. 13. Author: Patrick Choi, University of South Florida.
- Obtained NYUS.1 full text PDF for `literature/`.

### Done
- **Primary scenario and period selected: SSP2-4.5, 2071-2100** (plausibility per Hausfather & Peters 2020 and
  IPCC 2021 SPM Box SPM.1; detectability: a model's FSF change must exceed γ ≈ 0.13-0.17 under the AR6 rule;
  validity of hardiness models).
- **Ferguson et al. 2014 (full text, Table 4 image read):** 21 *vinifera* + Concord + Sunbelt; **no
  interspecific hybrids.** Concord, Sunbelt and Riesling parameters, green-tissue hardiness (-2.5 / -1.2 °C) and
  budbreak thresholds (-6.4 / -2.2 °C) recorded in PARAM_SOURCES (unverified).
- **Hardier root thresholds:** only secondary citations found, in Gale & Moyer 2017's introduction: *V. riparia*
  -11.4 °C and *V. amurensis* -15.5 °C (Guo et al. 1987; the paper also attributes -15.5 °C to Okamoto et al. 2000),
  Concord about -5 °C. Recorded as unverified.
- **Minusinsk uncovering:** only an amateur-practice source (Khakassia National Library 2012 collection,
  Dobrodomov, p. 39): cover removed "approximately in April", light cover kept until frost danger passes. No
  research source found. Proposed analysis date 15 April (1 and 30 April sensitivity).
- **Stations:** 12 added (4 per new region). `station_compare.py` now uses the nearest *land* cell (new
  `nearest_land_cell`, tested), which recovers Vladivostok; model comparison skipped where no pilot exists.
  Other Primorsky values unchanged (max difference 0.0). **Anchor rule** (`anchor_eligible`, tested): detected
  reading hour within 2 h of HOMR, or stable within 2 h if no HOMR time. 19 of 24 qualify; Mountain Grove 2
  (Mountain Grove 2 N, Wasola 5N), Santa Cruz Mountains 1 (Ben Lomond #4). Houston, W Plains, Santa Cruz,
  San Jose and Moffett fail.
- **Soil temperatures:** Tg.7z downloaded (239.6 MB); py7zr 1.1.3 added (lock file updated). New
  `vitigaps.soil` (tested) keeps flag 1 only. 25 stations near Minusinsk (17) and Primorsky (8) extracted.
  None near the US regions (a gap for Project B validation there).
- **PREREGISTRATION.md revision 3**, including the station-correction method (monthly empirical quantile
  mapping on matched windows, 1985-2014, applied to local-day ERA5-Land 1950-2025).

### NYUS.1 full text (2026-09-28)
- Obtained Kovaleski et al. 2023 in `literature/` (git-ignored), open access (CC BY-NC-ND 4.0). Parameters for
  Concord, Cabernet Sauvignon and Riesling (Table 2) and fixed values recorded in PARAM_SOURCES (unverified).
- **Two consequences for Phase 4:** (1) NYUS.1 needs chill portions from **hourly** temperature, but the
  station-corrected and future series are daily, so the amendment must fix how hourly values are obtained;
  (2) NYUS.1 **does not predict budbreak**, so the budbreak rule must come from elsewhere (candidates: Ferguson
  2014 thresholds; NYUS.1 + PhenoFlex as in Campos-Arguedas et al. 2026).
- **Hybrid parameters found:** NYUS.1 cites North, Workmaster & Atucha 2021 (AJEV 72:318-327, open full text),
  which refits WAUS.2 for five cold-climate interspecific hybrids (Brianna, Frontenac, La Crescent, Marquette,
  Petite Pearl; Table 5). Caveat: their H_c,min is the least-hardy observed LT50 (-9 to -11.4 °C), so the refit
  cannot represent late deacclimation. Added to the preregistration as a secondary hybrid group with Concord
  primary.

## 2026-09-28: Final preregistration (revision 4)

### Confirmed decisions
1. Primary SSP2-4.5, 2071-2100 confirmed. 2. Station-correction method confirmed; limitations state that it
does not restore sequencing, so false-spring counts are likely biased low. 3. Anchor rule confirmed.
4. Minusinsk: 15 April primary (1 and 30 April sensitivity), plus a pre-registered condition-based uncovering
date. 5. Stand-ins: Concord primary, five hybrids fixed secondary; explicit primary comparison Concord vs Cabernet
Sauvignon and Riesling within NYUS.1. 6. Pre-registered check of hourly temperatures rebuilt from daily min/max.
7. Author: Patrick Choi, University of South Florida.

### Done
- **Condition-based uncovering (proposal in the prereg):** first day from 1 March completing 3 consecutive days
  with daily mean air temperature > 0 °C, evaluated without look-ahead; 31 May if never met. Basis: Chinese grower
  guidance ties uncovering to soil warming (Ningxia 2024; CMA 2014). The 3-day run is the agrometeorological
  "three-day continuous" stable-passage criterion (Song & Xie 2022, citing Wang 1982), with its look-ahead
  clause dropped, because growers cannot see later weather and later relapses are the frosts being counted. Air
  rather than soil, because soil and snow are not in the future products. A historical check against a
  soil-based date (0-7 cm daily minimum > 0 °C, snow < 1 cm) is pre-registered.
- **H-A4 added** (Concord vs Cabernet Sauvignon and Riesling within NYUS.1): larger WVI effect (historical) and
  larger projected false-spring increase (future) for Concord; direction from Ferguson 2014 and NYUS.1 p. 5.
  NYUS.1 stated as the primary model; WAUS.2 for the hybrids. "Midwinter kill" added as a descriptive outcome,
  since uncovered *vinifera* would die in midwinter in the steady-cold regions.
- **Section 5b (hourly temperatures):** rescaled actual ERA5-Land hourly traces for the station-corrected and QDM
  series; chillR-style idealized curve for the direct route. Pre-registered rebuild check with criteria:
  hardiness RMSE <= 1.0 °C and false-spring difference <= 0.05.
- **Section 10 (known limitations)** added, noting that the low bias is *not* conservative for refutation by
  equivalence.
- All open decision items resolved; 32 DOIs resolve.

## 2026-09-28 (later): Revisions before registration; preregistration revision 5

Decisions and what was implemented:
1. **Firewall** (sections 3 and 11): no false-spring outcome, including midwinter kill, on study-region weather
   until the Phase 4 amendment is registered; validation only against observed phenology or hardiness data,
   reporting only error metrics. Consequences written in:
   - The hourly-rebuild check (5b) is split. Stage 1 (hourly temperature and chill errors) may run any time.
     Stage 2 (hardiness and false-spring differences) runs only after the amendment.
   - A safeguard is added to the day-definition stationarity check (section 5): for the other regions it
     outputs only local-minus-UTC differences, never period means or changes of metrics. This prevents a repeat
     of the Finger Lakes incident, which would compromise H-A2a in Mountain Grove.
   - The note says use of the Campos-Arguedas (VitisPhenology) and NYUS.1 data needs their licence or the
     owners' permission; VitisPhenology has no licence file (Phase 1 finding).
2. **Midwinter kill** a priori rule: spring-phase exposure, not survival; reported alongside; no seasons dropped.
3. **Scope:** H-A1 and H-A4a restricted to the four cold regions; Tampa and Santa Cruz descriptive only in
   Project A; Pierce's disease, chill as an outcome, and heat/drought out of scope.
4. **WVI 1 Nov-30 Apr** sensitivity for H-A1 and H-A2.
5. **H-A2a raw-GHCN sensitivity:** WMO 5/3 rule per month and >= 80% of winters (WMO-No. 1203, 2017, sections
   4.4.1-4.4.2; PDF opened). Availability counted from the presence of QC-passed TMIN only, with no values used:
   Mountain Grove 2 N 74/75 winters (DJF) and 71/75 (Nov-Apr); Wasola 5N 54/75 and 49/75, so it does not qualify.
- H-A1 now uses **region fixed effects** instead of a random intercept.

## 2026-09-28 (registration): Registered version

- Verified all calculations through automated test suites and independent checks; reviewed all methodological
  decisions throughout the document. Status line set to "Registered version, 2026-09-28".
- Ready to register this commit on OSF and push the repository to a private GitHub repository. **Phase 4 does not
  start until OSF registration submission is confirmed.**

## 2026-09-29: Project renamed: viti-gaps -> coldvine

- Renamed project before the OSF registration was submitted. Everything renamed: GitHub repository, local
  folder, documentation, and the Python package (`src/vitigaps` -> `src/coldvine`, via `git mv`, so file history
  is kept; the environment variable `VITIGAPS_LIVE` -> `COLDVINE_LIVE`).
- History is **not** rewritten. Commits up to dee3e33 keep the old name, and so do earlier entries in this log.
  PREREGISTRATION.md now says "coldvine (git; named viti-gaps before 2026-09-29)".
- The tag `prereg-osf-2026-09-28` (on dee3e33, which was never submitted) is replaced by `prereg-osf` on the new
  registered commit.
- The git-ignored download manifests (`data/raw/*/manifest.csv`) record absolute paths under the old folder name
  at download time. They are historical provenance; no code reads them back, and paths relative to the
  repository are unchanged.
- Tests: 64 passed, 2 skipped after the rename; all 12 modules import as `coldvine.*`.

## 2026-09-30: Phase 4 started under the firewall

### Context
- OSF registration submitted and pending approval (auto-approves within 48 h); the link follows once approved.
- The repository history was rewritten by the PI on 2026-09-30 (the pre-rewrite history is kept on the branch
  `backup-full-history-20260930`). Commit hashes quoted in earlier entries refer to the pre-rewrite history. On
  `main`, the tag `prereg-osf` points to c4a12cf, whose PREREGISTRATION.md has SHA-256 7b6e8242...c338106.

### Permissions (as reported by the PI; letters to be saved under docs/permissions/)
1. **A. Kovaleski:** use of the VitisPhenology code and budbreak data with citation; a Zenodo DOI for the dataset
   will be created and cited once it exists. *V. amurensis* hardiness and deacclimation data: Kovaleski, Reisch &
   Londo 2018, AoB PLANTS 10:ply066 (doi:10.1093/aobpla/ply066); more species data: Londo & Kovaleski 2017,
   AJEV 68:203-212 (doi:10.5344/ajev.2016.16090).
2. **J. Londo:** use of all Cornell data, compiled in the NYUS.2 repository (MIT licence; cite Wang et al. 2023,
   doi:10.1093/hr/uhad286). NYUS.2.3 releases a standardized LT50 table with a source for each row.

### Tasks a-d (inventory; nothing fitted)
- **(a) NYUS.2.3 LT50 table:** 21,743 rows, 69 cultivars, about 30 sites, seasons 2006-2026; sources: NYUS.2.2
  compilation 12,035, CCOVI VineAlert 7,978, BCWGC 1,076, collaborative 2025-26 654. Study cultivars: Concord 414
  (Geneva 314, other US 100; no Canadian rows), Cabernet Sauvignon 1,225, Riesling 1,884, Marquette 1,104,
  Frontenac 600, Petite Pearl 318, La Crescent 131, Brianna 46 (Madison only). **No V. amurensis rows.** VIVC pedigree
  check of all 69 cultivars (68 found; NY06 not in VIVC): *V. amurensis* ancestry only in **Fleurtai and Soreli**
  (19 rows each), about five generations back through Kozma 20-3 (docs/phase4/cultivar_pedigrees.csv).
- **(b) Overlap with NYUS.1:** almost all NYUS.1 per-date means reappear in NYUS.2.3 at Geneva (calibration: Concord
  135/137, Cabernet Sauvignon 112/115, Riesling 182/209; validation: 90/113, 67/69, 109/109), so Geneva rows up to
  2021 cannot validate NYUS.1. Independent sets proposed (docs/phase4/lt50_validation_sets.csv): Canadian
  monitoring (Cabernet Sauvignon 715, Riesling 1,256 rows), Geneva seasons 2022-2026 as a temporal hold-out
  (Concord 88, Cabernet Sauvignon 107, Riesling 107), other US sites (Concord 100); for the WAUS.2 hybrid refit,
  Quebec (Marquette 554, Frontenac 528, Petite Pearl 272) and La Crescent at Geneva (85); none for Brianna.
- **(c) V. amurensis literature:** AoB PLANTS 2018 (full text via PMC, open access): lab deacclimation rates of three
  USDA clones (PI 588632, 588635, 588641) at up to nine chill levels, 2014-2017; noisiest data set (19.5% outliers
  removed; Psi pseudo-R2 0.79). The supplementary tables (Word file) could not be downloaded automatically. Londo &
  Kovaleski 2017 (abstract only; full text paywalled): field LTE over three winters for 33 genotypes incl. one wild
  Asian species. Neither duplicates NYUS.2.3 (the table has no wild-species rows).
- **(d)** Proposals in docs/phase4/AMENDMENT_1_DRAFT.md.

### Phase 4 build
- New modules, each with tests: `coldvine.chill` (Dynamic model, transcribed from chillR 0.77), `coldvine.hourly`
  (chillR's hourly rebuild; rescaling of real hourly traces), `coldvine.hardiness` (NYUS.1, WAUS.2),
  `coldvine.falsespring` (event and midwinter-kill counting), `coldvine.firewall` (code guard, configs/firewall.yaml),
  `coldvine.lt50`, `coldvine.vivc`. Tests: 86 passed, 2 skipped.
- **Check against the source paper:** with published parameters, the implementation reproduces every error metric
  of Kovaleski et al. 2023 to two decimals for all three cultivars: NYUS.1 RMSE_cal 2.09/1.47/1.61, RMSE_val
  2.72/2.27/2.12, bias 1.28/-1.04/-1.46, r 0.92/0.92/0.95, n 113/69/109; WAUS.2 RMSE 4.14/3.63/2.24, bias 3.12/3.03/1.54,
  r 0.88/0.92/0.94 (Concord/Cabernet Sauvignon/Riesling). Error metrics only (Geneva is in the Finger Lakes box).
- The NYUS.1 authors' per-cultivar files apply WAUS.2's theta inconsistently (Concord and Riesling files: exponents 1
  and 7; Figures.Rmd and the Cabernet Sauvignon file: theta on both terms). The published WAUS.2 metrics match the
  Figures.Rmd form, which is the one implemented.
- **Hourly check, stage 1** (1985-2014, 19 anchor cells and six region means; docs/phase4/hourly_check_stage1*.csv):
  hourly RMSE of the chillR rebuild 1.7-2.3 degC in the four cold regions (Tampa 1.3-1.4; Santa Cruz 0.8-0.9), bias
  within +/-0.3 degC; chill portions at 31 May within about 1% (median) in the cold regions (range -6% to +5%), Santa
  Cruz -3.5 to -4.4% (median), Tampa +/-20% of a small total; mid-season cumulative differences up to 12 portions.
  Stage 2 (hardiness and false-spring differences) waits for the amendment.
- **Firewall compliance:** no false-spring outcome or midwinter kill was computed on study-region weather. Model runs
  on weather were limited to the NYUS.1 source check (seasons with observations, error metrics only).

## 2026-09-30 (later): PI decisions on the Phase 4 report; amendment 1 completed

### OSF record
- The PI submitted commit **c4a12cf** to OSF, PREREGISTRATION.md SHA-256 7b6e8242...c338106 (checked:
  `git show c4a12cf:PREREGISTRATION.md | sha256sum`). The tag `prereg-osf` already pointed to c4a12cf, locally and on
  GitHub, so it was not moved. **It is never to be moved.** If the registration is rejected and resubmitted, the PI
  will name the new commit.
- The message of c4a12cf mentions dee3e33, a pre-rewrite commit that is no longer on any branch.

### Decisions
1. Post-budbreak frost window: to the end of the season (31 July).
2. Hybrids: dormant-bud false springs only; the amendment states that hybrid outcomes are not directly comparable
   with Concord's. This changes the registered stand-in rule ("budbreak and green-tissue rule"), so the amendment
   says so explicitly (section 5).
3. Minusinsk buried buds: air temperature primary. Sensitivity: soil temperature under the cover, with a range of
   covering dates (check the Khakassia guide for a covering date; otherwise a sourced range).
4. Validation weather download approved.
5. Push the Phase 4 commits to GitHub.
6. NYUS.2 citation: Wang et al. 2024 (*Hortic Res* 11, online December 2023). (The permission entry above quotes
   the letter.)
7. *V. amurensis*: exploratory secondary group, only if the data arrive. The PI emailed A. Kovaleski and J. Londo
   for the raw data, the AoB PLANTS supplement and the AJEV article, and asked A. Kovaleski about theta.
8. NYUS.2.3: comparison model only, flagging extrapolation.
9. docs/permissions/ created (README); the PI saves both letters there.

### Done
- **Pushed** the six Phase 4 commits (c4a12cf..029e693, fast-forward).
- **Khakassia guide** (Khakassia National Library collection, 2012) re-read in full for grapevine covering. Besides
  Dobrodomov's cue (p. 39: "at the first persistent morning frosts"), **Alekseeva** (pp. 26-32, an Abakan grower)
  gives a usual date: autumn pruning "usually mid-October", then the canes go under the cover (p. 27); final covering
  "with the onset of stable cold weather" (p. 28). Her cover is a dry, air-cushion cover (boards, fabric, film,
  sawdust bags); soil was one of several methods tried. Plekhanova (peach, pp. 41-46) covers in November. Recorded
  in PARAM_SOURCES (unverified, extracted-by blank).
- **Covering dates proposed: 1 October, 15 October, 1 November** (15 October from Alekseeva; the range spans the two
  cues). Check at the Minusinsk and Abakan stations, 1985-2014, weather only
  (`scripts/minusinsk_covering_cues.py`; Idrinskoe and Ermakovskoe miss 35+ days every autumn, so are skipped): first persistent
  morning frosts (3 days Tmin < 0) median 28 Sep (p10-p90 10 Sep-15 Oct); onset of stable cold (3 days mean < 0)
  median 25 Oct (14 Oct-5 Nov).
- **Burial sensitivity specified** (amendment section 6): ERA5-Land soil layer 1 hourly during cover (already
  downloaded), air before and after, each covering date with the 15 April uncovering, historical period only (no soil
  temperature in the future products). New `coldvine.burial` (condition-based uncovering, covering mask, splice),
  tested on synthetic data.
- **Theta:** Ferguson et al. 2014 add theta to "the logistic component" of the deacclimation equation without
  restricting it to one phase; the implemented form (both phases) follows that and reproduces the published metrics.
  The authors' answer will be logged; the registered form follows the source paper.
- **Hybrid budbreak:** `season_events(budbreak_ch=None)` counts dormant-bud events to the end of the season; WAUS.2
  sensitivity runs for Concord and Sunbelt use Ferguson's budbreak rule (H_c >= -6.4 degC). Tested.
- **Validation weather downloaded** (`scripts/fetch_validation_weather.py`): ERA5-Land hourly 2 m temperature at all
  46 study-cultivar LT50 sites, 1 Aug 2005 to 31 Jul 2026, 24 requests, 323 grid points, 273.7 MB, 7 min.
  Inputs check (`scripts/validate_hardiness.py` without `--run`; docs/phase4/validation_inputs.csv): nearest land
  cell 1.1-6.4 km from each of the 45 validation sites, no missing hours, weather for every validation date.
- **Validation script prepared, not run.** It averages the 311 cultivar-site-dates that have 2-4 samples; reference
  RMSE for the flag (1.5x): NYUS.1 published validation RMSE; WAUS.2 refit 1.01 degC, which North et al. 2021
  fitted and evaluated on the same two seasons (in-sample). It runs in Phase 5 (validation, per the brief).
- `coldvine.hardiness.daily_inputs` now builds the model inputs for every script; the source check, re-run after the
  change, gives identical metrics.
- Amendment 1 completed (docs/phase4/AMENDMENT_1_DRAFT.md): decisions recorded, the registered-rule change for the
  hybrids stated, validation sets counted in dates after averaging, an implementation table added.
- Tests: 93 passed, 2 skipped.
- **Firewall compliance:** no false-spring outcome or midwinter kill computed on study-region weather; no hardiness
  model run on the validation weather. Weather statistics only (covering cues).

## 2026-09-30 (review): PI changes to amendment 1 before registration

### Changes requested
1. (none)
2. Add a pre-registered sensitivity run: WAUS.2 with theta fixed at 1 (endodormancy) and 7 (ecodormancy), as in
   the NYUS.1 authors' per-cultivar files. A. Kovaleski's answer is then reported, not acted on.
3. Hybrid validation: reported without a flag (in-sample reference only).
4. Section 9: "A flag is reported as a limitation for that cultivar and does not change any analysis."
5. Section 5: hybrid dormant-bud false springs labelled as a lower bound wherever they appear.
- Next: after the original registration is approved, the PI gives its OSF link; it goes into the amendment header,
  then commit, file and SHA-256 to the PI. No validation run and no stage 2 until the PI sends the amendment's own
  OSF link.

### Done
- Amendment sections 2, 5, 9 and 12 edited as above. The theta sensitivity covers every WAUS.2 run (hybrid group;
  Concord and Sunbelt WAUS.2 runs). The validation also reports the fixed-theta runs, without a flag.
- `coldvine.hardiness.WAUS2_FIXED_THETA` (1, 7), passed to `waus2_season`, with a test on an ecodormancy day;
  `coldvine.falsespring.HYBRID_LABEL` = "dormant-bud false springs (lower bound)". PARAM_SOURCES row for the fixed
  exponents (NYUS.1_Concord.Rmd lines 670-671, NYUS.1_Riesling.Rmd lines 660-661; extracted-by blank).
- `scripts/validate_hardiness.py`: runs are (model, variant) pairs; only NYUS.1 is flagged; the hybrid refit shows
  its in-sample RMSE for context, without a flag. Smoke-tested on synthetic weather and synthetic observations
  only; the inputs-only check gives the same docs/phase4/validation_inputs.csv. Not run on real data.

## 2026-10-02: original registration approved; Amendment 1 finalized

- **OSF registration approved:** doi:10.17605/OSF.IO/J2R4T. The DOI resolves to https://osf.io/j2r4t/; DataCite
  title matches; the OSF API shows it public, not embargoed, registered 2026-09-30 23:47 UTC, made from the project
  https://osf.io/k6ecj.
- **PI decisions:** the theta sensitivity applies to all WAUS.2 runs (hybrids, Concord, Sunbelt), as drafted.
  A. Kovaleski replied on 2026-10-02 that the fixed exponents in the Concord and Riesling files were a mistake;
  section 2 records that the authors confirmed the registered form, and the fixed-theta runs stay as the registered
  sensitivity analysis. (That reply is as reported by the PI; docs/permissions/ holds only the J. Londo thread of
  2026-10-01/02 so far.) Section 7: V. amurensis data "received 2026-10-02; inventoried only; the fitting protocol
  will be registered in Amendment 2 before any fit". The file is renamed to docs/phase4/AMENDMENT_1.md and titled
  "(version submitted for registration)".
- Section 7's date of the data request is now 2026-10-01, the date of the request email in the saved thread (the
  draft had 2026-09-30).
- **Export for OSF:** commit 1d35818 (pushed); `outputs/AMENDMENT_1_1d35818.md` written with `git show` (18,811 bytes,
  LF, UTF-8), SHA-256 433910d8034e6558cf5be1e31a318e77aacf025fb5e0eae5d834e284178c21d4. The file is identical to the
  committed blob.

## 2026-10-02 (Part B): V. amurensis data received; inventory; Amendment 2 drafted (no fitting)

### Files
- The received files were in the PI's download folder, not in the repository. They were copied byte for byte to the
  paths the PI named, and the checksums match the originals. `Experimental Plan_Patrick.xlsx` keeps its name as
  received (with a space). Provenance: data/RECEIVED_2026-10-02.md; checksums: data/RECEIVED_2026-10-02.sha256.
- **The AJEV 2017 article is not in literature/, nor anywhere else searched.** docs/permissions/ holds one PDF, the
  J. Londo thread of 2026-10-01/02. A. Kovaleski's reply is not among the saved files.
- **Committable?** literature/* and data/raw/* were already ignored. docs/permissions/ was not: the email PDF, which
  holds personal contact details, would have been picked up by `git add -A`. Added `docs/permissions/*` (README
  excepted) to .gitignore. Now every received file is ignored, and only a deliberate `git add -f` could commit one.
- openpyxl 3.1.5 (+ et-xmlfile 2.0.0) installed and pinned to read the spreadsheets.

### Inventory (scripts/amurensis_inventory.py; docs/phase4/amurensis_*.csv; counts and checks only)
- **Lab (DeaccAmur.csv):** the PI's notes are all confirmed.
  - CR-only line endings; 730 rows; clones PI 588632 588, PI 588641 100, PI 588635 42.
  - LTE positive magnitudes, 3.8-35.2.
  - Day-0 rows are identical across the temperature treatments of every collection (paper, Methods: "the same data
    for Day 0"); 90 day-0 rows are 37 field measurements, 677 rows after deduplication.
  - 8 collections (clone x chill), 21 clone x chill x temperature cells. All 17 Table S1 experiments are present
    (clones pooled at 860 units), with lengths equal to the last sampling day.
- **Plan:** 9 experiments 2014-11-14 to 2017-02-28, plus the species-label row (2016-12-25, 363.28 units,
  9.2 portions).
  - Chill portions recomputed from NEWA Geneva (NYUS.1 repository weather, from 1 Aug) agree within 3.3 portions.
  - The 363.28 row's 9.2 portions are reached on 2016-10-28 (45.1 portions on 2016-12-25), so its date is very likely
    wrong.
  - The 13 °C treatment at 1,034.68 units: the plan lists "4,22,4/22"; the paper's chamber list (2, 4, 7, 8, 10, 11,
    22, 30 °C) has no 13 °C; Table S1 uses it in no estimate (the Cabernet Sauvignon 13 °C experiment likewise).
  - Plan entries missing from the data: PI 588632 at 4 °C in Deacc 1, and Deacc 3 (2015-02-05, both temperatures).
  - Table S2 V. amurensis parameters recorded in PARAM_SOURCES (published, unverified). N = 730 is the count before
    outlier removal (81% kept; the paper removed 19.5% with studentized residual >= 2.5).
- **Field (J. Londo):**
  - Two accessions, PI 588634 and PI 588640, not the lab clones.
  - Winters 2012-13, 2013-14, 2014-15 (10, 14, 11 dates; both accessions every date); 564 exotherms, 3-12 per
    accession and date, LTE -36.6 to -3.8 °C.
  - The compilation was built 2026-10-01 with AI help (J. Londo's email). Recomputing from the 564 exotherms
    reproduces all 70 by-date summaries exactly; the original-method means equal the original summary sheets; its
    374 validation checks pass. 16 source flags (bad run 2013-03-31, "pre freeze" April 2014, range errors in
    original means, date ambiguities).
- **Task b, check against AJEV 2017:** not possible without the article. The abstract has no values to check.
- **Plausibility across data sets** (different genotypes; same species, site, winter 2014-15): lab day-0 minus the
  field accessions' mean on the same date, -2.6, -2.0, -0.2, -1.2 °C.

### Drafted
- docs/phase4/AMENDMENT_2_DRAFT.md: cleaning rules, NYUS.1 grid search (the authors' grid with k_deacc widened to
  1.3-3.0 and a one-step edge rule; 10,160,640 combinations), leave-one-winter-out validation, Concord benchmark, lab
  check, use in the study (events as registered; no budbreak date), six [decide] items.
- Questions for A. Kovaleski (8) and J. Londo (3): drafts/email_kovaleski_amurensis_questions.md (git-ignored, for
  the PI to send).
- New `coldvine.amurensis` (readers and cleaning rules), 5 tests on synthetic data. Tests: 99 passed, 2 skipped.
- **Firewall:** no model run on these data; no false-spring outcome computed.

## 2026-10-02 (review of Part B): theta wording, duplicates, Amendment 2 decisions

- **Amendment 1, section 2 corrected.** A. Kovaleski's reply (now saved in docs/permissions/emails.txt) says of the
  fixed exponents in the Concord and Riesling files: "I believe that's a mistake". Section 2 now says he believes it;
  the "confirmed" wording recorded in the entry above is superseded.
  - New version: commit 879c0e4, export outputs/AMENDMENT_1_879c0e4.md, SHA-256
    4f7403895032144c8165691536c8f8b93be7f5a7ee1f58c0c983b7805987adb6.
  - Only those two lines changed from 1d35818. The 1d35818 export was moved to outputs/superseded/.
- **emails.txt** (saved by the PI) holds two emails, without headers or dates:
  - J. Londo's NYUS.2 permission ("feel free to use all of it"; dated 28 Sep by the PI);
  - A. Kovaleski's 2 Oct reply: the plan; Day 0 = field cold hardiness; attached the 2018 paper, its supplement and
    the 2017 AJEV article; theta; the repository code no longer runs well under current R.
  - A. Kovaleski's own permission for the VitisPhenology code (logged 2026-09-30) is not in the file.
- **Duplicates:** the PI saved copies of the five attachments in docs/permissions/; all five match
  data/RECEIVED_2026-10-02.sha256. At the PI's choice, the docs/permissions copies were moved out of the repository
  (to a scratch folder, not deleted); the copies in data/raw/amurensis/ and literature/ remain. emails.txt is added
  to the manifest.
- **AJEV 2017 PDF:** still not saved, in the repository or the download folder, although A. Kovaleski's email says
  it was attached.
- **Amendment 2 decisions (PI):**
  - pool both field accessions, one value per date;
  - drop the 31 March 2013 bad run, citing the workbook's flag. That is PI 588634's 12 exotherms (freezer 1,
    "NOT A GOOD RUN"); PI 588640's 7 exotherms that day (freezer 2) are kept;
  - keep the April 2014 samples (14, 17, 30 April; 45 exotherms), with a sensitivity fit without them;
  - widened grid with the edge rule, reporting whether the best fit lies inside the authors' original ranges;
  - lab data as a check only, stating that the lab clones (PI 588632/588641/588635) are different accessions from
    the field accessions (PI 588634/588640);
  - four cold regions only.
  - The final draft is docs/phase4/AMENDMENT_2_DRAFT.md. The draft's other sensitivity fits are kept: median,
    original workbook means, per accession, bad run included.
- The PI has asked A. Kovaleski about data sharing, so that question is out of the email draft. The remaining
  questions go after his reply.
- No fitting.

## 2026-10-03: Amendment 1 registered; OSF files checked; email PDFs; checks against AJEV 2017

- **Amendment 1 registered:** doi:10.17605/OSF.IO/QZ7SM. The DOI resolves to https://osf.io/qz7sm/, the registration
  page (OSF API: public, not embargoed, registered 2026-10-03 20:57 UTC, title "Amendment 1 to: …"). The other link
  the PI sent, https://osf.io/f52k7, is the project the registration was made from (private; the API returns 401),
  as https://osf.io/k6ecj is for the original registration.
- **Registered files, checked through the OSF API (SHA-256):**
  - Amendment 1: `AMENDMENT_1_879c0e4.md`, 4f7403895032144c8165691536c8f8b93be7f5a7ee1f58c0c983b7805987adb6, the
    export of commit 879c0e4.
  - Original registration: `coldvine_repo_c4a12cf.zip`,
    167f8c9fff7e77701638a0a93b0e51d6d29bba8ed0bb7b9d9a0a134ce511dcc2, identical to outputs/coldvine_repo_c4a12cf.zip.
    It holds commit c4a12cf (tag prereg-osf), with PREREGISTRATION.md
    7b6e82424f2cab433861ab62a06cc6221a658cfdf60850449e5dadb40c338106.
  - Also in the original registration: `PREREGISTRATION_registered_99a5ec8.md`,
    d3ae1111ebf8e89c0811814104d85b6f604375469f92ba4b505e79cde1e68250. It is PREREGISTRATION.md at commit 99a5ec8, not
    at c4a12cf. The analysis plan is identical; the c4a12cf version is the clean registered copy at the prereg-osf tag.
- **Firewall:** configs/firewall.yaml is set to registered, with reference doi:10.17605/OSF.IO/QZ7SM. The hardiness
  validation, stage 2 of the hourly check and the *V. amurensis* fit wait for the registration of Amendment 2.
- README: registrations table (DOI, page, project, files); layout lines for PREREGISTRATION.md and AMENDMENT_1.md.
- **Email PDFs:**
  - The two thread printouts of 2026-10-02 were in the download folder, not in docs/permissions/. They were
    copied byte for byte into docs/permissions/ (git-ignored) and added to the manifest; all ten checksums verify.
  - They replace the screenshot of A. Kovaleski's 2026-09-28 email (commit 8dc1db4), which was moved out of the
    repository folders.
  - The thread dates J. Londo's NYUS.2 permission 2026-09-29, not 28 Sep as recorded in the entry above.
- **AJEV 2017 article** (literature/203.full.pdf, saved 2026-10-02 20:49; commit 0082969). Checks against
  values in its text (scripts/amurensis_inventory.py; docs/phase4/amurensis_checks.csv):
  - greatest hardiness of *V. amurensis* per winter, as the mean of the two accession means: −26.49, −31.03 and
    −32.55 °C against −26.5, −31.0 and −32.6 °C (all exotherms pooled: −26.52, −31.04, −32.50);
  - loss of hardiness in mid-January 2013: 5.43 against 5.4 °C;
  - the first value of each winter lies in the paper's all-species range; the accessions match Table 1;
  - sampling periods (p. 205): the compiled 2012-13 dates start on 10 Nov 2012 (freezer runs 8 and 9 Nov), the
    published period on 6 Nov; the compiled 2013-14 dates end on 30 April 2014, the published period on 17 April. The
    other ends match.
- Not run: validation, stage 2, any fit.

## 2026-10-04: Amendment 2 decisions; version submitted for registration

- **Decisions.** General rule: the field data as published by Londo & Kovaleski 2017 are the primary version;
  anything that differs from them is a sensitivity fit.
  1. Per-date value: the mean of the two accession means (each the original workbook mean), as in the paper. The
     pooled mean of all exotherms, chosen on 2026-10-02, becomes a sensitivity fit.
  2. 30 April 2014 is excluded from the primary fit (after the published end of sampling; buds probably breaking).
     The amendment states that this reverses the earlier choice of 2026-10-02, made before any fit. The fit without the
     April 2014 samples (14, 17 and 30 April) stays as a sensitivity fit.
  3. Sampling dates: the published sampling periods (p. 205); only 30 April 2014 lies outside them. The first
     2012-13 sample keeps its compiled date, 10 Nov 2012, which lies inside the period (freezer runs 8 and 9 Nov;
     the paper's 6 Nov is the start for all 33 genotypes). The date goes to J. Londo.
  4. PI 588634's run of 2013-03-31 ("NOT A GOOD RUN") is in the primary fit, because the published means include it
     (all 12 exotherms are inside the original AVERAGE range). Excluding it becomes a sensitivity fit. The amendment
     states that this reverses the choice of 2026-10-02, made before any fit.
  5. Amendment 2's header notes the registered preregistration version at c4a12cf.
- **Applied under the general rule:**
  - a sensitivity fit with 30 April 2014;
  - the 6 exotherms left out of the original AVERAGE ranges are out of the primary fit and enter the pooled and
    median sensitivity fits;
  - the median sensitivity fit takes each accession's median, then the mean of the two;
  - the draft's sensitivity fit "original workbook means" is now the primary;
  - the change of the per-date value is described in the amendment in the same way as the reversals in 2 and 4.
- **Fitting data** (counts in docs/phase4/amurensis_checks.csv; new `coldvine.amurensis.species_means` and
  `in_published_period`, tested; commit 8e73654):
  - primary: 34 dates (10, 13, 11), 68 accession means, 549 exotherms;
  - sensitivity fits: without the April 2014 samples, 32 dates; with 30 April 2014, 35 dates; all exotherms pooled,
    34 dates (555 exotherms); accession medians, 34 dates (555); one value per accession, 68 values; without the
    2013-03-31 run, 34 dates (537).
- **Amendment 2:** docs/phase4/AMENDMENT_2_DRAFT.md is renamed docs/phase4/AMENDMENT_2.md and titled "(version
  submitted for registration)", as for Amendment 1. Its header gives the registration and Amendment 1 (DOI, project,
  file, commit, SHA-256) and the note on the registered files. All four DOIs in it resolve. The DOI checker had read
  Markdown bold as part of a DOI and now strips it (commit f170a68).
- Draft questions for J. Londo (drafts/, git-ignored) now include the first 2012-13 sampling date, 30 April 2014,
  the 2013-03-31 run and the 2014-04-02 range.
- **Export for OSF:** commit 322587a; `outputs/AMENDMENT_2_322587a.md` written with `git show` (14,138 bytes,
  LF, UTF-8), SHA-256 9578cf6491bdd5b4246868218cf859884a524f8188cccab7bcc90d16f2b9e3f5. The file is identical to the
  committed blob. OSF summary drafted (drafts/, git-ignored).
- Not run: validation, stage 2, any fit. They wait for Amendment 2 registration.

## 2026-10-06: re-registration (base, Amendments 1 and 2)

- The PI withdrew the first registrations (an unintended file in the base) and registered all three again. Checked
  through doi.org and the OSF API (all public, not embargoed):
  - Base: doi:10.17605/OSF.IO/T39A5 -> https://osf.io/t39a5, registered 2026-10-04 22:46 UTC, made from project
    https://osf.io/xke4q. Files: `coldvine_repo_c4a12cf.zip` (167f8c9f…dcc2) and `PREREGISTRATION_registered_c4a12cf.md`
    (7b6e8242…8106), both equal to the local c4a12cf exports; the 99a5ec8 copy is no longer in the registration.
    Tag prereg-osf stays on c4a12cf.
  - Amendment 1: doi:10.17605/OSF.IO/AUWF7 -> https://osf.io/auwf7, registered 2026-10-05 04:43 UTC, from project
    https://osf.io/gqd4r. File `AMENDMENT_1_e3736b5.md`, SHA-256
    6b71b7f76031f2bd184bd706205663db9ad83f89d164a3b73965bdb4a3f5dac8 = commit e3736b5 (header changed only).
  - Amendment 2: doi:10.17605/OSF.IO/CWUZH -> https://osf.io/cwuzh, registered 2026-10-05 05:20 UTC, from project
    https://osf.io/gmnke. File `AMENDMENT_2_3d9f535.md`, SHA-256
    b7df796334944eb329f84c69958e3f35d62d11e3c645fd41ca30b6d8a035bdf9 = commit 3d9f535.
  - J2R4T and QZ7SM now show as withdrawn.
- **Citation error in both registered amendments:** they name the base as "OSF registration https://osf.io/xke4q
  (doi:10.17605/OSF.IO/XKE4Q)". xke4q is the project the base was registered from; doi:10.17605/OSF.IO/XKE4Q does
  not resolve (404). The base registration is doi:10.17605/OSF.IO/T39A5. The registered files cannot be changed;
  this entry and the README record the correct identifier. Everything else in the headers (Amendment 1 DOI, file,
  commit and SHA-256 in Amendment 2) is correct.
- configs/firewall.yaml: reference now doi:10.17605/OSF.IO/AUWF7; README registrations table and layout updated.

### 2026-10-06 (later): comparison of the re-registered files with the originals (PI's Part A)

Reason (author): upload error in the first base registration; all three were withdrawn and registered again.
Original registration dates (UTC): J2R4T 2026-09-30 23:47; QZ7SM 2026-10-03 20:57; first Amendment 2 not found in
the OSF API (date and DOI to be supplied by the author). New: T39A5 2026-10-04 22:46; AUWF7 2026-10-05 04:43;
CWUZH 2026-10-05 05:20.

1. **Base.** `coldvine_repo_c4a12cf.zip` is byte-identical in both (167f8c9f…dcc2). The standalone files differ:
   J2R4T held `PREREGISTRATION_registered_99a5ec8.md` (d3ae1111…), T39A5 holds `PREREGISTRATION_registered_c4a12cf.md`
   (7b6e8242…). Differences (git diff 99a5ec8 c4a12cf): the author line's "AI use: see section 12.", section 12
   (AI-use statement, 8 lines) and two table cells ('—' -> '-'). **Not identifiers.** No hypothesis or method differs.
2. **Amendment 1** (879c0e4 -> e3736b5): only lines 4–5 of the header. Identifiers changed (base DOI, date, project),
   plus two non-identifier changes: the quoted title's en dash "1950–2100" became "1950-2100", and the base is cited as
   https://osf.io/xke4q / doi:10.17605/OSF.IO/XKE4Q (the project; that DOI does not resolve). Body identical.
3. **Amendment 2** (322587a, the export prepared for the first upload -> 3d9f535): header only. Identifiers changed;
   non-identifier changes: the same en dash and xke4q citation, and the "Note on the registered files" rewritten to
   describe the new base files and the withdrawn J2R4T record (the sentence "The analysis plan is identical" dropped).
   Body identical. (322587a itself differs from the version finalized at 1c69edf by the removal of section 9, the
   AI-use statement, and the description of how the two base copies differ; the author's edit of 2026-10-05.)
4. **Before the new registration dates nothing outcome-related was computed or examined** (repository, data folders
   and log checked): no false-spring outcome or midwinter kill on any weather (no script calls coldvine.falsespring;
   only unit tests on synthetic data); no V. amurensis fit (no fit code exists); no validation run (no
   docs/phase5 output; `validate_hardiness.py` run only for its inputs check); no future-scenario data (no SSP files
   on disk; GCM data are historical runs 1981–2014 only, as disclosed in PREREGISTRATION section 0). This covers work
   recorded in the repository; it cannot cover anything done outside it.
- Part B not started: the differences in 1–3 are reported to the author first, as instructed.

### 2026-10-06 (later): author's decisions on the comparison

- No hypothesis or method changed, so the replacements stand; no further withdrawal. The comparison above is kept as
  written.
- The first Amendment 2 was never registered (only a draft existed).
- **Base registration: doi:10.17605/OSF.IO/T39A5 everywhere.** Both registered amendment files (AUWF7, CWUZH) cite the
  associated project, https://osf.io/xke4q (doi:10.17605/OSF.IO/XKE4Q, which does not resolve), as the base; the
  author is adding OSF updates to AUWF7 and CWUZH saying so.
- No AI-use statement is added (author).
- configs/firewall.yaml: reference doi:10.17605/OSF.IO/CWUZH (Amendment 2). Phase 5 starts: validation, stage 2 of
  the hourly check, V. amurensis fit. No future-scenario data.

## 2026-10-06: Phase 5 as registered (validation, hourly check stage 2, V. amurensis fit)

Firewall reference doi:10.17605/OSF.IO/CWUZH. No future-scenario data were opened. No method was changed in response
to any result.

**1. Hardiness validation** (Amendment 1, section 9; `scripts/validate_hardiness.py --run`, commit 8cd8a78;
docs/phase5/validation_lt50.csv). Error metrics only, no refitting. Every set has the registered number of dates.
- NYUS.1 (registered season; the authors' 1 Sep season gives the same metrics to 2 decimals, because at these sites
  August Tmin stays above T_th and no chill accrues; largest daily difference 0.01 °C): Concord 2.24 (Geneva) and
  3.07 °C (other US); Cabernet Sauvignon 2.43, 2.71, 3.03; Riesling 1.78, 2.46, 2.75. **No flag**: every RMSE is
  below 1.5 × the published validation RMSE (4.08, 3.41, 3.18 °C).
- WAUS.2 (Ferguson 2014) sensitivity: RMSE 3.8–4.3 °C, bias +2.9 to +3.2 °C (predicted hardier than observed).
- WAUS.2 refit (hybrids; no flag, in-sample reference 1.01): RMSE 2.6–4.5 °C (θ fixed 1/7: 3.0–4.4).

**2. Hourly-rebuild check, stage 2** (Amendment 1, section 10; `scripts/hourly_check_stage2.py`, commit bb490b8;
docs/phase5/hourly_check_stage2*.csv). Rebuilt minus actual hourly values, NYUS.1 LT50, season from 1 August,
1985–2014, 25 series. Only differences are written. A region and cultivar pass only if every series passes.
- **Criterion not met.** Passes: Finger Lakes, Minusinsk, Primorsky, Tampa (all cultivars; RMSE ≤ 0.82 °C,
  |ΔFSF| ≤ 0.033). Fails: **Santa Cruz Mountains** (all three cultivars; RMSE up to 2.15 °C) and **Mountain Grove**
  (all three; RMSE up to 1.16 °C, and ΔFSF −0.10 for Cabernet Sauvignon at two series). Rebuilt hourly values make
  the buds hardier (bias −0.2 to −1.3 °C).
- Registered consequence: direct-route results in Santa Cruz Mountains and Mountain Grove are flagged as affected by
  the rebuild, with these errors reported alongside. Nothing else changes.

**3. V. amurensis fit** (Amendment 2; `scripts/fit_amurensis.py` with `coldvine.nyus1fit`, commit 92297a1;
docs/phase5/amurensis_fit.csv, amurensis_validation.csv, amurensis_lab_check.csv). The vectorized grid search
reproduces `nyus1_season` exactly (tests). Implementation choices, stated because the amendment does not spell them
out: edge rule = every edge parameter extended by one step in a single repeated search; the leave-one-winter-out fits
use the same procedure (m from the two fitting winters: 28, 26, 26); remaining ties go to grid order (none occurred);
the lab outlier rule uses externally studentized residuals |t| ≥ 2.5; the 363.28-unit collection keeps 9.2 portions
in the recomputed-portions sensitivity.
- **Primary (34 dates, m 28):** tliml −8, tlimh 8, tlimb 8, b −2.4, c 12, k_deacc 2.5, a 3.0, slp 4, int 5;
  in-sample RMSE 2.34 °C, bias −0.22, r 0.91. The edge rule was needed (b, tliml, tlimb, a, int on edges); after the
  single repeat b, c, tliml and a are still on the low edge. Outside the authors' original ranges: b, tliml, k_deacc
  (2.5 > 2.4), a.
- Sensitivity fits: in-sample RMSE 2.23–2.58 °C; every one needed the edge rule and ends with parameters on an
  edge; parameters vary (k_deacc 1.9–3.1, tlimb 7–12).
- **Leave one winter out:** RMSE 2.26 (2012–13), 3.69 (2013–14, bias −2.85), 3.41 °C (2014–15); pooled 3.24 °C,
  bias −0.80, r 0.85.
- **Benchmark:** Concord's NYUS.1 parameters on the same data: pooled RMSE 4.43 °C (bias +2.65). **The V. amurensis
  fit has the lower leave-one-winter-out RMSE.**
- **Lab check** (16 experiments; 13 °C excluded): observed vs implied rates RMSE 0.56 °C/day, bias +0.40, r 0.89,
  slope 1.17; T ≥ T_th (13): RMSE 0.61, bias +0.47; T < T_th (3): RMSE 0.18. Sensitivities similar (RMSE 0.53,
  0.58). Per-experiment rates are kept in outputs/ (not committed).
- Final parameters entered in PARAM_SOURCES.md (fitted; exploratory).

### 2026-10-07: PI decisions on Phase 5

- **Stage 2 pass rule (interpretation of Amendment 1, section 10):** a region and cultivar pass only if every
  anchor-station cell and the region-mean series pass. Kept. Direct-route results in the Santa Cruz Mountains and
  Mountain Grove are flagged as affected by the rebuild, with the stage-2 errors reported alongside (as registered).
- **V. amurensis:** the registered fit is the primary result. Wording for all text: the fitted model predicts
  V. amurensis hardiness better than Concord's parameters (leave-one-winter-out RMSE 3.24 vs 4.43 °C), but the
  individual parameters are poorly identified (values on the grid edges; spread across the sensitivity fits) and
  must not be interpreted. The grid is not extended further.
- **Interpretations of Amendment 2** (choices the amendment does not spell out; logged as interpretations):
  1. Edge rule: every parameter at an edge is extended by one step on its side, all in a single repeated search.
  2. Leave one winter out: each fit uses the full registered procedure (grid, tie rule, edge rule), with m from the
     two fitting winters.
  3. Lab outlier sensitivity: externally studentized residuals (R `rstudent`), |t| >= 2.5 removed, slope refitted
     once.
  4. The 363.28-unit collection keeps the plan's 9.2 portions in the recomputed-portions sensitivity, because its
     plan date is queried and not used.
- Amendment 2 as registered (CWUZH, file AMENDMENT_2_3d9f535.md) contains no AI-use statement (checked: sections
  1-8 only).

## 2026-10-07: Day-definition check; historical confirmatory analyses (H-A1, H-A2a, H-A4a)

No future-scenario data were downloaded or opened. No method was changed in response to a result.

**1. Day-definition stationarity** (section 5; `scripts/day_definition_stationarity.py`, commit a4cd5b8;
docs/phase5/day_definition_stationarity.csv). Box-mean ERA5-Land, local-minus-UTC difference per DJF winter,
1951-1987 vs 1988-2025, |z| >= 1.96 fails (interpretation of "within its sampling uncertainty"). Safeguard kept: only
the differences were computed into the output. **Fails: Primorsky mean Tmin (z -3.5) and Minusinsk WVI (z 2.3)**:
reported as limitations (the day definition does not fully cancel in changes there). All other metrics pass or are
identical under both definitions. 35 tests at 5%, so about 2 failures are expected by chance (no correction is
registered).

**2. Model screening: not run.** Rule A needs the 1985-2014 runs of all 30 NEX and 12 ISIMIP models in six regions;
only the 5-model pilot for three regions is on disk. Missing: about 10,800 NEX requests (about a day at the pilot's
rate) and about 4 GB of ISIMIP cut-outs (above the 1 GB approval threshold). Rule B needs daily snw from ESGF for the
five Project B models and the QDM + SSR snow adjustment, not yet built. Asked the PI.

**3. Historical analyses** (`scripts/historical_outcomes.py`, `scripts/historical_analyses.py`, commits 6bc1bb5,
a1e2852; new `coldvine.trend`, `coldvine.stationcorr`; docs/phase6/). Seasons 1951-2025, four cold regions.
Station-corrected series at the 14 anchors (section 4; QM per month fitted 1985-2014; Elmira's windows cover
1995-2014 only, so its QM is fitted on those years; Tmin capped at Tmax on 0-5 days per series). Area level: 921 land
cells (Minusinsk 317 under the 500 m mask). Interpretations used are listed in docs/phase6/interpretations.csv.
- **H-A1 (Concord, NYUS.1, LT50; SESOI 0.05 per SD):**
  - site level: AME +0.068 per SD of WVI (95% CI 0.028 to 0.108): meets the support criteria;
  - area level: AME -0.005 (-0.023 to 0.012): CI entirely below the SESOI.
  - **Verdict depends on reading section 8** ("site level and area level: ...; the site-level result is
    decisive"): with the site level deciding, **supported**; if both levels must meet the criteria, not supported.
    Asked the PI; not decided here.
  - Sensitivities (site): LT10 supported (0.057); LT90 inconclusive (0.037, CI -0.004 to 0.077); WVI Nov-Apr
    supported (0.110); UTC days supported (0.055); **raw ERA5-Land at the anchor cells: -0.007 (CI below SESOI)**;
    WAUS.2 Concord and Sunbelt: CI below SESOI (25 and 23 false-spring seasons only). Area: every sensitivity has its
    CI below the SESOI.
- **H-A4a: refuted.** Site level: Concord minus Cabernet Sauvignon -0.017 (CI -0.045 to 0.011), Concord minus
  Riesling -0.015 (-0.034 to 0.004); both CIs lie entirely below the SESOI (0.05). Area level the same (contrasts
  -0.025 and -0.012). Every sensitivity agrees; at several, Concord's WVI effect is significantly *smaller*.
- **H-A2a (Mountain Grove; SESOI 5% of 1985-2014 mean WVI): refuted.** Station-corrected, mean of the two anchors,
  DJF: Sen slope -0.0030 °C/yr, modified MK p = 0.025, total change -0.22 °C (CI -0.41 to -0.02) against SESOI
  0.21. Each anchor and the Nov-Apr window: refuted by the same rule. Raw-station sensitivity (MTN GROVE 2 N, 74 of
  75 winters qualify): refuted, total -1.32 °C; its recorded observation time changed from 1700 to 0700 in the
  1980s (raw record not homogenized). ERA5-Land box mean (alongside, bias flagged): DJF inconclusive, Nov-Apr
  refuted. Descriptive (box means): WVI decreases in every region; Finger Lakes (non-confirmatory) -0.95 °C.
- **Midwinter kill alongside** (docs/phase6/false_spring_and_midwinter_kill.csv): site level, share of seasons with
  predicted midwinter kill: Minusinsk 1.0 for all three cultivars; Primorsky 0.34 (Concord) to 0.91; Finger Lakes
  0.06 / 0.59 / 0.38; Mountain Grove 0.01 / 0.21 / 0.09 (Concord / Cabernet Sauvignon / Riesling).
- **Checked because it looked wrong:** Primorsky has no false spring in any season, cell or cultivar. Traced in one
  cell: chill accrues slowly in the cold, dry winter (36 portions by mid-February; Psi inflection 66), so hardiness
  stays near -31 °C until April and deacclimation comes after the frosts. Model behaviour, not a code error.
- **Checked: site vs area false-spring frequency** (Finger Lakes 0.41 vs 0.08). The correction lowers Tmin by 1-2.5
  °C in spring and autumn at the anchors, matching the stations, which are colder at night than ERA5-Land (the
  known limitation in section 4). Not a code error.

### 2026-10-08: PI decisions on the historical analyses

- **H-A1: supported.** Reading of section 8 (PI): the registered sentence "the site-level result is decisive" is
  applied as written, so the site-level (station-corrected) result decides. **Wherever H-A1 is reported, it is stated
  alongside:** area level not supported; supported with LT10, the Nov-Apr WVI window and UTC days; inconclusive with
  LT90; CI below the SESOI with raw ERA5-Land at the anchor cells.
- **H-A4a refuted; H-A2a refuted:** reported as they are.
- **Day-definition stationarity:** the reading "fails if |z| >= 1.96" of "within its sampling uncertainty" is accepted
  and logged as an interpretation of section 5.
- **AI use:** the PI is adding the AI-use statement to the base registration (T39A5) through an OSF update.
- **Approved:** the ~5 GB of historical (1985-2014) NEX and ISIMIP downloads for Rule A; building the Rule B snow
  pipeline (ESGF daily snw for the five Project B models, QDM + SSR), run on historical data only, after checking the
  ESGF download size (ask if > 5 GB). No future-scenario data.

### 2026-10-08: screening inputs; Rule B snow-metric definitions fixed (PI) before any model snow was opened

- **Model sets (from the providers' listings, metadata only):** NEX-GDDP-CMIP6, 35 models listed; 31 have tasmax and
  tasmin for historical, SSP2-4.5 and SSP5-8.5 (CESM2, CESM2-WACCM and IITM-ESM lack tasmax/tasmin; HadGEM3-GC31-MM
  lacks SSP2-4.5); minus GFDL-CM4_gr2 (duplicate) = the registered 30 (configs/screening.yaml). ISIMIP3b: 12 (5 primary,
  7 secondary). Downloads (historical, 1984-2014) running: `scripts/fetch_screening.py`.
- **ESGF snw** (`scripts/fetch_esgf_snw.py`): size checked first, 2.62 GB in 9 files (under the PI's 5 GB limit);
  downloaded, historical only, not yet opened. **ERA5-Land SWE** reference (the hourly product has snow depth only):
  CDS daily-statistics daily mean, UTC days, 1984-2014 (`scripts/fetch_era5land_swe.py`).
- **Rule B definitions** (the registration does not define the snow metrics; chosen by the PI on 2026-10-08, before
  any model snow data were opened):
  - snow-covered day: SWE >= 3 kg m-2 (about 1 cm of snow);
  - continuous winter snow cover in a season (1 Aug - 31 Jul): a run of >= 30 consecutive snow-covered days;
  - onset and melt date: first and last day of the season's longest continuous snow-covered run; duration: its
    length; peak SWE: the season's maximum;
  - stations: GHCN SNWD (depth >= 1 cm = snow-covered) gives onset, melt and duration at the stations; the mean
    station-minus-ERA5-Land difference forms the second reference for those three metrics, as in Rule A. Peak SWE
    uses ERA5-Land alone.
- **Rule A interpretation:** "the region's land cells" for model grids: a model cell counts as land if at least half
  of the ERA5-Land 0.1-degree cells inside it are land (ERA5-Land is missing over sea); the Minusinsk elevation mask is
  applied at the model's own resolution (as in the pilot).

### 2026-10-08: screening Rule A (historical 1985-2014; `scripts/screening_rule_a.py`, commit 6d21291)

docs/phase6/screening_rule_a*.csv. NEX: 29 of the registered 30 models screened. **CMCC-CM2-SR5 could not be
downloaded:** the NCCS THREDDS catalog lists its historical tasmax/tasmin directories with no files (2026-10-08); the
same years are on the AWS S3 bucket only as whole global files, 62 files = 15.2 GB, above the approved size. Not
downloaded; asked the PI. ISIMIP3b: all 12.

| Region | NEX passing (of 29) | NEX excluded | ISIMIP passing (of 12) | Shared product bias |
|---|---|---|---|---|
| Finger Lakes | 26 | EC-Earth3, NESM3, TaiESM1 | 12 | none |
| Mountain Grove | 22 | EC-Earth3, EC-Earth3-Veg-LR, GFDL-CM4, INM-CM4-8, INM-CM5-0, NESM3, UKESM1-0-LL | 11 (KACE-1-0-G excluded) | none |
| Minusinsk | 29 | none | 12 | **NEX: coldest night and WVI** (the known case; NEX direct-route false springs in Minusinsk flagged unreliable) |
| Primorsky | 23 | CMCC-ESM2, EC-Earth3, HadGEM3-GC31-LL, KACE-1-0-G, NESM3, UKESM1-0-LL | 12 | mean Tmin in both products |
| Tampa | 16 | 13 models (WVI too high in 20 of 29, coldest night too cold in 14) | 12 | none |
| Santa Cruz Mtns | 29 | none | 12 | ISIMIP: mean Tmin |

Every product keeps >= 5 models in every region, so all ensembles are used. Shared-bias metrics are limitations of
the product there and did not count towards excluding models.

### 2026-10-09: screening Rule B (historical 1985-2014; `scripts/screening_rule_b.py`, commit 5282238)

docs/phase6/screening_rule_b*.csv. Five Project B models, raw daily snw (ESGF), SSR + quantile mapping onto ERA5-Land
SWE (00/06/12/18 UTC mean; the hourly-product route logged above) per cell and month; PI's definitions of 2026-10-08.

| Region | Passing | Excluded (reason) | Status |
|---|---|---|---|
| Finger Lakes | HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL | AWI-ESM-1-REcoM (all 4 metrics outside: season too long, too early, too much snow) | ensemble |
| Minusinsk | AWI-ESM-1-REcoM, HadGEM3-GC31-LL, IPSL-CM6A-LR, UKESM1-0-LL | MPI-ESM1-2-LR (melt too early, season too short) | ensemble |
| Primorsky | HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL | AWI-ESM-1-REcoM (melt too late, too long, peak too high) | ensemble |
| Mountain Grove | IPSL-CM6A-LR, UKESM1-0-LL | AWI-ESM-1-REcoM, HadGEM3-GC31-LL, MPI-ESM1-2-LR (plausibility) | **per-model only (2 of 5)** |
| Tampa, Santa Cruz Mtns | all 5 | none (no continuous snow cover in ERA5-Land or any model) | ensemble (trivially) |

- **Mountain Grove:** ERA5-Land has continuous cover in 2 of 30 winters (0.07). With the frequency reading, AWI and
  MPI (0 winters) and HadGEM3 (5 winters, 0.17 > 2 x 0.07) fail plausibility. With frequencies this low, one or two
  winters decide the outcome.
- **Station reference:** used in the Finger Lakes only (3 stations; stations' continuous runs are ~50 days shorter
  than ERA5-Land's). In Minusinsk and Primorsky GHCN SNWD reports only snow-covered days (no zeros), so no season
  met the 90% completeness rule and the envelope used ERA5-Land alone; Suifenhe has no SNWD. Not changed after the
  results; reported to the PI. Mountain Grove and the snow-free regions had no qualifying station seasons either.

### 2026-10-09: PI decisions on screening

1. CMCC-CM2-SR5: retry the NCCS server once when the future downloads start; if still missing, proceed with 29 NEX
   models and log it as a deviation. The AR6 robustness thresholds are then computed on the models available (80% of
   29 = 24 models; 66% of 29 = 20 models).
2. Russian station snow depth: Rule B stays exactly as run. **Limitation:** the Minusinsk and Primorsky snow
   envelopes rest on ERA5-Land alone. A "missing = snow-free" version may be added as a clearly labelled post-hoc
   check that does not change which models are used.
3. Mountain Grove, Rule B: per-model results only, as registered.
Next (Phase 6b): future projections as registered; download sizes reported to the PI first (proceed only if < 30 GB).

## 2026-10-09: Phase 6b (future projections) starts

- **Download sizes** (reported to the PI before any future download): NEX tasmax/tasmin 2.8 GB; ISIMIP 7.8 GB; ESGF
  snw 5.5 GB; AWI-ESM-1-REcoM raw tasmax/tasmin/pr 9.5 GB; NEX pr+tas for S2 0.5 GB; ESGF tsl 57.2 GB (whole files).
  **PI: option 1, everything except model soil temperature, ~26 GB.** The optional model-soil (tsl) cross-check of
  DATA_PLAN.md is dropped; it is in no registered analysis. Free disk space 77 GB.
- **Deviation: CMCC-CM2-SR5.** Retried on the NCCS server on 2026-10-09: still no files (historical, SSP2-4.5,
  SSP5-8.5). Proceeding with **29 NEX models**. AR6 robustness thresholds on the models available: 66% of 29 = 20
  models significant (19.14 rounded up); 80% of 29 = 24 models agreeing on sign (23.2 rounded up). Where screening
  leaves fewer NEX models, the thresholds are recomputed on the screened count (logged with each result).
- configs/firewall.yaml: future-scenario data opened by the PI's instruction of 2026-10-09.

### 2026-10-09: method specifications fixed by the PI before any future output was computed

The registration names these components but does not specify them (logged as interpretations, PI's choices):
- **B3 (H-B1 soil model):** OLS per region and calendar month (Nov-Apr) on ERA5-Land cell-days 1985-2014; target the
  daily minimum of soil layer 2 (7-28 cm); predictors 7-day and 30-day mean air temperature, log(1 + SWE) and their
  interactions. Validated by holding out whole winters (trained on snowy winters, tested on low-snow ones).
- **S2 (degree-day snow cross-check):** snowfall when daily mean temperature < 1 degC, melt = DDF x max(Tmean - 0 degC, 0);
  DDF calibrated per region by driving S2 with ERA5-Land's own temperature and precipitation against ERA5-Land SWE,
  1985-2014 (needs ERA5-Land daily precipitation, historical; small download).
- **Weighted ensemble (sensitivity):** ClimWIP (Knutti et al. 2017; Brunner et al. 2020) on the four Rule A metrics,
  each normalized by its spread across models; performance = distance to ERA5-Land; independence = the same distance
  between models; sigma_D and sigma_S = median pairwise distance.

### 2026-10-09/10: Phase 6b implementation (code only; interpretations, no results yet)

Code: `coldvine.qdm`, `coldvine.robust`, `coldvine.projectb`; scripts `future_projectA.py`, `future_wvi.py`,
`future_projectB.py`, `future_decisions.py` (all tested on synthetic data). Interpretations of the registration:
- **QDM route:** each model's monthly quantile changes (future period vs its own 1985-2014 run, own days, model cell
  nearest the site with data) are applied to the baseline series (historical day sequence kept): additive for
  Tmax/Tmin; multiplicative with SSR for SWE and precipitation (Project B). Baseline seasons 1985-2014 stand for each
  future period. Hourly values for chill: the baseline ERA5-Land hourly trace rescaled to the new daily extremes.
- **Region value (H-A3, H-A4b):** the mean over the region's anchor sites of the per-season indicator; Tampa and the
  Santa Cruz Mountains descriptive. Change = 30-season future mean minus baseline mean.
- **sigma (section 8):** interannual SD of the linearly detrended baseline series of the same metric: the site baseline
  (QDM route) or the model's own 1985-2014 run (direct route; H-A2b). For H-A4b the series is the per-season paired
  difference (Concord minus vinifera). Where the baseline has no events (sigma = 0) any change counts as significant.
- **Sign agreement:** share of models whose change has the sign of the ensemble median.
- **H-A2b:** SESOI applied to the ensemble median of the relative WVI change (5%); significance on absolute changes.
- **H-B1:** E = mean over winters and cells of the days with B3-predicted soil minimum below the threshold; S2's own
  historical snow is the S2 reference; "S1 and S2 agree on sign" compares the signs of the screened-ensemble medians of
  (snow + air effect). Note: where historical exposure is ~0 (e.g. Finger Lakes at -5.8 degC), the air effect cannot
  be negative and any positive snow effect counts as "snow effect dominates"; effects are not additive.
- **Direct route:** model's own daily series at the site cell (UTC days), Tmin capped at Tmax, hourly from chillR's
  curve with day of year from the model calendar's month and day.

## 2026-10-10: Phase 6b results (docs/phase6b/)

All downloads complete (NEX 29 models; Tampa's 328 failed files re-fetched). Primary: SSP2-4.5, 2071-2100, QDM route,
station-corrected sites, screened ensembles. No method was changed in response to a result.

- **H-A3 (FSF increase, steady-cold; SESOI 0.10):**
  - Primorsky: **refuted** (equivalence; NEX and ISIMIP medians +0.008). NYUS.1 gives ~no false springs there in any
    period (historical result), so the change is near zero; sigma = 0, so tiny changes count as significant (hence
    "(b)" in the ClimWIP sensitivity). Section 10 caveat: refutation by equivalence is not conservative given the low
    bias of site false-spring counts.
  - Minusinsk: **(c) no robust change** (medians -0.11 in both products; FSF falls, but < 66% of models significant).
  - Two-sided, reported: Finger Lakes refuted (equivalence; medians -0.05/-0.07); Mountain Grove (c) (medians
    -0.28/-0.23, 64% of NEX models significant, all agree on the decrease). Tampa, Santa Cruz: no change (descriptive).
- **H-A4b (Concord minus each vinifera, steady-cold): refuted** in Primorsky and Minusinsk against both cultivars, in
  every route, ensemble, scenario and period except ClimWIP Minusinsk/Riesling SSP5-8.5 ("(b), contrary").
- **H-A2b (WVI increase): Finger Lakes refuted** (robust decrease in both products, medians -21% and -22%);
  **Mountain Grove (c) no robust change** (conflicting; medians -7%/-8%).
- **H-B1 (snow effect dominates?):** Finger Lakes and Minusinsk: "snow effect dominates" (all screened models; S1 and
  S2 agree). Finger Lakes caveat: historical exposure ~0, so the air effect cannot be negative. Primorsky: not robust
  (75% of models). Mountain Grove: per-model only (Rule B). Tampa, Santa Cruz: no exposure.
- **Midwinter kill alongside** (screened medians, SSP2-4.5 2071-2100): Minusinsk Concord 0.99 -> 0.86, vinifera ~1.0
  -> ~1.0; Primorsky Concord 0.30 -> 0.13-0.15, Cabernet Sauvignon 0.87 -> 0.51-0.59, Riesling 0.72 -> 0.32-0.38.
- Sensitivities (LT10/LT90, direct route, UTC days, raw ERA5-Land, WAUS.2/Sunbelt, hybrids, uncovering dates,
  ensembles, masks, Project B variants) and secondary scenarios: docs/phase6b/decisions*.csv. The confirmatory verdicts
  hold across routes and ensembles; exceptions are listed in those files.

## 2026-10-14: error found in the S2 snow cross-check (H-B1); stopped

While diagnosing why S2 gives +26.8 days in Minusinsk against S1's +0.8 (read-only; `scripts/diag_s2_minusinsk.py`,
HadGEM3-GC31-LL, SSP2-4.5, 2071-2100):
- **The multiplicative quantile-delta step blows up for precipitation.** Future daily precipitation reaches 4.5e9
  mm/day (mean 1.5e6 mm/day; ERA5-Land maximum 88.6); 70,442 of 3.47 million cell-days exceed 10 x the ERA5-Land
  maximum, in all 317 cells. S2's future SWE is therefore meaningless (mean 3.3e9 kg m-2).
- Cause: `coldvine.qdm.delta_multiplicative` divides the model's future quantile by its historical quantile at each
  reference day's tau. The SSR threshold is the smallest positive value in the three series (1.8e-5 mm for HadGEM3,
  9e-14 for AWI), so dry-day quantiles are tiny random numbers; where a wet reference day falls at a tau that is dry in
  the model's historical run, the ratio is enormous. Model units are correct (mm/day; checked).
- **S1 snow (same function) is not blown up here** (max 300 kg m-2 vs ERA5-Land 351; no cell-day above 10 x the
  ERA5-Land maximum). Other regions and models were not checked.
- Consequence: every S2 number is invalid, so the H-B1 condition "S1 and S2 agree on sign" and the H-B1 verdicts are
  unreliable. Project A (temperature, additive) is unaffected.
- Also noted: with no snow, B3's coefficient on 30-day mean air temperature is negative in December and January
  (-0.12, -0.31), offset by the 7-day term; an extrapolation of the linear form outside most of the training data
  (12% of Nov-Apr cell-days have SWE < 3 kg m-2).
- Nothing was changed. RESULTS.md and figure (c) still contain S2-based statements and must not be used for H-B1
  until the PI decides how to proceed. The V. amurensis projections were not run.

### 2026-10-14: implementation correction of the multiplicative QDM (made after first results were seen; before any rerun)

PI's instruction: fix with published defaults only, fixed before any rerun, applied to every multiplicative QDM use
(S2 precipitation and S1 snow), all regions and models. Sources, as quoted:
- **ISIMIP3BASD 3.0.2** (Lange 2019; Zenodo record 7151476, `code/application_example.sh`, lines 27 and 63):
  `--lower-threshold .01,.0000011574,...` with variables `hurs,pr,...`, i.e. pr lower threshold 1.1574e-6 kg m-2 s-1
  = **0.1 mm/day**; bias_adjustment.py: "All values below this threshold are replaced by lower_bound in the end."
- **MBC 0.10-8** (Cannon; `R/MBC-QDM.R`, function QDM): `trace=0.05, trace.calc=0.5*trace, ... ratio.max=2,
  ratio.max.trace=10*trace`; zeros: `o.c[o.c < trace.calc] <- runif(..., min=epsilon, max=trace.calc)` (same for m.c,
  m.p); cap: `delta.m[(delta.m > ratio.max) & (approx.t.qmc.tmp < ratio.max.trace)] <- ratio.max`; and
  `mhat.p[mhat.p < trace] <- 0`.
Applied (`coldvine.qdm.delta_multiplicative`): precipitation trace 0.1 mm/day (ISIMIP3BASD) with MBC's rules relative
to it (trace.calc 0.05, cap 2 where the model's historical quantile < 1.0 mm/day); SWE: MBC's defaults as they are
(trace 0.05 kg m-2, trace.calc 0.025, cap 2 where the historical quantile < 0.5 kg m-2), since neither source sets a
snow threshold. The application to the reference series (tau from the reference day, the registered route) is
unchanged. `coldvine.snow.ssr_qm` (Rule B screening, historical quantile mapping without ratios) is not a
multiplicative QDM and is unchanged.
Superseded (buggy) S2 numbers, kept here only: Minusinsk S2 net +26.8 [+14.7, +38.6] days per winter; S2 snow effect
+10.2 [+7.7, +12.1]; Finger Lakes S2 snow +1.2 [+0.4, +9.8]; Primorsky S2 snow +18.1, net +8.7. Old S1 values are in
docs/phase6b/projB_effects.csv at commit dc0f025.

### 2026-10-17: PI review of RESULTS.md; post hoc checks (none registered; no analysis or verdict changed)

- **Figure (d) diagnostic (post hoc;** `scripts/posthoc_fig_d_by_region.py`, docs/phase6/posthoc_fig_d_bins.csv,
  docs/figures/posthoc_fig_d_by_region.png**).** Of the 184 site-seasons above +1 SD WVI, 140 are Minusinsk (false
  spring 14% of seasons) and 14 Primorsky (none); the pooled flattening mainly reflects region composition. Within
  regions: Finger Lakes rises (0.33-0.41 low bins, 0.63 at 1.0-1.5 SD); Minusinsk flat 0.08-0.17, 0.06 in its top bin
  (n 16); Mountain Grove falls 0.67 to 0.43 over its narrow range; Primorsky zero. Region-residualized bins rise, not
  monotonically (OLS slope +0.024 per SD, linear probability). H-A1 stays supported as registered.
- **H-A2a raw station (post hoc check).** MTN GROVE 2 N TMIN observation time 1700 through 1987, 0700 from 1988 (GHCN-D
  obs_time). Raw minus station-corrected DJF WVI: mean +1.04 °C (winters to 1987), +0.28 °C (from 1989). Raw Sen
  total (x74) within segments: -0.17 (1951-1987), -0.13 (1989-2025); station-corrected -0.04 and +0.05. Supports the
  PI's reading that the raw trend (-1.32) is inflated by the observation-time change.
- **Finger Lakes midwinter-kill plausibility (post hoc;** `scripts/posthoc_fl_midwinter_kill.py`,
  docs/phase6/posthoc_fl_midwinter_kill.csv**).** Sources read (text extracted from the PDFs where applicable):
  - OMAFRA, "Impacts of cold temperatures on wine grapes" (ontario.ca): single event in January 2004 in the Finger
    Lakes, citing "Martinson and White, 2004" (not read; secondary citation).
  - Cornell Chronicle, F. Crawford, 16 Jan 2007, "Sudden, deep cold snap could be lethal ...": 2004-05, -10 °F,
    75% of cold-sensitive crops (Riesling, Chardonnay, Pinot Noir) destroyed. Possibly the same event as above.
  - Finger Lakes Grape Program, 17 Apr 2014 (Walter-Peterson): refers to the Martinson and Wilsey survey of 2004.
  - Martinson, Walter-Peterson, Haggerty, "Winter Injury 2014 Wrap Up", FLGP newsletter 20 Aug 2014: January and early
    February 2014 lows; bud mortality 15-100% for vinifera in the Finger Lakes.
  - Walter-Peterson, FLGP 18 Mar 2015: end-February lows to -10 °F or lower; Riesling 31% primary-bud injury (8 sites).
  - FLGP quarterly report April-June 2022: January 2022 cold; most vinifera cultivars damaged; lows to -15 °F.
  Model (sites with predicted kill, of 4; Riesling / Cabernet Sauvignon): 2004 2/4, 2005 4/4, 2014 4/4, 2015 3/4,
  2022 3/4. Base rates: Riesling >= 3 sites in 5 of 26 seasons since 2000 (2005, 2011, 2014, 2015, 2022; no report
  found for 2011); Cabernet Sauvignon all 4 sites in 8 of 26. No record of injury-free winters, so false alarms are
  not countable.
- Kovács, Byers, Kaps, Saenz 2003, Am J Enol Vitic 54(1):8-14 (abstract read via Missouri State BearWorks): V.
  amurensis hybrids, southern Missouri, 2000/01; early budbreak, 37-93% of young shoots killed by spring frost (as
  confirmed earlier in this log). Hybrids, one season.
- RESULTS.md edits per the PI: untested-hardiness-model caveat first on every Primorsky/Minusinsk bud result; V.
  amurensis 41% Primorsky midwinter kill (baseline 0.408, docs/phase6b/amurensis_future_summary.csv) noted as not
  credible; H-B1 relative-change framing, Tampa/Santa Cruz "not applicable (no snow)"; grower bullet in the PI's
  wording; AI use section.

### 2026-10-17 (2): H-A1 leave-one-region-out and Primorsky separation (post hoc; decide nothing)

- `scripts/posthoc_ha1_loro.py`, docs/phase6/posthoc_ha1_loro.csv. Registered model refitted (ame_logit), WVI and MDST
  re-standardized over the remaining data. AME per SD (95% CI): all +0.068 (0.028, 0.108); without Finger Lakes +0.004
  (-0.050, 0.058); without Minusinsk +0.073 (0.031, 0.116); without Mountain Grove +0.075 (0.038, 0.113); without
  Primorsky +0.082 (0.034, 0.131).
- Primorsky: all 300 site-seasons have no false spring, so its fixed effect is not identified. The registered fit does
  not converge (statsmodels ConvergenceWarning, 35 iterations; suppressed by warnings.simplefilter("ignore") in
  historical_analyses.py); Primorsky coefficient -21.5 (-25.1 at maxiter 500), fitted p < 1e-10. zw coefficient
  0.51432 and SE 0.16371 at both; dropping Primorsky with the same standardization: 0.51432, SE 0.16385 (225 vs 300
  clusters), converged. The AME averages over all observations, Primorsky's 28.6% contributing about 0; averaged
  over the non-Primorsky observations, the same fit gives 0.0955. Registered result and verdict unchanged.
- RESULTS.md: grower bullet in the PI's numeric wording; Geneva explanation labelled "one possible explanation
  (untested)"; midwinter-kill definition; docs/RESULTS.pdf rendered (pandoc to HTML, Edge headless print).

### 2026-10-17/18: post hoc warning audit (no result changed)

Every analysis script with a global warnings filter (historical_analyses, make_figures, future_decisions,
amurensis_inventory, screening_rule_a, screening_rule_b, fit_amurensis, future_wvi, future_amurensis, future_projectA,
future_projectB) was rerun with the filter disabled (`scripts/posthoc_run_with_warnings.py`; counts per warning and
project call site in docs/audit/warnings_<script>.csv). Total rerun time about 40 h.
- historical_analyses: 21 ConvergenceWarnings (15 H-A1 ame_logit, 6 H-A4a ame_by_cultivar; site and area; primary and
  sensitivities); make_figures: the same H-A1 fit once. `scripts/posthoc_convergence_check.py`
  (docs/audit/convergence_historical_analyses.csv): in all 21 only C(region)[T.primorsky] diverges (Primorsky has no
  false spring); refitted to maxiter 5000, every other coefficient changes by <= 8e-8 and every SE by <= 2e-8.
- "Mean of empty slice": future_decisions (S2 medians where S2 cannot run, Tampa and Santa Cruz; written as NaN);
  screening_rule_b:48 and future_projectB:80 (daily mean of 6-hourly ERA5-Land SWE in cells with no data at any
  time, 11,323 per box in Tampa, Santa Cruz, Primorsky); future_projectB:135 (Nov-Apr winter-mean SWE: non-winter days
  set to NaN by design). None reaches a reported number.
- Other: xarray/pandas FutureWarnings (use_cftime, data_vars, concat sort), openpyxl extension notice, one numpy
  binary-size import notice. fit_amurensis: none.
- Outputs: every rerun reproduced the committed outputs byte for byte, except docs/phase6b/projB_effects.csv,
  projB_ddf.csv and projB_b3_validation.csv (same values; row order and number formatting differ; max numeric
  difference 0) and docs/phase6/interpretations.csv (the PI's hand-added H-A1 verdict line is not written by the
  script). Committed versions restored.
- Local np.errstate blocks in src/coldvine (chill, hardiness, hourly, meta, nyus1fit) reviewed: each handles a
  documented edge case (log of zero chill, exp overflow, masked divisions); none hides a failure.

### 2026-10-20: RESULTS.md final edits (PI)

Verdicts-table H-A1 cell; station-correction paragraph moved under the raw-ERA5-Land caveat; Bottom line added. The
PI's draft Bottom line was checked against docs/phase6b/decisions.csv, decisions_wvi.csv, decisions_hb1.csv and the
site outcomes; reworded where it overstated: (1) "only in the Finger Lakes" rests on post hoc checks, registered
H-A1 is supported; (2) primary analysis, SSP2-4.5 2071-2100: Primorsky Riesling NEX "robust increase" (+0.017;
ISIMIP conflicting), so "not projected to increase in any cold region" holds only relative to the SESOI (0.10);
(3) DJF WVI medians fall in all four cold regions but robustly only in Finger Lakes and Minusinsk (Primorsky ISIMIP
only; Mountain Grove conflicting); (4) "Concord not more exposed": the registered tests (H-A4a, H-A4b) concern
sensitivity to WVI and future change; historical false-spring frequency of Concord is above Cabernet Sauvignon's in
Finger Lakes (0.41 vs 0.39) and Mountain Grove (0.48 vs 0.42), below Riesling's; (5) H-B1: snow outweighs air in
Minusinsk (net +0.3 on 0.9, +35%, sign varies), near-cancellation only in Primorsky, zero baseline in Finger Lakes and
Mountain Grove; (6) Project B does not use the hardiness models, so the Russian-validity sentence is limited to buds.

### 2026-10-27: raw data moved off the local disk (no analysis change)

PI request. Deleted the ERA5-Land `_nc` extraction caches (17.7 GB; every cached item checked to have its source
zip). Moved all `data/raw/` folders (about 60 GB, 65,059 files) to the PI's personal OneDrive (`coldvine_raw`,
online-only; 1.1 TB free per the PI) with directory junctions left at the original paths. Checksums recorded before
the move and all re-verified through the junctions (data/RAW_MOVED_2026-10-27.sha256). Details in
data/DATA_SOURCES.md.
