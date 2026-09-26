# Preregistration (DRAFT, not yet posted)

**Title:** Winter temperature variability, false-spring risk and snow-insulated root-zone risk for cold-hardy
grapevines across six regions, 1950–2100
**Author:** Patrick Choi, University of South Florida (sole author).
**Status:** draft 2026-09-26. Methodological items to evaluate
decision before posting. To be registered on OSF **before any future-scenario climate data are examined.**
**Repository:** viti-gaps (git); this file's commit hash is recorded at registration.

---

## 0. What has and has not been examined before registration

Disclosed so that confirmatory and exploratory analyses can be told apart.

| Data | Examined? | Detail |
|---|---|---|
| ERA5-Land historical (1950–2026) | **Yes** | Finger Lakes hourly 2 m temperature (full record) and one test year of daily statistics; Minusinsk and other regions downloading. Used for methods checks (UTC-vs-local days, CDS validation) and the pilot below. |
| GCM **historical** runs 1985–2014 (NEX-GDDP-CMIP6, ISIMIP3b; 5 models) | **Yes** | Finger Lakes, Minusinsk, Primorsky: winter-variability pilot (DATA_PLAN.md, 2026-09-26). |
| GHCN-Daily stations | **Yes** | 12 stations (configs/stations.yaml): day-window detection and winter metrics 1986–2014. |
| GCM **future** runs (any SSP, 2015–2100) | **Essentially no** | Two access tests only: (1) 2026-09-24, one year (2050) of NEX ACCESS-CM2 SSP2-4.5 tasmax, Finger Lakes box, **annual mean printed (18.4 °C)**; (2) 2026-09-24, ISIMIP3b GFDL-ESM4 SSP5-8.5 tasmax 2015–2020 cut-out, **format only inspected** (grid, calendar, file size), no statistics. Both files were deleted. No other future data downloaded. |
| ERA5-Land **historical change in winter metrics** (Finger Lakes) | **Yes, incidentally** | 2026-09-26, during the day-definition stationarity check (section 5), the script also printed the change in each metric between 1951–1987 and 1988–2025 for the Finger Lakes box mean. **WVI (DJF SD of day-to-day Tmin changes) fell by 0.49 °C**; mean Tmin rose 1.66 °C; DJF days with Tmax > 5 °C rose by 5.1. This bears directly on H-A2 for the Finger Lakes, **so H-A2 cannot be treated as confirmatory for that region.** See the [PI] note under H-A2. |
| Hardiness/budbreak model outputs | No | Not yet implemented (Phase 4). |

## 1. Research questions

- **Project A (the Amur grape paradox, reframed 2026-09-26):** Does false-spring risk for
  cold-hardy grapevines depend on winter temperature *variability* (steady vs fluctuating winters) beyond mean
  winter temperature? Has variability changed since 1950? Will warming make fluctuating winters (and false
  springs) more common, especially in regions that are steadily cold today?
- **Project B (the snow paradox):** For buried ("covered") vines, warming reduces cold but may also thin the
  insulating snow cover. Where and when does each effect dominate the root-zone lethal-frost exposure?

Background and closest prior work: NOVELTY_REPORT.md (e.g. Kovács et al. 2003, doi:10.5344/ajev.2003.54.1.8;
Ferguson et al. 2014, doi:10.5344/ajev.2013.13098; Campos-Arguedas et al. 2026, doi:10.1111/nph.71074).

## 2. Hypotheses

Directional where theory gives a direction; two-sided where it does not.

- **H-A1 (spatial):** Across grid cells and winters (1950–2025, ERA5-Land), false-spring frequency for the
  stand-in cold-hardy hybrids **increases with the winter-variability index (WVI)**, controlling for mean
  dormant-season temperature (MDST).
- **H-A2 (historical trend):** WVI has **increased** 1950–2025 in the currently fluctuating regions (Mountain
  Grove, Finger Lakes). Tested in all six regions; directional prediction only for those two. **[PI]** confirm.
  **Note:** the Finger Lakes outcome was seen before registration (section 0). Options: (a) keep H-A2 as
  written, confirmatory for Mountain Grove only, and label Finger Lakes as exploratory; (b) make H-A2 wholly
  descriptive; (c) drop the directional prediction. Changing the direction now would be HARKing, so it is not
  offered.
- **H-A3 (future):** Relative to 1985–2014, the frequency of midwinter warm spells (and false-spring frequency)
  **increases** by 2041–2070 and 2071–2100 under SSP2-4.5 and SSP5-8.5 in the **currently steady-cold regions
  (Primorsky, Minusinsk)**. Other regions: two-sided (reported, not hypothesised).
- **H-B1 (two-sided):** For buried vines, the future change in root-zone lethal-frost exposure is decomposed
  into an **air-temperature effect** and a **snow-insulation effect** (section 6). Primary question: in which
  regions, periods and scenarios does the snow-insulation effect **outweigh** the air-temperature effect
  (net exposure does not decrease)? No directional prediction is made.

## 3. Variables (operational definitions)

All daily values are computed from hourly ERA5-Land in **local standard time** (fixed UTC offset, no daylight
saving; configs/regions.yaml) unless stated otherwise (section 5).

| Name | Definition | Notes |
|---|---|---|
| WVI (primary) | SD of day-to-day changes in daily Tmin over DJF, per winter | `vitigaps.winter.winter_metrics` (`sd_dtmin`) |
| Warm days / warm spells (secondary; central to H-A3) | DJF days with Tmax above a threshold; runs of ≥ 3 such days | **[PI] threshold:** 5 °C gives ~0 days per winter in Minusinsk and Primorsky (pilot), so it cannot detect change there. Options: (a) thaw days, Tmax > 0 °C, everywhere; (b) region-relative, e.g. Tmax above the 1985–2014 DJF 90th percentile of Tmax at each cell; (c) both, with (b) primary. Decide before registration. |
| MDST | mean daily temperature 1 Nov–30 Apr | as in Campos-Arguedas et al. 2026 (abstract) |
| Cold-hardiness / budbreak | NYUS.1 model (Kovaleski et al. 2023, doi:10.1016/j.agrformet.2023.109324), implemented from the paper; stand-in hybrid parameters | frozen in a **registration amendment before any future data are examined** (Phase 4) |
| False-spring event | after predicted budbreak, a day with Tmin below the predicted hardiness | final form and threshold sensitivity fixed in the same amendment |
| Root-zone exposure | winter days with daily **minimum** soil temperature below a lethal threshold at the root depth of a buried vine | depth/layer, burial-mound adjustment (candidate: Wang Jing et al. 2022) and thresholds (candidate: Gale & Moyer 2017, vinifera) **[PI]**; all unverified in PARAM_SOURCES.md |
| Elevation mask | Minusinsk: cells with ETOPO1 cell-mean elevation > 500 m excluded | PI decision 2026-09-26 |

## 4. Data and periods

- **Historical:** ERA5-Land hourly (CDS time-series product), 1950–2025, six regions (configs/regions.yaml).
  **Known limitation (found before registration):** against GHCN-Daily stations on matched day windows, ERA5-Land is
  too warm and too smooth in basins and valleys (Minusinsk: mean DJF Tmin +2.2 to +3.4 °C, day-to-day SD −22 to −39%;
  Ussuriysk valley +2.9 °C), and close at upland stations. Historical results are therefore also reported at the
  stations (section 9). **[PI]:** decide whether to adjust ERA5-Land to stations (e.g. quantile mapping per region)
  before the confirmatory analysis, or to report ERA5-Land-based and station-based results side by side.
  Baseline for change: **1985–2014**. Independent check: GHCN-Daily stations (configs/stations.yaml).
- **Futures:** 2041–2070 and 2071–2100, SSP2-4.5 and SSP5-8.5.
  - **Project A ensemble: [PI]** (NEX-GDDP-CMIP6 broad ensemble vs ISIMIP3b). Evidence so far (DATA_PLAN.md, update 2):
    neither product matches the stations on all winter metrics, and the two differ systematically: NEX has more variability
    and colder extremes, ISIMIP less variability. Candidate registered choice: **both products as two pre-specified
    ensembles, with conclusions requiring agreement between them** (structural uncertainty), rather than picking one.
  - **Project B:** the five models with daily `snw` and `tsl` in both SSPs (AWI-ESM-1-REcoM, HadGEM3-GC31-LL,
    IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL), plus bias-adjusted temperature and precipitation for the snow
    model (S2).

## 5. Day definitions (PI item 4, with the refinement proposed 2026-09-26)

- All **historical** analysis uses local-standard-time days.
- **Model-vs-reference comparisons** use each product's native days (UTC for CMIP6 and ISIMIP3b; see
  DATA_PLAN.md), comparing like with like. Stations use their detected observation window.
- **Futures are expressed as each model's change relative to its own 1985–2014 run.**
  - *Level and threshold metrics* (e.g. false-spring frequency, root-zone exposure): the model's quantile
    changes are applied to the local-day ERA5-Land daily series (QDM; Cannon et al. 2015,
    doi:10.1175/JCLI-D-14-00754.1), and metrics are recomputed on local days.
  - *Sequencing/variability metrics* (WVI, warm spells): computed within each model on its own days, and the
    change reported (absolute and relative).
- **Check (confirmatory, before futures):** in ERA5-Land, the local-minus-UTC difference in each metric must be
  the same in 1950–1987 as in 1988–2025 (within its sampling uncertainty). If not, the day definition does not
  cancel in changes, and this is reported as a limitation. **[PI]** confirm the refinement.

## 6. Analysis plan

- **H-A1:** mixed-effects regression of annual false-spring frequency on standardized WVI and MDST, random
  intercept for region, cell-clustered robust SEs; 1950–2025, all cells (Minusinsk masked).
- **H-A2:** Sen's slope with a modified Mann–Kendall test for autocorrelated series (Hamed & Rao 1998,
  doi:10.1016/S0022-1694(97)00125-X), on the region-mean WVI per winter.
- **H-A3:** per model, region, scenario and period: change in warm-spell frequency and false-spring frequency.
  Ensemble summary: median change and **model agreement on sign**.
- **H-B1:** B3 (DATA_PLAN.md 4b): soil temperature learned from ERA5-Land as a function of air temperature and
  snow, applied to future air temperature and snow. The snow source is S1 (each model's `snw`, QDM + SSR
  adjusted to ERA5-Land; Vrac et al. 2016, doi:10.1002/2015JD024511), with S2 (degree-day snow model) as the
  cross-check. Decomposition by counterfactuals: exposure(future air, historical snow) − exposure(historical)
  = air effect; exposure(historical air, future snow) − exposure(historical) = snow effect; total from
  (future air, future snow).

## 7. Model screening (PI item 5; fixed before any future data are examined)

Basis in published practice: screening should remove only clearly unrealistic models for the region and
variables of interest (McSweeney et al. 2015, doi:10.1007/s00382-014-2418-8). Skill-based culling beyond that
often does not improve regional results, and the multi-model mean tends to beat single models (Pierce et al.
2009, doi:10.1073/pnas.0900094106). Performance-and-independence weighting is a recognised refinement
(Knutti et al. 2017, doi:10.1002/2016GL072012; Brunner et al. 2020, doi:10.5194/esd-11-995-2020), so it is used
here **as a sensitivity analysis, not the primary result.**

**Rule A (Project A, per region):**
1. For each model, compute the 1985–2014 DJF metrics used in the analysis (WVI, warm days, coldest night,
   mean Tmin) on its native days at the region's cells.
2. **Reference envelope:** the range spanned by the independent references on the same day definition
   (stations translated to UTC days; ERA5-Land UTC days; the product's own reference where available),
   widened on each side by 2 × the standard error of a 30-winter mean (interannual SD / √30, from the
   references).
3. A model is **excluded from that region's primary ensemble if ≥ 2 of the 4 metrics lie outside the
   envelope**. It is still reported separately.
4. The unscreened ensemble and a performance-and-independence-weighted ensemble are reported as
   sensitivity analyses.

**Rule B (Project B, after QDM + SSR):**
1. **Plausibility:** a model is excluded for a region if it does not produce a continuous winter snow cover in
   ≥ 50% of 1985–2014 winters where ERA5-Land does, or vice versa.
2. **Envelope:** snow-season onset, melt date, duration and peak snow water equivalent are compared with an
   envelope built as in Rule A, from ERA5-Land and GHCN-Daily station snow depth (SNWD) where available. Exclude
   if ≥ 2 of the 4 metrics lie outside it.
3. If fewer than 3 of the 5 models remain in a region, results are reported per model without ensemble
   statistics.
- Background on CMIP6 snow skill: CMIP6 represents Northern Hemisphere snow-extent climatology better than
  CMIP5, but with large inter-model spread in trends (Mudryk et al. 2020, doi:10.5194/tc-14-2495-2020).
- **[PI]** confirm the "≥ 2 of 4" rule, the 2 × SE widening and the 50% plausibility cut.

## 8. Decision criteria (support vs refutation)

Likelihood language follows IPCC calibrated terms (Mastrandrea et al. 2011, doi:10.1007/s10584-011-0178-6):
"likely" means ≥ 66% of (screened) models agree on the sign.

| Hypothesis | Supported if | Refuted if | Otherwise |
|---|---|---|---|
| H-A1 | WVI coefficient > 0, 95% CI excludes 0, **and** standardized effect ≥ SESOI | 95% CI lies entirely below SESOI | inconclusive |
| H-A2 | Sen's slope > 0 and modified MK p < 0.05 in **both** Mountain Grove and Finger Lakes | slope ≤ 0 with 95% CI excluding the SESOI trend in either | inconclusive |
| H-A3 | in a steady-cold region: ≥ 66% of models project an increase **and** median change ≥ SESOI | ≥ 66% project a decrease, or median change within ±SESOI | inconclusive |
| H-B1 | (descriptive) "snow effect dominates" where snow effect > −(air effect) in ≥ 66% of models **and** S1 and S2 agree on sign | - | reported as "not robust" |

**SESOI (smallest effect size of interest) [PI]:** proposed defaults are a standardized coefficient of 0.2 for
H-A1; for H-A2 a trend of 0.1 °C per decade in WVI; for H-A3 +1 false-spring event per decade (region
mean). These are judgement calls to be fixed before registration.

Multiple testing: H-A2 is tested for 2 regions (directional) and reported descriptively for 4. H-A3 covers
2 regions × 2 scenarios × 2 periods. Holm correction is applied within each hypothesis family.

## 9. Sensitivity and robustness analyses (pre-specified)

- **Frost threshold:** false-spring index across a range of damage thresholds (brief requirement).
- **Day definition:** UTC days throughout.
- **Ensemble:** NEX vs ISIMIP3b; unscreened vs screened vs weighted.
- **Mask:** Minusinsk mask off; mask at 400 and 600 m.
- **Station reference:** repeating the historical findings at GHCN-Daily stations where available.
- **Project B:** S1 vs S2 snow; alternative root thresholds and depths.

## 10. Deviations

Any change after registration is logged in RESEARCH_LOG.md with date and reason, and reported as a deviation.
Analyses not listed here are labelled exploratory.
