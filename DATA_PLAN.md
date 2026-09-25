# Data plan (Phase 3)

Date: 2026-09-24. Nothing larger than two small test cut-outs (72 kB and 4.4 MB, since deleted) has been
downloaded. Sizes come from `scripts/estimate_data_sizes.py` (inputs: `configs/regions.yaml`; results:
`docs/phase3/size_estimates.csv`). Byte-per-value figures are measured where marked, otherwise stated
upper bounds.

## Recommendation in one paragraph

Get the **historical data from the Copernicus ERA5-Land *daily statistics* product**. It computes daily
min/max in each region's **local standard time on the server** (`time_zone` option). That's about
**0.74 GB** for all six regions, against 7–14 GB if we download hourly data and aggregate it ourselves.
For **future climate**, run a **small pilot of both bias-adjusted products** (NASA NEX-GDDP-CMIP6 and
ISIMIP3b) for the same 5 models and one region. Then pick the one that best reproduces ERA5-Land's
**winter day-to-day variability**, the quantity Project A now hinges on. Neither future product contains
snow depth or soil temperature, so **Project B needs a method decision** (section 4) before its future
data can be fetched.

---

## 1. Regions (draft boxes: please approve or edit `configs/regions.yaml`)

Site coordinates from the Open-Meteo geocoder; UTC offsets are each zone's *standard* offset from the IANA
time-zone database (no daylight saving). Russia has no DST, so its offsets are constant.

| Region | Site (lat, lon) | Box N, W, S, E | Local standard time | ERA5-Land cells (0.1°) |
|---|---|---|---|---|
| Tampa, FL | 27.95, −82.46 | 28.5, −83.0, 27.5, −82.0 | UTC−5 | 121 |
| Finger Lakes, NY (Ithaca) | 42.44, −76.50 | 43.0, −77.5, 42.0, −76.0 | UTC−5 | 176 |
| Santa Cruz Mountains, CA | 37.44, −122.14 (Palo Alto) | 37.5, −122.4, 36.9, −121.8 | UTC−8 | 49 |
| Primorsky Krai (Vladivostok) | 43.11, 131.87 | 44.5, 131.0, 42.5, 133.0 | UTC+10 | 441 |
| Minusinsk Basin | 53.70, 91.71 | 54.5, 90.5, 53.0, 93.0 | UTC+7 | 416 |
| Mountain Grove, MO | 37.13, −92.26 | 37.6, −92.8, 36.6, −91.8 | UTC−6 | 121 |

Checked with the geocoder: the Finger Lakes box contains Keuka, Seneca and Cayuga lakes, Penn Yan and Geneva;
the Santa Cruz box contains Saratoga and Los Gatos; the Primorsky box contains Ussuriysk. **The Minusinsk box
is a first guess** and should be refined with a basin outline or elevation mask.

## 2. Historical: ERA5-Land, 1950–2025

### Variables

| Variable (CDS name) | Daily statistic | Why | Project |
|---|---|---|---|
| `2m_temperature` | daily maximum | Tmax: indices, hardiness models | A, all |
| `2m_temperature` | daily minimum | Tmin: frost, hardiness, chill | A, all |
| `snow_depth` | daily mean | snow insulation | B |
| `soil_temperature_level_1` (0–7 cm) | daily mean | root-zone temperature (brief) | B |
| `soil_temperature_level_2` (7–28 cm) | daily mean | root-zone temperature (brief) | B |
| *optional:* soil levels 1–2 | daily **minimum** | lethal thresholds are about the coldest moment, not the daily mean | B |
| *optional:* `soil_temperature_level_3` (28–100 cm) | daily mean | buried vines' roots sit partly below 28 cm | B |
| `land_sea_mask`, `geopotential` (static, hourly product) | one time step | mask sea cells; elevation | all |

**Caveat for any write-up:** ERA5-Land has **no true daily max/min temperature variables**. Both routes below take
the highest and lowest of the 24 hourly (instantaneous) values, which can slightly understate the real
extremes.

### How to obtain local standard time: the options

| Option | How | Download (6 regions) | Requests | Pros | Cons |
|---|---|---|---|---|---|
| **A. CDS daily-statistics product** (`derived-era5-land-daily-statistics`) | Server computes daily min/max/mean from **all hourly values** (`frequency=1_hourly`) in the requested offset (`time_zone=utc-05:00`, `utc+10:00`, ...). Offsets UTC−12 to UTC+14 in whole hours; all six regions are whole-hour. | **~0.74 GB** core (+0.44 GB optional soil stats) | **2,280** (limit: 1 variable-statistic × 1 year per request) | Smallest; exactly the day definition we want; no aggregation code to validate | Many small requests; only min/max/mean, so no hours-below-threshold |
| B. Hourly product (`reanalysis-era5-land`), aggregate ourselves | Download hourly t2m, snow depth, soil L1–L2; shift to local standard time; aggregate | **~7.1 GB** GRIB / **~14.1 GB** NetCDF | 1,368 (GRIB, 4 months × 4 vars) / 2,736 (NetCDF, 2 months) | Full control; enables **frost-duration metrics** (hours below a threshold), which Phase 4 may want for false-spring damage | 10–19× larger; our own aggregation must be tested |
| C. Open-Meteo archive API | Point API, per grid cell, with a `timezone` parameter | small per cell | ~1 call per cell (1,324 cells) | No account | Third-party redistribution; rate limits; fixed-offset support unverified. Fine for spot checks, not for the main dataset |

**Recommendation: A.** If Phase 4 wants frost *duration*, add **hourly 2 m temperature only, for spring
months only** (roughly March–June), a fraction of option B's size, as a separate later request.

**Measured 2026-09-25:** one request (t2m daily maximum, January 2001, Finger Lakes box, `utc-05:00`)
took **188 s** end to end (mostly queue) and returned **35.6 kB** for 16 × 11 = 176 cells × 31 days (6.5 B/value,
mostly file header; a full-year request should approach the 4 B/value assumed below). **At ~3 min per request, the
2,280 requests of option A would take ~5 days one after another**, so requests must run in parallel within the CDS
per-user limits (to be measured in the pilot). The file uses `valid_time`/`latitude`/`longitude`, K, and an
extra `number` coordinate, all of which `climate.load_scenario` already handles.

Request limits and costs were read from the public CDS costing endpoint (2026-09-24). The bounding box does not
change the cost; days × variables does. ERA5-Land hourly NetCDF costs twice GRIB. **Real byte sizes
need your account to measure.** The figures assume 4 bytes per value uncompressed, so they are upper bounds.
The pilot will measure them.

## 3. Future: bias-adjusted daily CMIP6

Brief: at least 5 models × SSP2-4.5 and SSP5-8.5, for 2041–2070 and 2071–2100. Plus the models' **historical
1985–2014**, to check them against ERA5-Land.

| | **NASA NEX-GDDP-CMIP6 (v2.0)** | **ISIMIP3b** |
|---|---|---|
| Resolution | 0.25° | 0.5° (1–16 cells per box; **Santa Cruz = 1 cell**) |
| Models with tasmax+tasmin for hist, SSP2-4.5, SSP5-8.5 | **31 of 35** (checked on AWS S3 listing) | **12** (5 primary + 7 "secondary"; SSP2-4.5 only in the secondary tier) |
| Bias adjustment / reference | BCSD (Thrasher et al. 2012, per file metadata); reference = Princeton GMFD | ISIMIP3b method; reference = W5E5 |
| Variables | tas, tasmax, tasmin, pr, hurs, huss, rlds, rsds, sfcWind: **no snow, no soil** | tas, tasmax, tasmin, pr, **prsn (snowfall)**, ps, hurs, huss, rlds, rsds, sfcwind: **no snow depth, no soil** |
| Calendar | **model's own**: proleptic_gregorian (e.g. ACCESS-CM2, MPI-ESM1-2-HR, MRI-ESM2-0), **365_day** (CanESM5, NorESM2-MM), **360_day** (UKESM1-0-LL) | proleptic_gregorian (checked on one cut-out) |
| Longitudes | 0–360 (needs converting) | −180–180 |
| Access | No account. Server-side subset (NASA THREDDS NetCDF Subset Service). **Tested:** 1 year, Finger Lakes box = 72 kB | No account. Server-side `cutout_bbox` jobs (ISIMIP files API). **Tested:** 6 years, Finger Lakes box, done in ~31 s, 4.4 MB |
| Size, 5 models, tasmax+tasmin, hist 1985–2014 + 2 SSPs × 2041–2100, 6 regions | **~0.57 GB**, ~9,000 small requests (one per file-year) | **~6.7 GB** (overhead of ~2 kB per day from the product's per-day compression, not data) |
| Licence | per model in file metadata (e.g. ACCESS-CM2: CC-BY-SA 4.0) | **CC0 1.0**; terms ask for credit and "strongly encourage" offering co-authorship to data providers |

**Suggested model set: GFDL-ESM4, IPSL-CM6A-LR, MPI-ESM1-2-HR, MRI-ESM2-0, UKESM1-0-LL** (ISIMIP3b's 5 primary
models). All five are complete in both products, and all five also publish raw daily snow water equivalent
(relevant to section 4), so one model set works across all data sources.

**Pilot before choosing (my recommendation):** Finger Lakes only, the 5 models, historical 1985–2014, from
both products (~15 MB NEX + ~220 MB ISIMIP). Compare with ERA5-Land on winter mean, **day-to-day variability**
and the frequency of midwinter warm spells. Bias adjustment can change daily variability, and variability is
what the reframed Project A measures.

## 4. Project B futures: snow depth and soil temperature are not in any bias-adjusted product

What exists (ESGF search, DKRZ index, 2026-09-24; federation coverage may be incomplete):

| Raw CMIP6 daily variable | Models, SSP2-4.5 / SSP5-8.5 | Notes |
|---|---|---|
| `snd` snow depth | **1 / 1** (MIROC6) | |
| `snw` snow water equivalent | 19 / 20 | includes all 5 suggested models |
| `tsl` soil temperature by layer (Eday) | 8 / 8 | only **IPSL-CM6A-LR and UKESM1-0-LL** of the suggested 5 |

These are raw model output: not bias-adjusted, coarse (~100–250 km, i.e. 1 cell per region), with soil layers
that differ by model. Whole files are **2.4–9.8 GiB per model-scenario for `tsl`** (0.1–0.4 GiB for `snw`); all
offer OPeNDAP, so subsetting to our boxes should make them tiny.

Options:

| Option | Idea | For | Against |
|---|---|---|---|
| B1. Raw `snw` + `tsl` | Use model snow and soil temperature directly, delta-adjusted to ERA5-Land | Physically consistent inside each model | Exactly 5 models have both in both scenarios (AWI-ESM-1-REcoM, HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL): the bare minimum, and only 2 overlap the suggested set; coarse; model soil schemes differ from ERA5-Land |
| B2. Model it ourselves | Drive a snow model (degree-day) + soil heat model with bias-adjusted tas and prsn (ISIMIP3b) or pr (NEX), calibrated and validated on ERA5-Land | ≥5 models; consistent with Project A's inputs | Most work; a new modelling component that reviewers will scrutinise |
| B3. Empirical transfer | Learn the soil-temperature ~ (air temperature, snow) relation from ERA5-Land per region; apply to future air temperature + snow (from B1's `snw` or B2's snow model) | Moderate work; calibrated on our reference | Assumes the relation holds in a warmer climate |
| B4. Delta change | Shift the ERA5-Land series by each model's monthly change in snow and soil temperature | Simplest | Ignores changes in variability, and variability is the core of both projects |

My suggestion is **B3, with B1 as a cross-check**. But this is a change to the scientific method, so it's your call.
The Wang Jing et al. 2022 burial trial (PARAM_SOURCES.md) would then calibrate the mound adjustment on top.

## 5. Day-definition mismatch

Historical data will use **local standard time days** (your decision). The future products' daily
max/min are bias-adjusted to references built from global reanalyses (GMFD for NEX, W5E5 for ISIMIP).
I **have not yet confirmed** those references' day definition, but global products are normally **UTC days**.
If so, future days would be offset from historical days by 5–10 hours (10 h at Vladivostok, 7 h at Minusinsk).

| Option | Effect |
|---|---|
| (i) Accept and document | Simple; small bias in daily Tmin/Tmax assignment, largest in Primorsky and Minusinsk |
| (ii) Re-adjust the futures ourselves to local-time ERA5-Land (quantile mapping on the 1985–2014 overlap) | Futures consistent with the historical record, and also downscaled to 0.1°. Adds a method step to validate |

I will check the references' documentation first; if they are UTC, I'd suggest (ii).

## 6. Summary table (brief: sources, variables, sizes, access)

| Source | Variables | Period | Resolution | Size (6 regions) | Requests | Access / what's needed | Licence |
|---|---|---|---|---|---|---|---|
| ERA5-Land daily statistics (CDS) | t2m max/min; snow depth; soil T L1–L2 (daily mean) | 1950–2025 | 0.1° | **0.74 GB** (+0.44 GB optional) | 2,280 | **Free CDS account (you create), accept the dataset licence on the CDS website (you), personal API token**; Python `cdsapi` | CC-BY 4.0 |
| ERA5-Land hourly (CDS), statics only | land-sea mask, geopotential | 1 time step | 0.1° | < 1 MB | 1 | same | CC-BY 4.0 |
| NEX-GDDP-CMIP6 v2.0 (NASA) | tasmax, tasmin | hist 1985–2014; SSP2-4.5, SSP5-8.5 2041–2100 | 0.25° | 0.57 GB (5 models) | ~9,000 (small) | none (public THREDDS) | per model (e.g. CC-BY-SA 4.0) |
| ISIMIP3b | tasmax, tasmin (+ tas, pr, prsn if B2/B3) | same | 0.5° | 6.7 GB (+10 GB) | ~1,000 cut-out jobs | none (public files API) | CC0 1.0, credit requested |
| Raw CMIP6 (ESGF) | snw, tsl (if B1/B3) | same | ~1–2.5° | small via OPeNDAP; whole files 2.4–9.8 GiB (tsl) per model-scenario | per file | none for search; download terms per data node (**to check**) | per model |

Anything above 1 GB (ISIMIP full, hourly ERA5-Land, whole raw files) needs your approval first (Rule 3).

## 7. Proposed order

1. ~~CDS account, licence, token~~ **Done 2026-09-25** (created account; CC-BY licence accepted and token saved to `%USERPROFILE%\.cdsapirc`; authentication verified).
2. **Pilot, Finger Lakes:** ERA5-Land daily statistics for 1985–2014 (~40 MB; measures real sizes and request
   times), plus the NEX and ISIMIP historical pilots (~240 MB). Compare winter variability.
3. With your model and product choice: full ERA5-Land download (0.74 GB) and the chosen future product.
4. Project B future data once you choose among B1–B4.

Every download is logged in `data/DATA_SOURCES.md` with its request, date and size.
