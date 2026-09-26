# Preregistration (DRAFT, not yet posted)

**Title:** Winter temperature variability, false-spring risk and snow-insulated root-zone risk for cold-hardy
grapevines across six regions, 1950–2100
**Author:** Patrick Choi, University of South Florida (sole author).
**Status:** draft. Methodological items evaluated in `docs/prereg_PI_items.md`. To be registered on OSF **before any future-scenario climate data
are examined.**
**Repository:** viti-gaps (git); this file's commit hash is recorded at registration.

---

## 0. What has and has not been examined before registration

Disclosed so that confirmatory and exploratory analyses can be told apart.

| Data | Examined? | Detail |
|---|---|---|
| ERA5-Land historical (1950–2026) | **Partly** | Downloaded for all six regions (hourly 2 m temperature, snow depth, soil temperature layers 1–3); integrity checks only (file completeness, missing cells). Used so far: Finger Lakes 2 m temperature (full record) for methods checks; 1985–2014 winter-metric **levels** in the Finger Lakes, Minusinsk and Primorsky boxes and at 11 station cells (pilot); day-to-day changes in year 2000 in all six regions (GMFD day-definition test) and 1981–1990 in the Finger Lakes (W5E5 test). **No historical trends or period changes have been computed for any region except the Finger Lakes incident below.** Snow and soil variables: not yet examined. |
| GCM **historical** runs 1985–2014 (NEX-GDDP-CMIP6, ISIMIP3b; 5 models) | **Yes** | Finger Lakes, Minusinsk, Primorsky: winter-metric levels (pilot; DATA_PLAN.md update 2). Re-run 2026-09-26 to add thaw days. |
| GHCN-Daily stations | **Yes** | 12 stations (configs/stations.yaml): day-window detection and winter-metric levels 1986–2014. |
| Reference datasets (GMFD, W5E5) | **Yes, narrowly** | Day-definition tests only (correlation of day-to-day changes with ERA5-Land): GMFD year 2000, W5E5 1981–1990 Finger Lakes. |
| Russian soil-temperature stations | **Station list only** | Metadata of the Tran et al. 2024 compilation (names, coordinates, depths); no values. |
| GCM **future** runs (any SSP, 2015–2100) | **Essentially no** | Two access tests only: (1) 2026-09-24, one year (2050) of NEX ACCESS-CM2 SSP2-4.5 tasmax, Finger Lakes box, **annual mean printed (18.4 °C)**; (2) 2026-09-24, ISIMIP3b GFDL-ESM4 SSP5-8.5 tasmax 2015–2020 cut-out, **format only inspected** (grid, calendar, file size), no statistics. Both files were deleted. No other future data downloaded. |
| ERA5-Land **historical change in winter metrics** (Finger Lakes) | **Yes, incidentally** | 2026-09-26, during the day-definition stationarity check (section 5), the script also printed the change in each metric between 1951–1987 and 1988–2025 for the Finger Lakes box mean. **WVI (DJF SD of day-to-day Tmin changes) fell by 0.49 °C**; mean Tmin rose 1.66 °C; DJF days with Tmax > 5 °C rose by 5.1. **PI decision 2026-09-26: the Finger Lakes historical WVI result is disclosed and non-confirmatory; H-A2 keeps its original direction and is tested confirmatorily only on unseen data** (section 2). |
| Hardiness/budbreak model outputs (false-spring events) | **No** | Not yet implemented (Phase 4). No false-spring frequency has been computed for any region or period. |
| Choice of screening thresholds (section 7) | - | The widening, "≥ 2 of 4" and the station-corrected reference were proposed after the historical pilot biases above were seen, but before the screening preview (`scripts/screening_preview.py`, 2026-09-26) was run. The **shared-bias clause and the minimum ensemble of 5 were proposed after the preview**, which showed 4 of 5 pilot NEX models failing in Minusinsk on a bias common to the product. Historical data only; disclosed because the pilot informs which models pass. |

## 1. Research questions

- **Project A (the Amur grape paradox, reframed 2026-09-26):** For cold-hardy grapevines grown
  **uncovered**, how often do false springs occur (buds deacclimate and are then hit by frost below their
  predicted hardiness), and how does this depend on winter temperature *variability* (steady vs fluctuating
  winters) beyond mean winter temperature? Will warming make false springs more common, especially in regions
  that are steadily cold today? **Primary outcome: false-spring frequency. Secondary: winter variability
  (WVI) and thaw days** (PI decision 2026-09-26). Assumption: vines are simulated uncovered in every region,
  including Minusinsk where commercial vines are buried; Project A asks where *uncovered* cold-hardy vines would
  face false springs. **[PI]** confirm.
- **Project B (the snow paradox):** For buried ("covered") vines, warming reduces cold but may also thin the
  insulating snow cover. Where and when does each effect dominate the root-zone lethal-frost exposure?

## 1b. Background: does warming make mid-latitude winters more or less variable?

Closest prior work on the vines: NOVELTY_REPORT.md (e.g. Kovács et al. 2003, doi:10.5344/ajev.2003.54.1.8;
Ferguson et al. 2014, doi:10.5344/ajev.2013.13098; Campos-Arguedas et al. 2026, doi:10.1111/nph.71074).

On winter temperature variability, the published evidence mostly points to a **decrease** with warming at
northern mid- to high latitudes:

- **Observations.** Day-to-day temperature variability decreased in the Northern Hemisphere over the 20th
  century, using station data from the United States, China and the former Soviet Union (Karl et al. 1995,
  doi:10.1038/377217a0). Sub-seasonal cold-season temperature variability decreased significantly over the
  mid- to high-latitude Northern Hemisphere in recent decades, partly because northerly winds and cold days
  warmed faster than southerly winds and warm days (Screen 2014, doi:10.1038/nclimate2268).
- **Physics and models.** Polar amplification weakens the equator-to-pole temperature gradient, so winds carry
  smaller temperature contrasts and synoptic temperature variance falls, especially in winter; CMIP5 shows this
  in the northern mid-latitudes, and near-surface temperature fluctuations are close to Gaussian, so changes in
  mean and variance account for changes in extremes (Schneider et al. 2015, doi:10.1175/JCLI-D-14-00632.1).
  Winter variability decreases in the mid-latitudes robustly across CMIP5, largely through thermal advection
  (Holmes et al. 2016, doi:10.1175/JCLI-D-14-00735.1). The decrease appears even when Arctic amplification is
  suppressed in models, and Arctic amplification enlarges it (Dai & Deng 2021, doi:10.1175/JCLI-D-20-0514.1).
  Regional warming patterns shape both variance and skewness changes, so skewness also matters for cold and
  warm extremes (Tamarin-Brodsky et al. 2020, doi:10.1038/s41561-020-0576-3).
- **Competing view.** Arctic change has been proposed to make mid-latitude weather more extreme through the
  jet stream, storm tracks and planetary waves, but with large uncertainty (Cohen et al. 2014 review,
  doi:10.1038/ngeo2234). A reported trend towards a wavier circulation in autumn and winter has since
  reversed, and model experiments with a weaker temperature gradient show no increase in wave amplitude
  (Blackport & Screen 2020, doi:10.1126/sciadv.aay2880).
- **False springs need not follow variance.** False-spring risk depends on when buds lose hardiness relative to
  the last frosts, not only on variability. Cold-origin genotypes deacclimate faster and are more exposed in
  warmer environments (Ferguson et al. 2014). Late-spring frost risk in 1959–2017 decreased in North America but
  increased in Europe and Asia (Zohner et al. 2020, doi:10.1073/pnas.1920816117). Simple false-spring indices
  can miss species and regional detail (Chamberlain et al. 2019, doi:10.1111/gcb.14642).

**Implication for this study.** The prevailing expectation is that WVI *decreases* with warming, which is the
opposite of H-A2's direction. H-A2 keeps its original direction (PI decision 2026-09-26), so it is a test
against the prevailing expectation; a refutation would agree with this literature. The primary outcome,
false-spring frequency, can rise even where variability falls.

## 2. Hypotheses

Directional where stated; two-sided otherwise. "Confirmatory" tests use only data not examined before
registration (section 0).

- **H-A1 (primary relation; historical, confirmatory):** Across cells and winters (1950–2025, ERA5-Land),
  the probability of a false spring for the stand-in cold-hardy hybrids **increases with WVI**, controlling for
  mean dormant-season temperature (MDST). (No false-spring outcome has been computed yet.)
- **H-A2 (secondary; WVI trend; direction as originally registered):** WVI **increases** in the currently
  fluctuating regions.
  - **H-A2a (historical, 1950–2025): confirmatory for Mountain Grove only.** Finger Lakes: result already seen
    (section 0), **reported as disclosed and non-confirmatory.** Other regions: descriptive.
  - **H-A2b (future): confirmatory.** WVI increases by 2041–2070 and 2071–2100 relative to each model's
    1985–2014 run, under SSP2-4.5 and SSP5-8.5, in Mountain Grove and the Finger Lakes (future runs unseen).
    **[PI]** confirm that this is the intended reading of "confirmatory tests only on unseen data (other
    regions, future runs)".
- **H-A3 (primary; future, confirmatory):** Relative to 1985–2014, **false-spring frequency increases** by
  2041–2070 and 2071–2100 under SSP2-4.5 and SSP5-8.5 in the **currently steady-cold regions (Primorsky,
  Minusinsk)**. Other regions: two-sided (reported, not hypothesised). Secondary, descriptive: change in thaw
  days in all regions.
- **H-B1 (two-sided):** For buried vines, the future change in root-zone lethal-frost exposure is decomposed
  into an **air-temperature effect** and a **snow-insulation effect** (section 6). Primary question: in which
  regions, periods and scenarios does the snow-insulation effect **outweigh** the air-temperature effect
  (net exposure does not decrease)? No directional prediction is made.

## 3. Variables (operational definitions)

All daily values are computed from hourly ERA5-Land in **local standard time** (fixed UTC offset, no daylight
saving; configs/regions.yaml) unless stated otherwise (section 5).

| Name | Definition | Notes |
|---|---|---|
| **False-spring event (primary)** | Within a dormant season, after **deacclimation onset** (the day after the season's maximum predicted bud hardiness, i.e. its most negative LT50): (i) before predicted budbreak, a day with Tmin below the predicted bud LT50; or (ii) after predicted budbreak, within a post-budbreak window, a day with Tmin below a green-tissue damage threshold. Consecutive event days count as one event. | Model, cultivar parameters, season start, post-budbreak window and the green-tissue threshold are fixed in a **registration amendment before any future data are examined** (Phase 4); values only from opened sources (PARAM_SOURCES.md). Candidate model: NYUS.1 (Kovaleski et al. 2023, doi:10.1016/j.agrformet.2023.109324; parameters published for Concord, Cabernet Sauvignon and Riesling). **[PI]** details in `docs/prereg_PI_items.md`. |
| **False-spring frequency (FSF)** | Share of dormant seasons with ≥ 1 false-spring event (an annual probability). Secondary summary: events per season. | |
| WVI (secondary) | SD of day-to-day changes in daily Tmin over DJF, per winter | `vitigaps.winter.winter_metrics` (`sd_dtmin`) |
| Thaw days (secondary) | DJF days with Tmax > 0 °C | `thaw_days`; PI decision 2026-09-26 |
| Warm spells, percentile (sensitivity only) | DJF days with Tmax above the cell's 1985–2014 DJF 90th percentile of Tmax; runs of ≥ 3 such days | PI decision 2026-09-26 |
| MDST | mean daily temperature 1 Nov–30 Apr | as in Campos-Arguedas et al. 2026 (abstract) |
| Root-zone exposure | winter days with daily **minimum** soil temperature below a lethal threshold at the root depth of a buried vine | depth/layer, burial-mound adjustment (candidate: Wang Jing et al. 2022) and thresholds (candidate: Gale & Moyer 2017, vinifera) **[PI]**; all unverified in PARAM_SOURCES.md |
| Elevation mask | Minusinsk: cells with ETOPO1 cell-mean elevation > 500 m excluded | PI decision 2026-09-26 |

## 4. Data and periods

- **Historical:** ERA5-Land hourly (CDS time-series product), 1950–2025, six regions (configs/regions.yaml).
  Baseline for change: **1985–2014**.
  - **Known limitation (found before registration):** against GHCN-Daily stations on matched day windows,
    ERA5-Land is too warm and too smooth in basins and valleys (Minusinsk: mean DJF Tmin +2.2 to +3.4 °C,
    day-to-day SD −22 to −39%; Ussuriysk valley +2.9 °C), and close at upland stations.
  - **PI decision 2026-09-26: no adjustment.** ERA5-Land and station results are reported **side by side**.
    **Stations anchor site-level claims**; ERA5-Land is used for maps and area summaries, with the known
    bias flagged on every such result.
  - GHCN-Daily stations: configs/stations.yaml (Finger Lakes, Minusinsk, Primorsky). Stations for Mountain
    Grove, Tampa and Santa Cruz Mountains are added before the confirmatory analysis (needed for the
    site-level anchor, especially for H-A2a in Mountain Grove).
  - Soil-temperature validation (Project B, Phase 5): Russian station soil temperature (RIHMI-WDC data, via the
    Tran et al. 2024 compilation, doi:10.6084/m9.figshare.24136167, CC BY 4.0), **observed values only**
    (flag 1): the compilation's gap-fills were reconstructed from ERA5-Land and would make the check circular.
    In winter these are single daily readings near 14:00 local time at 20, 40 and 80 cm, not daily minima.
- **Futures:** 2041–2070 and 2071–2100, SSP2-4.5 and SSP5-8.5.
  - **Project A: both products as two pre-specified ensembles (PI decision 2026-09-26):** NEX-GDDP-CMIP6
    (30 models with tasmax/tasmin for historical, SSP2-4.5 and SSP5-8.5) and ISIMIP3b (12 models: 5 primary,
    7 secondary). **Conclusions must hold in both** (definition in section 8).
  - **Project B:** the five models with daily `snw` and `tsl` in both SSPs (AWI-ESM-1-REcoM, HadGEM3-GC31-LL,
    IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL), plus bias-adjusted temperature and precipitation for the snow
    model (S2).

## 5. Day definitions (PI item 4, with the refinement proposed 2026-09-26)

- **Tested:** all future-product days are UTC days: raw CMIP6 daily output (time bounds), ISIMIP3b's reference
  W5E5 and NEX's reference GMFD (both tested empirically against hourly ERA5-Land in 2026-09;
  `scripts/reference_day_definition.py`).
- All **historical** analysis uses local-standard-time days.
- **Model-vs-reference comparisons** use each product's native days (UTC), comparing like with like. Stations
  use their detected observation window.
- **Futures are expressed as each model's change relative to its own 1985–2014 run.**
  - *Level and threshold metrics* (false-spring frequency, thaw days, root-zone exposure): the model's quantile
    changes are applied to the local-day ERA5-Land daily series (QDM; Cannon et al. 2015,
    doi:10.1175/JCLI-D-14-00754.1), and metrics are recomputed on local days.
  - *Sequencing/variability metrics* (WVI, warm spells): computed within each model on its own days, and the
    change reported (absolute and relative).
  - *False springs, direct route (sensitivity):* because QDM keeps the historical day-to-day sequence, the
    hardiness model is also run on each product's own bias-adjusted daily series (UTC days), and the change
    against the same model's historical run is reported. This route carries projected changes in sequencing;
    the QDM route (primary) carries a realistic baseline.
  - **[PI]** confirm this refinement.
- **Check (confirmatory, before futures):** in ERA5-Land, the local-minus-UTC difference in each metric must be
  the same in 1950–1987 as in 1988–2025 (within its sampling uncertainty). Done for the Finger Lakes (changes
  0.02–0.14, all |z| < 1.6); repeated for all regions before futures. If it fails anywhere, the day definition
  does not cancel in changes there, and this is reported as a limitation.

## 6. Analysis plan

- **H-A1:** logistic mixed model of false-spring occurrence per cell and season on standardized WVI and MDST,
  with a random intercept for region; standard errors clustered by region × season, because neighbouring cells
  share the same weather in a given season. Effect reported as the average change in false-spring probability
  per 1 SD of WVI. Repeated at stations (site-level anchor). **[PI]** confirm model and clustering.
- **H-A2a:** Sen's slope with a modified Mann–Kendall test for autocorrelated series (Hamed & Rao 1998,
  doi:10.1016/S0022-1694(97)00125-X) on the region-mean WVI per winter, 1950–2025 (ERA5-Land), and at
  stations where records allow.
- **H-A2b, H-A3:** per model, region, scenario and period, the change in the 30-winter mean against the model's
  own 1985–2014 run; per product, the AR6 robustness classification and the "hold" rule of section 8.
- **H-B1:** B3 (DATA_PLAN.md 4b): soil temperature learned from ERA5-Land as a function of air temperature and
  snow, applied to future air temperature and snow. The snow source is S1 (each model's `snw`, QDM + SSR
  adjusted to ERA5-Land; Vrac et al. 2016, doi:10.1002/2015JD024511), with S2 (degree-day snow model) as the
  cross-check. Decomposition by counterfactuals: exposure(future air, historical snow) − exposure(historical)
  = air effect; exposure(historical air, future snow) − exposure(historical) = snow effect; total from
  (future air, future snow).

## 7. Model screening (fixed before any future data are examined)

Basis in published practice: screening should remove only clearly unrealistic models for the region and
variables of interest (McSweeney et al. 2015, doi:10.1007/s00382-014-2418-8). Skill-based culling beyond that
often does not improve regional results, and the multi-model mean tends to beat single models (Pierce et al.
2009, doi:10.1073/pnas.0900094106). Performance-and-independence weighting is a recognised refinement
(Knutti et al. 2017, doi:10.1002/2016GL072012; Brunner et al. 2020, doi:10.5194/esd-11-995-2020), so it is used
here **as a sensitivity analysis, not the primary result.**

**Rule A (Project A, per region and product):**
1. For each model, compute four 1985–2014 DJF metrics on its native (UTC) days over the region's land cells:
   **WVI, thaw days, coldest night, mean Tmin.**
2. **Reference envelope:** the range spanned by two references on UTC days: (a) ERA5-Land; (b) ERA5-Land
   corrected by the region's stations (the mean station-minus-ERA5-Land difference on matched windows, as a
   ratio for WVI). Widened on each side by **1.96 × √2 × σ / √30**, where σ is the interannual SD of the metric
   in ERA5-Land (the 95% range for the difference of two independent 30-winter means). The products' own
   references (GMFD, W5E5) are **not** used: each product matches its reference in the historical period by
   construction, which would make the check circular. Regions without stations use (a) only.
3. A model is **excluded from that region's primary ensemble if ≥ 2 of the 4 metrics lie outside the
   envelope**. It is still reported separately.
4. **Shared product bias:** if a metric lies outside the envelope for ≥ 80% of a product's models in a region,
   it is reported as a limitation of that product there and is not counted towards excluding individual
   models in that region. Results of the direct false-spring route (section 9) are flagged for that product and
   region.
5. **Minimum ensemble:** if fewer than 5 of a product's models remain in a region, that product's results
   there are reported per model only, and conclusions for that region cannot "hold" (section 8).
6. The unscreened ensemble and a performance-and-independence-weighted ensemble are reported as
   sensitivity analyses.
- **[PI]** confirm "≥ 2 of 4", the 1.96 × √2 widening, the station-corrected reference, the shared-bias clause
  and the minimum of 5. Preview on the historical pilot: `docs/prereg_PI_items.md` item 3.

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
- **[PI]** confirm the 50% plausibility cut and the minimum of 3 models.

## 8. Decision criteria (support vs refutation)

**Robustness of a projected change within one product (IPCC AR6, Approach C; Gutiérrez et al. 2021,
doi:10.1017/9781009157896.021, Cross-Chapter Box Atlas.1).** For each model, the change Δ (future 30-winter mean
minus the model's own 1985–2014 mean) is **significant** if |Δ| > γ = √(2/30) × 1.645 × σ, where σ is the
interannual SD of the metric in the model's linearly detrended 1985–2014 run (AR6's approximation for 20-year
periods, adapted to our 30-year periods). Per product:
- **robust increase / decrease:** ≥ 66% of models show a significant change **and** ≥ 80% of models agree on
  the sign;
- **conflicting:** ≥ 66% significant but < 80% agree on the sign;
- **no robust change:** < 66% significant.
AR6 does not use a 66% sign-agreement rule because it would communicate weak confidence; the previous draft's
"≥ 66% agree on sign" is replaced by this rule. With 12 ISIMIP models, 80% means 10 of 12; with 30 NEX models,
24 of 30.

**When a conclusion "holds" (PI decision 2026-09-26: conclusions must hold in both products).** A projected
change holds if **both** NEX and ISIMIP classify it as a robust change in the **same direction** **and** the
ensemble-median change is at least the SESOI in both. It is **product-dependent** if one product shows a robust
change and the other does not, or they disagree in direction; this is reported as structural uncertainty and no
conclusion is drawn.

| Hypothesis | Supported if | Refuted if | Otherwise |
|---|---|---|---|
| H-A1 | ERA5-Land: average change in false-spring probability per 1 SD of WVI > 0, 95% CI excludes 0, **and** estimate ≥ SESOI; stations: same sign | 95% CI lies entirely below SESOI (equivalence; Lakens et al. 2018, doi:10.1177/2515245918770963) | inconclusive |
| H-A2a (Mountain Grove) | Sen's slope > 0, modified MK p < 0.05, and total change ≥ SESOI; station trend of the same sign | slope ≤ 0 with the 95% CI of the total change excluding +SESOI | inconclusive |
| H-A2b | the increase **holds** (both products) in a region | a robust decrease in both products, or no robust change in both with both medians within ±SESOI | product-dependent / inconclusive |
| H-A3 | the increase in FSF **holds** (both products) in a steady-cold region | a robust decrease in both, or no robust change in both with both medians within ±SESOI | product-dependent / inconclusive |
| H-B1 | (descriptive) "snow effect dominates" where snow effect > −(air effect) in ≥ 80% of the screened models **and** S1 and S2 agree on sign | - | reported as "not robust" |

**SESOI (smallest effect size of interest) [PI]** (recommendations and reasoning in `docs/prereg_PI_items.md`):
- FSF change (H-A3) and FSF relation (H-A1): **0.10** in annual probability for a projected change (one more
  affected season per decade); **0.05** per 1 SD of WVI for H-A1.
- WVI (H-A2a, H-A2b): **5% of the 1985–2014 mean WVI** (total change over 1950–2025 for H-A2a; period change
  for H-A2b).

Multiple testing: H-A1 is one test and H-A2a is one confirmatory test (Mountain Grove). H-A2b and H-A3 use the
ensemble decision rule above, not p-values, across 2 regions × 2 scenarios × 2 periods; all cells of that
design are reported, and a hypothesis counts as supported in a region only if it holds in both periods under
both scenarios, or the pattern is described as partial.

## 9. Sensitivity and robustness analyses (pre-specified)

- **Frost threshold:** false-spring frequency with LT10 and LT90 instead of LT50 (brief requirement: a range of
  damage thresholds).
- **False-spring route:** direct route (hardiness model on each product's own daily series) vs the primary QDM
  route (section 5); agreement or disagreement is reported for every region, scenario and period.
- **Warm spells:** percentile-based warm spells instead of thaw days.
- **Day definition:** UTC days throughout.
- **Ensemble:** unscreened vs screened vs weighted; and the **matched-model subset** (the ISIMIP models that are
  also in NEX, run through both products), which separates the choice of models from the bias-adjustment
  method.
- **Mask:** Minusinsk mask off; mask at 400 and 600 m.
- **Station reference:** repeating the historical findings at GHCN-Daily stations (site-level anchor).
- **Project B:** S1 vs S2 snow; alternative root thresholds and depths.

## 10. Deviations

Any change after registration is logged in RESEARCH_LOG.md with date and reason, and reported as a deviation.
Analyses not listed here are labelled exploratory.
