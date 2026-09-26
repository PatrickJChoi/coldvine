# Data plan (Phase 3)

## ▶ Update 2 (2026-09-26, later): day definitions, stations, Minusinsk and Primorsky pilots

**Day definitions of the future products.** CMIP6 daily files use 00–24 UTC model days (MPI-ESM1-2-HR
`time_bnds` 0–1 day; CF default UTC). NEX and ISIMIP inherit their day-to-day sequence from these. **ISIMIP's
reference W5E5 is on UTC days, tested empirically:** its day-to-day changes match ERA5-Land hours aggregated
at offset 0 (Tmax r = 0.949 over 2 cells, 1981–1990) better than on local days (0.885).
**NEX's reference GMFD is also on UTC days** (tested 2026-09-26; year 2000, 106 GMFD cells in
all six regions): in 138 of 212 cell × variable cases the best offset is within 2 h of UTC, in **none** within
2 h of local time, although local offsets span −8 to +10 h. Example: Primorsky Tmin r = 0.55 on UTC days vs
−0.08 on local days. GMFD's own metadata says Tmax/Tmin come from 6-hourly NCEP–NCAR reanalysis temperature
interpolated to 3-hourly. Its day-to-day changes match ERA5-Land only weakly in Minusinsk (r 0.43–0.63), which
matters little for NEX because BCSD maps only the distribution, not the sequence. Both tests:
`scripts/reference_day_definition.py`, `docs/phase3/{gmfd,w5e5}_day_definition_{test,summary}.csv`.
**So all future-product days (model, NEX, ISIMIP) are UTC days.**

**GHCN-Daily stations, DJF 1986–2014** (`scripts/station_compare.py`; windows detected per station and
decade; full tables `docs/phase3/stations_*`). "ERA5-L" = ERA5-Land on the station's own window;
NEX/ISIMIP = the 5 models at the cell containing the station, compared with the station translated to UTC days.

| Region (stations) | ERA5-L vs station: day-to-day SD of Tmin | ERA5-L vs station: mean Tmin | NEX vs station (UTC) | ISIMIP vs station (UTC) |
|---|---|---|---|---|
| Finger Lakes (4) | 8–18% lower | +0.2 to +1.0 °C | SD close (5.4–5.6 vs 5.0–6.2) | SD lower (4.6–5.0) |
| Minusinsk (4) | **22–39% lower** | **+2.2 to +3.4 °C** | SD close; **coldest night 6–9 °C too cold** | SD lower; extremes closer |
| Primorsky valley (Timiryazevskij) | 23% lower | **+2.9 °C** | **7.0 °C too warm** (mean Tmin) | **7.7 °C too warm** |
| Primorsky uplands (2) | similar | within 1 °C | **SD 41–55% too high**; coldest 5–6 °C too cold | close |

**Box-level pilots (5 models, DJF 1986–2014; Minusinsk masked ≤ 500 m):**

| | ERA5-Land UTC: day-to-day SD / coldest night | ISIMIP | NEX |
|---|---|---|---|
| Minusinsk | 4.27 °C / −33.4 °C | 4.67–5.26 / −37.7 to −42.0 | 6.08–6.98 / −40.5 to −46.8 |
| Primorsky* | 3.38 / −26.4 | 3.15–3.35 / −23.0 to −24.2 | 3.55–4.73 / −25.3 to −27.9 |

\*The Primorsky box includes sea; ERA5-Land has no sea cells, while the GCM products' coastal cells appear to be
included. So box means are not like for like until the ERA5-Land land–sea mask is applied to the GCM grids
(to do).

**What this means for the ensemble decision.**
1. ERA5-Land is not a neutral reference in basins and valleys (warm, damped).
2. Neither NEX nor ISIMIP matches the stations on every metric, and they err in opposite directions on
   variability. ISIMIP's closeness to ERA5-Land is partly shared lineage (W5E5 ← ERA5).
3. With futures expressed as each model's change against its own historical run, level biases
   matter less than whether variability *changes* are credible.
4. **Suggested registered design:** carry **both** products as pre-specified ensembles and require
   conclusions to hold in both. Use station-based results as the historical anchor where ERA5-Land is known to
   be biased.

---

## ▶ Update 2026-09-26: route changed, pilot results (supersedes sections 2 and 6 where they conflict)

**ERA5-Land route: the hourly *time-series* product, tiled.** `reanalysis-era5-land-timeseries` returns the
hourly record for a box and date range (1950-01-02 to 2026-09-21). Cost = variables × grid points
(limit 500), independent of the date range. It fails for boxes larger than **1° × 1°**, so each region is
split into ≤1°×1° tiles (`vitigaps.fetch.tiles`): **15 requests for all six regions × 5 variables**
(2 m temperature, snow depth, soil temperature levels 1–3). We compute local-standard-time daily max/min/mean
(including the soil daily minima) from the hours ourselves.
- **Measured:** Finger Lakes, 2 m temperature, full record, 2 tiles: **214 s end to end, 414 MB**
  (4.35 B/value, uncompressed float32).
- **Validated:** our local-day daily maxima equal the CDS daily-statistics product (`time_zone=utc-05:00`)
  for **all 365 days × 150 cells of 1985** (max difference 0.0001 K). On UTC days they differ on 21% of days
  (up to 10.9 K). So the fast route gives exactly the same numbers as the slow one.
- **Daily-statistics route rejected:** 1 variable × 1 statistic × 1 year per request is the maximum; one
  such request took **~22 min**; its jobs ran one at a time → 4,104 requests ≈ weeks.
- **Full download ≈ 15 GB** (≈15.6 GB at the measured 4.35 B/value; ≈14 GB if Tampa and Santa Cruz get
  2 m temperature only, since they have no snow season). **Over the 1 GB threshold, so it needs your
  approval.** Estimated time ~1–2 h, limited by download speed.

**Future product (pilot, Finger Lakes, 5 models, DJF 1986–2014, `docs/phase3/pilot_winter_*.csv`,
figure `docs/phase3/pilot_winter_variability.png`):**

| | Day-to-day SD of Tmin (°C) | SD of daily Tmin (°C) | Coldest night (°C) |
|---|---|---|---|
| ERA5-Land, local days | 4.43 | 5.81 | −21.1 |
| ERA5-Land, UTC days | 4.78 | 5.85 | −21.1 |
| ISIMIP3b, 5 models | 4.54 – 5.04 (mean 4.75) | 5.71 – 6.21 | −20.2 to −23.3 |
| NEX-GDDP-CMIP6, same 5 models | **5.22 – 5.78 (mean 5.47)** | **6.27 – 7.11** | **−22.4 to −25.1** |

**ISIMIP3b reproduces ERA5-Land's winter day-to-day variability closely (its mean matches ERA5-Land on UTC
days, which suggests W5E5 uses UTC days). NEX inflates it by ~15–25% and makes the coldest nights 1–4 °C
colder.** For a project about winter variability that's a disqualifying bias for NEX's *levels*; changes
within each NEX model may still be usable. **Recommendation:** use ISIMIP3b (12 models with SSP2-4.5 and
SSP5-8.5) as the primary Project A ensemble, with NEX's broad ensemble as a sensitivity check on *change
signals* only. Before deciding, repeat this pilot for one Russian region (cheap: ~0.5 GB).

---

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
| Licence | **CC0** for all NEX-GDDP-CMIP6 outputs since Sept 2022 (NASA tech note, section 0; older file metadata still says CC-BY-SA) | **CC0 1.0**; terms ask for credit and "strongly encourage" offering co-authorship to data providers |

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
| NEX-GDDP-CMIP6 v2.0 (NASA) | tasmax, tasmin | hist 1985–2014; SSP2-4.5, SSP5-8.5 2041–2100 | 0.25° | 0.57 GB (5 models) | ~9,000 (small) | none (public THREDDS) | CC0 (since Sept 2022, NASA tech note) |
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

---

# Additions 2026-09-26 (Phase 3 decisions and updates)

## 3b. Model sets

**Project A: temperature only, broad NEX-GDDP-CMIP6 ensemble.** All models with tasmax + tasmin for
historical, SSP2-4.5 and SSP5-8.5 (31 of 35, S3 listing 2026-09-24), minus **GFDL-CM4_gr2** (the same model
as GFDL-CM4 on a second grid, i.e. a duplicate): **30 models, one run each** (runs as listed in the S3 check,
e.g. r1i1p1f1; UKESM1-0-LL r1i1p1f2; HadGEM3-GC31-LL r1i1p1f3).
- Models from the same institution share code and are not independent (by name: ACCESS-CM2/ACCESS-ESM1-5,
  CMCC-CM2-SR5/CMCC-ESM2, CNRM-CM6-1/CNRM-ESM2-1, EC-Earth3/EC-Earth3-Veg-LR, GFDL-CM4/GFDL-ESM4,
  INM-CM4-8/INM-CM5-0, MIROC6/MIROC-ES2L, MPI-ESM1-2-HR/LR, NorESM2-LM/MM; there are also cross-institution
  links not checked here). Suggest reporting the full ensemble and a one-per-institution subset as a
  sensitivity check.
- Cost: 30 models × 6 regions × 2 variables × 150 years (1985–2014 + 2 SSPs × 2041–2100) = **54,000 NCSS
  requests**, measured **~6 s each** (pilot) → ~90 h sequential, **~23 h with 4 parallel workers**; ~3.4 GB.
  Files are stored as one whole-globe day per chunk (`_ChunkSizes 1, 600, 1440`), so reading directly from
  S3 would move far more data than the server-side subset.

**Project B: the five models with daily snow water equivalent (`snw`) and soil temperature (`tsl`) in both
SSPs:** AWI-ESM-1-REcoM, HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL.
- Raw `snw`, `tsl` from ESGF (OPeNDAP subset). Bias-adjusted air temperature is available from NEX for four of
  them; **AWI-ESM-1-REcoM is not in NEX or ISIMIP**, so its temperature would need our own bias adjustment
  against ERA5-Land (same method as below).
- The five overlap the Project A ensemble in four models (HadGEM3-GC31-LL, IPSL-CM6A-LR, MPI-ESM1-2-LR,
  UKESM1-0-LL), which lets us check that Project B's temperature futures are typical of the broad ensemble.

## 4b. B3: where the future snow comes from, and how its bias is handled

B3 learns, from ERA5-Land, how soil temperature at each level (daily minimum and mean) depends on air
temperature and snow. It then applies that relation to future air temperature and future snow. So B3 needs a
future snow series. Proposed:

**S1 (primary): each Project B model's own daily snow water equivalent (`snw`), bias-adjusted to ERA5-Land.**
1. *Reference:* ERA5-Land snow water equivalent (and depth, density), 1985–2014, per 0.1° cell. **Caveat:**
   ERA5-Land's snow is modelled, not observed. Per the CDS page, "observations are not directly used in the
   production of ERA5-Land"; they act only through the ERA5 atmospheric forcing (Muñoz-Sabater et al. 2021,
   *Earth Syst Sci Data* 13:4349–4383, doi:10.5194/essd-13-4349-2021). **ERA5-Land snow must itself be
   checked against station snow records in Phase 5**, especially in Siberia.
2. *Method:* **quantile delta mapping (QDM)**, per model, calendar month and ERA5-Land cell (using the model
   cell that contains it). QDM keeps each model's projected *relative* change in every quantile while mapping
   its historical distribution onto ERA5-Land's (Cannon, Sobie & Murdock 2015, *J Climate* 28:6938–6959,
   doi:10.1175/JCLI-D-14-00754.1). Multiplicative form, because snow water equivalent is non-negative.
3. *Snow-free days:* snow is zero-inflated, and QDM alone mishandles the zeros (i.e. snow-season timing).
   Use **singularity stochastic removal (SSR)** before and after mapping (Vrac, Noël & Vautard 2016,
   *J Geophys Res Atmos* 121:5237–5258, doi:10.1002/2015JD024511), so changes in how often there is snow
   (later onset, earlier melt) are carried through.
4. *Why snow water equivalent, not depth:* only one model publishes daily snow depth (MIROC6). B3 will use
   water equivalent as its snow predictor. If depth is needed (insulation depends on depth and density), convert with
   ERA5-Land's monthly density climatology. That assumes snow density doesn't change, which is flagged as an assumption.
5. *What bias adjustment cannot fix:* a model whose historical snow season is badly wrong (much too short, or
   missing warm-spell melt), and the coarse model grid. **Screening rule, to be fixed before looking at the
   futures:** compare each adjusted model's historical snow season (onset, melt date, duration, peak water
   equivalent) with ERA5-Land. A model outside an agreed tolerance is dropped, or reported separately.

**S2 (cross-check): a simple degree-day snow model** driven by bias-adjusted daily air temperature and
precipitation (NEX `pr`, or ISIMIP `prsn` + `tas`), calibrated on ERA5-Land 1985–2014. It works for any
model with bias-adjusted inputs, but assumes the calibrated melt rates still hold in a warmer climate. If S1
and S2 disagree on the *direction* of change for a region, we report that as uncertainty rather than pick one.

**B3's own validation:** hold out whole winters, and in particular train on snowy winters and test on
low-snow winters, since the future is the low-snow case. **B1 cross-check:** each model's raw `tsl`
(delta-adjusted) should agree with B3 on the direction of change.

## 5b. UTC vs local days: measured

`scripts/utc_vs_local_days.py`: hourly ERA5-Land 2 m temperature, 1985–2014, the cell nearest each site
(via Open-Meteo), aggregated to daily max/min twice from the same hours. Table: mean (local − UTC) per year,
with the local-day mean for scale (full table: `docs/phase3/utc_vs_local_summary.csv`).

| Index | Finger Lakes (−5) | Mountain Grove (−6) | Santa Cruz (−8) | Tampa (−5) | Minusinsk (+7) | Primorsky (+10) |
|---|---|---|---|---|---|---|
| GDD (°C·d) | −50 (of 1563) | −43 (of 2182) | −66 (of 1758) | −10 (of 3385) | +11 (of 1033) | +3 (of 1014) |
| Huglin | −43 | −40 | −67 | −6 | +11 | 0 |
| Coldest night of winter | 0 | 0 | 0 | 0 | 0 | 0 |
| Nights ≤ −20 °C per winter | +0.3 (of 2.1) | 0 | 0 | 0 | **−3.9 (of 46.9)** | −0.5 (of 1.7) |
| Day-to-day SD of Tmin, DJF (°C) | **−0.38 (of 4.7)** | **−0.40 (of 3.9)** | −0.24 (of 1.9) | −0.29 (of 3.4) | **+0.31 (of 4.9)** | **+0.34 (of 3.0)** |
| DJF days Tmax > 5 °C | −0.9 (of 23) | −2.7 (of 53) | 0 | 0 | 0 | +0.1 |
| Apr–May frost nights | +0.3 (of 5.5) | +0.1 | 0 | 0 | −1.2 (of 22) | +0.5 (of 5.9) |
| Last spring frost (day of year) | 0 | 0 | 0 | 0 | +0.9 | +1.0 |

**Reading:** the day definition barely matters for seasonal heat sums (≤ 4%), not at all for the absolute
winter minimum, and ≤ 1 day for last spring frost. **It matters for day-to-day variability (7–13%) and for
cold-threshold counts (Minusinsk nights ≤ −20 °C: 8%)**, which are exactly Project A's reframed quantity and
Project B's cold metric. Two consequences:
- Historical and future data must share one day definition, or the "change" will contain a definition
  artefact of this size.
- Bias adjustment by quantile mapping corrects *distributions*, not day-to-day sequencing. So adjusting
  UTC-day futures to local-day ERA5-Land would **not** fully remove the variability difference. The cleaner
  options are **(a)** compute *all* variability metrics from UTC days (historical ERA5-Land too), keeping
  local days only for metrics shown to be insensitive; or **(b)** use local days throughout and treat the
  futures' day definition as an extra uncertainty. Evaluated options; adopted (a) for
  variability metrics.

Caveats: one cell per region, 30 years. The Finger Lakes box-level comparison from the Copernicus data will
confirm or adjust these numbers.

**5b addendum: box level (Finger Lakes, all 150 ERA5-Land cells, 1985–2014, time-series data;
`docs/phase3/utc_vs_local_finger_lakes_box.csv`).** Local − UTC, mean over cells (range across cells):
GDD −45 °C·d, −3.5% (−50 to −42); coldest night 0; last spring frost 0 days; **DJF day-to-day SD of Tmin
−0.36 °C, −7.7% (−0.44 to −0.22)**; **Apr–May frost nights +0.74, +7%**; nights ≤ −20 °C +0.32 (+10% of a
small base, 3.2 per winter). This confirms the single-cell result, with the same sign in every cell.
