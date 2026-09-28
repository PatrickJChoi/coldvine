# Preregistration

**Title:** Winter temperature variability, false-spring risk and snow-insulated root-zone risk for cold-hardy
grapevines across six regions, 1950–2100
**Author:** Patrick Choi, University of South Florida (sole author).
**Status:** final draft (revision 5), 2026-09-28, incorporating all of the author's decisions of 2026-09-26 to
2026-09-28, for the author's full reading before posting. To be registered on OSF **before any future-scenario
climate data are examined.**
**Repository:** viti-gaps (git); this file's commit hash is recorded at registration.

---

## 0. What has and has not been examined before registration

Disclosed so that confirmatory and exploratory analyses can be told apart.

| Data | Examined? | Detail |
|---|---|---|
| ERA5-Land historical (1950–2026) | **Partly** | Downloaded for all six regions (hourly 2 m temperature, snow depth, soil temperature layers 1–3); integrity checks only (file completeness, missing cells). Used so far: Finger Lakes 2 m temperature (full record) for methods checks; 1985–2014 winter-metric **levels** in the Finger Lakes, Minusinsk and Primorsky boxes and at 24 station cells; day-to-day changes in year 2000 in all six regions (GMFD day-definition test) and 1981–1990 in the Finger Lakes (W5E5 test). **No historical trends or period changes have been computed for any region except the Finger Lakes incident below.** Snow and soil variables: not yet examined. |
| GCM **historical** runs 1985–2014 (NEX-GDDP-CMIP6, ISIMIP3b; 5 models) | **Yes** | Finger Lakes, Minusinsk, Primorsky: winter-metric levels (pilot; DATA_PLAN.md update 2), including thaw days. |
| GHCN-Daily stations | **Yes** | 24 stations, 4 per region (configs/stations.yaml): day-window detection and 1986–2014 winter-metric levels against ERA5-Land. The 12 stations for Mountain Grove, Tampa and the Santa Cruz Mountains were added on 2026-09-27; for them, levels only, no trends. |
| Reference datasets (GMFD, W5E5) | **Yes, narrowly** | Day-definition tests only (correlation of day-to-day changes with ERA5-Land): GMFD year 2000, W5E5 1981–1990 Finger Lakes. |
| Russian soil-temperature stations | **Coverage only** | Observed values (flag 1) for 25 stations extracted from the Tran et al. 2024 compilation on 2026-09-27; only the number of observed days per depth was computed. No temperature values examined. |
| GCM **future** runs (any SSP, 2015–2100) | **Essentially no** | Two access tests only: (1) 2026-09-24, one year (2050) of NEX ACCESS-CM2 SSP2-4.5 tasmax, Finger Lakes box, **annual mean printed (18.4 °C)**; (2) 2026-09-24, ISIMIP3b GFDL-ESM4 SSP5-8.5 tasmax 2015–2020 cut-out, **format only inspected** (grid, calendar, file size), no statistics. Both files were deleted. No other future data downloaded. |
| ERA5-Land **historical change in winter metrics** (Finger Lakes) | **Yes, incidentally** | 2026-09-26, during the day-definition stationarity check (section 5), the script also printed the change in each metric between 1951–1987 and 1988–2025 for the Finger Lakes box mean. **WVI (DJF SD of day-to-day Tmin changes) fell by 0.49 °C**; mean Tmin rose 1.66 °C; DJF days with Tmax > 5 °C rose by 5.1. **Author's decision: this result is disclosed and non-confirmatory; H-A2 keeps its original direction and is tested confirmatorily only on unseen data** (section 2). |
| GHCN-Daily raw record, Mountain Grove anchors (1950–2025) | **Availability only** | 2026-09-28: the number of winters meeting the completeness rule of section 9 was counted from the presence of quality-controlled TMIN values; no temperature values were used or printed (H-A2a stays unseen). |
| Hardiness/budbreak model outputs (false-spring events) | **No** | Not yet implemented (Phase 4). No false-spring frequency has been computed for any region or period. |
| Choice of screening thresholds (section 7) | - | The widening, "≥ 2 of 4" and the station-corrected reference were proposed after the historical pilot biases above were seen, but before the screening preview (`scripts/screening_preview.py`, 2026-09-26) was run. The **shared-bias clause and the minimum ensemble of 5 were proposed after the preview**, which showed 4 of 5 pilot NEX models failing in Minusinsk on a bias common to the product. Historical data only; disclosed because the pilot informs which models pass. |

## 1. Research questions

- **Project A (the Amur grape paradox, reframed 2026-09-26):** For cold-hardy grapevines, how often would false
  springs occur (buds deacclimate and are then hit by frost below their predicted hardiness), and how does this
  depend on winter temperature *variability* (steady vs fluctuating winters) beyond mean winter temperature?
  Will warming make false springs more common, especially in regions that are steadily cold today?
  - **Primary outcome: false-spring frequency. Secondary: winter variability (WVI) and thaw days.**
  - Vines are simulated **uncovered in every region**, and all Project A outcomes are labelled **"potential if
    uncovered"**. That includes Minusinsk, where vines are normally buried. For Minusinsk, spring frosts after the
    usual uncovering date are also counted (section 3).
  - **Primary comparison:** within NYUS.1, the cold-origin cultivar Concord (*V. labruscana*) against the two
    *V. vinifera* cultivars, Cabernet Sauvignon and Riesling (H-A4). Concord is the primary stand-in; five
    cold-climate interspecific hybrids form a fixed secondary group.
  - **Scope:** H-A1 and H-A4a use the four cold regions (Finger Lakes, Mountain Grove, Minusinsk, Primorsky).
    Tampa and the Santa Cruz Mountains are descriptive only in Project A.
- **Project B (the snow paradox):** For buried ("covered") vines, warming reduces cold but may also thin the
  insulating snow cover. Where and when does each effect dominate the root-zone lethal-frost exposure?
- **Out of scope for this registration:** Pierce's disease, winter chill as an outcome (for example chill
  adequacy), and heat and drought questions. Chill portions still enter the hardiness model as an input.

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
opposite of H-A2's direction. H-A2 keeps its original direction (author's decision), so it is a test against
the prevailing expectation; a refutation would agree with this literature. The primary outcome, false-spring
frequency, can rise even where variability falls.

## 2. Hypotheses

Directional where stated; two-sided otherwise. "Confirmatory" tests use only data not examined before
registration (section 0). Future hypotheses are judged in the **primary scenario and period (SSP2-4.5,
2071–2100; section 8)**; the other three combinations are secondary.

- **H-A1 (primary relation; historical, confirmatory):** Across cells and winters in the four cold regions
  (Finger Lakes, Mountain Grove, Minusinsk, Primorsky; 1950–2025), the probability of
  a false spring for the primary stand-in, Concord, **increases with WVI**, controlling for mean dormant-season
  temperature (MDST). (No false-spring outcome has been computed yet.)
- **H-A2 (secondary; WVI trend; direction as originally registered):** WVI **increases** in the currently
  fluctuating regions.
  - **H-A2a (historical, 1950–2025): confirmatory for Mountain Grove only.** Finger Lakes: result already seen
    (section 0), **reported as disclosed and non-confirmatory.** Other regions: descriptive.
  - **H-A2b (future): confirmatory.** WVI increases relative to each model's 1985–2014 run in Mountain Grove and
    the Finger Lakes (future runs unseen).
- **H-A3 (primary; future, confirmatory):** Relative to 1985–2014, **false-spring frequency increases** in the
  **currently steady-cold regions (Primorsky, Minusinsk)**. Finger Lakes and Mountain Grove: two-sided (reported,
  not hypothesised). Tampa and the Santa Cruz Mountains: descriptive only. Secondary, descriptive: change in thaw
  days in all regions.
- **H-A4 (primary comparison; cold-origin vs *vinifera* within NYUS.1, confirmatory):** driven by the same
  weather, the cold-origin cultivar is more exposed than the *vinifera* cultivars.
  - **H-A4a (historical; four cold regions):** the increase in false-spring probability per 1 SD of WVI (H-A1) is
    **larger for Concord** than for Cabernet Sauvignon and than for Riesling.
  - **H-A4b (future):** in the steady-cold regions, the projected **increase in false-spring frequency is larger
    for Concord** than for each *vinifera* cultivar.
  - Basis for the direction: cold-origin genotypes deacclimated faster and were more exposed in warmer
    environments (Ferguson et al. 2014). In NYUS.1's calibration data, Concord gained hardiness faster but also
    lost it faster than both *vinifera* cultivars (Kovaleski et al. 2023, p. 5). The Missouri spring-frost losses in
    *V. amurensis* hybrids (Kovács et al. 2003) motivate the question.
- **Midwinter kill (a priori rule):** H-A3 and H-A4b measure **spring-phase exposure, not survival**. Every
  false-spring result in the steady-cold regions is reported alongside the share of seasons with predicted
  midwinter kill for the same cultivar. Seasons are **not** dropped for midwinter kill.
- **H-B1 (two-sided):** For buried vines, the future change in root-zone lethal-frost exposure is decomposed
  into an **air-temperature effect** and a **snow-insulation effect** (section 6). Primary question: in which
  regions, periods and scenarios does the snow-insulation effect **outweigh** the air-temperature effect
  (net exposure does not decrease)? No directional prediction is made.

## 3. Variables (operational definitions)

All daily values are computed in **local standard time** (fixed UTC offset, no daylight saving;
configs/regions.yaml) unless stated otherwise (section 5). Site-level values use station-corrected series and
area values use ERA5-Land (section 4).

**Firewall:** no false-spring outcome, including midwinter kill, is computed on study-region weather until the
Phase 4 amendment is registered. Before then, the hardiness models are validated only against observed phenology
and hardiness data (for example the budbreak records of Campos-Arguedas et al. 2026 and the NYUS.1 hardiness data),
with the model run only for the sites and seasons that have observations (even where these lie inside a study
region, such as Geneva, NY), and only validation error metrics (RMSE, bias, correlation) are reported. Use of those
datasets is subject to their licences or the owners' permission.

| Name | Definition | Notes |
|---|---|---|
| **False-spring event (primary)** | Within a dormant season, after **deacclimation onset** (the day after the season's maximum predicted bud hardiness, i.e. its most negative LT50): (i) before predicted budbreak, a day with Tmin below the predicted bud LT50; or (ii) after predicted budbreak, within a post-budbreak window, a day with Tmin below a green-tissue damage threshold. Consecutive event days count as one event. Reported as **potential if uncovered**. | Model, cultivar parameters, season start, post-budbreak window and thresholds are fixed in a **registration amendment before any future data are examined** (Phase 4), with values only from opened sources (PARAM_SOURCES.md). **Primary model: NYUS.1** (Kovaleski et al. 2023, doi:10.1016/j.agrformet.2023.109324) for Concord, Cabernet Sauvignon and Riesling; **WAUS.2** (Ferguson et al. 2014; North et al. 2021) for the hybrid group and as a sensitivity analysis for Concord. NYUS.1 (full text opened) predicts bud cold hardiness from daily Tmax and Tmin plus chill portions computed from **hourly** temperature, and **does not predict budbreak**. The budbreak rule therefore comes from another source. How hourly values are obtained is fixed in section 5b. Candidate values from Ferguson et al. 2014 (opened; unverified): green-tissue hardiness −2.5 °C (*V. labruscana*) and −1.2 °C (*V. vinifera*); budbreak when predicted hardiness first reaches −6.4 °C (*labruscana*) or −2.2 °C (*vinifera*). |
| Stand-in and comparison cultivars | **Primary stand-in: Concord** (*V. labruscana*; NYUS.1 and WAUS.2 parameters). **Comparison cultivars (H-A4): Cabernet Sauvignon and Riesling** (*V. vinifera*; NYUS.1). **Fixed secondary group:** cold-climate interspecific hybrids Brianna, Frontenac, La Crescent, Marquette and Petite Pearl (WAUS.2 refitted; North et al. 2021, doi:10.5344/ajev.2021.21001). Sunbelt (*V. labruscana*; WAUS.2) in sensitivity analyses only. | Ferguson et al. 2014 has no interspecific hybrids; NYUS.1 covers Concord, Cabernet Sauvignon and Riesling. The hybrid refit caps spring hardiness at each cultivar's least-hardy observed LT50 (−9 to −11.4 °C), so for those cultivars spring frosts are counted with the budbreak and green-tissue rule. |
| **False-spring frequency (FSF)** | Share of dormant seasons with ≥ 1 false-spring event (an annual probability). Secondary summary: events per season. | |
| **Minusinsk: frost after uncovering** (secondary, Minusinsk only) | For buried vines, events as above counted only on or after the uncovering date. The bud hardiness state at uncovering is fixed in the Phase 4 amendment. **Fixed date: 15 April** (1 April and 30 April as sensitivity checks). | Source: amateur-practice guide for the Minusinsk Basin (Dobrodomov 2012, in *Опыт сибирского садоводства. Минусинская котловина*, Abakan: National Library of Khakassia, p. 39): the cover is removed "approximately in April" and a light cover is kept "until the threat of frost has passed". It gives no single day, so 15 April is the middle of the stated month (unverified; no research source found). Counted events are therefore potential exposure without that light cover. |
| **Minusinsk: condition-based uncovering date** (pre-registered secondary) | The first day on or after 1 March that completes **3 consecutive days with daily mean air temperature above 0 °C**, evaluated day by day without looking ahead; 31 May if the condition is never met. Frost after uncovering is then counted as above from that date. | *Why:* growers uncover when the soil has thawed and warmed, and not too early because of spring frost (Ningxia Department of Agriculture and Rural Affairs 2024; China Meteorological Administration 2014, both on buried wine grapes). They are likely to uncover earlier as winters warm. *Why 3 days:* a run of ≥ 3 days is the standard "three-day continuous" criterion for a stable passage through a temperature threshold in agrometeorology. It gives nearly the same dates as the 5-day running-mean method (Wang 1982, as described and compared in Song & Xie 2022, doi:10.7519/j.issn.1000-0526.2022.070102). The standard also requires no later 3-day relapse; that look-ahead is dropped, because growers decide without knowing later weather, and later relapses are the frosts being counted. *Why air, not soil:* air temperature is available for every model in both future products; soil and snow are not. **Historical check:** compare with a soil-based date (ERA5-Land 0–7 cm daily minimum above 0 °C on 3 consecutive days with snow depth < 1 cm) and report the difference in days and in counted events. |
| Midwinter kill (descriptive) | share of seasons with ≥ 1 day before deacclimation onset on which Tmin is below the predicted bud LT50 (and the number of such days) | Reported per cultivar. Uncovered *vinifera* would be killed in midwinter in the steady-cold regions, so there their spring comparisons (H-A4) are hypothetical. A priori rule (section 2): H-A3 and H-A4b measure spring-phase exposure, not survival; every false-spring result in the steady-cold regions is reported next to this share for the same cultivar; seasons are not dropped. Subject to the firewall above. |
| WVI (secondary) | SD of day-to-day changes in daily Tmin over DJF, per winter | `vitigaps.winter.winter_metrics` (`sd_dtmin`). Sensitivity: WVI over 1 Nov–30 Apr (the MDST window) for H-A1 and H-A2; DJF is primary. |
| Thaw days (secondary) | DJF days with Tmax > 0 °C | `thaw_days` |
| Warm spells, percentile (sensitivity only) | DJF days with Tmax above the cell's 1985–2014 DJF 90th percentile of Tmax; runs of ≥ 3 such days | |
| MDST | mean daily temperature 1 Nov–30 Apr | as in Campos-Arguedas et al. 2026 (abstract) |
| **Root-zone exposure** (Project B) | winter days with daily **minimum** soil temperature below a lethal threshold. **Primary: ERA5-Land soil layer 2 (7–28 cm), root LT50 −5.8 °C, no burial adjustment.** | Gale & Moyer 2017 (doi:10.5344/ajev.2017.16109), own-rooted *vinifera* roots; abstract and Conclusions. Sensitivity analyses in section 9. All values are unverified in PARAM_SOURCES.md. |
| Elevation mask | Minusinsk: cells with ETOPO1 cell-mean elevation > 500 m excluded | |

## 4. Data and periods

- **Historical:** ERA5-Land hourly (CDS time-series product), 1950–2025, six regions (configs/regions.yaml).
  Baseline for change: **1985–2014**.
  - **Known limitation (found before registration):** against GHCN-Daily stations on matched day windows,
    ERA5-Land is too warm and too smooth in basins and valleys (Minusinsk: mean DJF Tmin +2.2 to +3.4 °C,
    day-to-day SD −22 to −39%; Ussuriysk valley +2.9 °C), and close at upland stations.
  - **Station-corrected series are primary wherever a station anchors a site (author's decision 2026-09-27).**
    Raw ERA5-Land is used **for maps only**, with the known bias flagged on every map.
    - **Method:** at each anchor station, hourly ERA5-Land at the nearest land cell is aggregated on the station's
      detected observation window, per decade. For each calendar month, an empirical quantile mapping from these
      values to the station's daily Tmax and Tmin is fitted over 1985–2014. It is then applied to that cell's
      local-standard-time ERA5-Land daily series for 1950–2025. This keeps ERA5-Land's complete, homogeneous
      record and day definition while matching the station's distribution.
    - **Assumptions and limits:** the transfer is assumed not to depend on the day window or to change over time.
      It corrects distributions, not the order of days, so ERA5-Land's smoothing is only partly removed from WVI.
    - **Anchor eligibility:** a station anchors a site only if its detected reading hour agrees with its NOAA
      HOMR observation time within 2 h in every decade, or, where HOMR gives none, is stable within 2 h across
      decades. Other stations are reported but not used as anchors. Applied to the 24
      stations (`docs/phase3/station_anchor_eligibility.csv`): 19 anchors. Finger Lakes, Minusinsk,
      Primorsky and Tampa have 4 each; Mountain Grove has 2 (Mountain Grove 2 N, Wasola 5N); the Santa Cruz
      Mountains have 1 (Ben Lomond #4).
    - **Futures at sites:** each model's quantile changes (QDM, section 5) are applied to the station-corrected
      series.
  - GHCN-Daily stations: 24, four per region (configs/stations.yaml).
  - **Soil-temperature validation (Project B, Phase 5):** Russian station soil temperature (RIHMI-WDC data, via
    the Tran et al. 2024 compilation, doi:10.6084/m9.figshare.24136167, CC BY 4.0), **observed values only**
    (flag 1): the compilation's gap-fills were reconstructed from ERA5-Land and would make the check circular.
    25 stations lie within 1.5° of the Minusinsk and Primorsky boxes. In snowy winters these are single daily
    readings near 14:00 local time at 20, 40 and 80 cm, not daily minima, so ERA5-Land is compared at the reading
    hour. The compilation has no stations near the three US regions.
- **Futures:** 2041–2070 and 2071–2100, SSP2-4.5 and SSP5-8.5.
  - **Project A: both products as two pre-specified ensembles:** NEX-GDDP-CMIP6 (30 models with tasmax/tasmin
    for historical, SSP2-4.5 and SSP5-8.5) and ISIMIP3b (12 models: 5 primary, 7 secondary). Decision tiers in
    section 8.
  - **Project B:** the five models with daily `snw` and `tsl` in both SSPs (AWI-ESM-1-REcoM, HadGEM3-GC31-LL,
    IPSL-CM6A-LR, MPI-ESM1-2-LR, UKESM1-0-LL), plus bias-adjusted temperature and precipitation for the snow
    model (S2).

## 5. Day definitions

- **Tested:** all future-product days are UTC days: raw CMIP6 daily output (time bounds), ISIMIP3b's reference
  W5E5 and NEX's reference GMFD (both tested empirically against hourly ERA5-Land in 2026-09;
  `scripts/reference_day_definition.py`).
- All **historical** analysis uses local-standard-time days. Stations use their detected observation window.
- **Model-vs-reference comparisons** use each product's native days (UTC), comparing like with like.
- **Futures are expressed as each model's change relative to its own 1985–2014 run.**
  - *Level and threshold metrics* (false-spring frequency, thaw days, root-zone exposure): **primary route**.
    Each model's quantile changes are applied to the local-day historical series (QDM; Cannon et al. 2015,
    doi:10.1175/JCLI-D-14-00754.1): station-corrected at sites, ERA5-Land for maps. Metrics are then recomputed
    on local days.
  - *Sequencing/variability metrics* (WVI, warm spells): computed within each model on its own days, and the
    change reported (absolute and relative).
  - *False springs, direct route* (**sensitivity**): because QDM keeps the historical day-to-day sequence, the
    hardiness model is also run on each product's own bias-adjusted daily series (UTC days). The change against
    the same model's historical run is reported. This route carries projected changes in sequencing; the QDM
    route carries a realistic baseline. **NEX results for Minusinsk in the direct route are flagged as
    unreliable**: NEX's coldest nights there are 4–11 °C colder than the station-corrected reference (8–11 °C
    in 4 of the 5 pilot models), a bias shared across NEX models (section 7).
- **Check (confirmatory, before futures):** in ERA5-Land, the local-minus-UTC difference in each metric must be
  the same in 1950–1987 as in 1988–2025 (within its sampling uncertainty). Done for the Finger Lakes (changes
  0.02–0.14, all |z| < 1.6); repeated for all regions before futures. If it fails anywhere, the day definition
  does not cancel in changes there, and this is reported as a limitation. **Safeguard:** for the other regions the
  check outputs only the local-minus-UTC differences and their change between the two periods, never the period
  means or changes of the metrics themselves (the Finger Lakes incident, section 0).

## 5b. Hourly temperatures and the rebuild check

NYUS.1 needs hourly temperature to compute chill portions (Dynamic model); the station-corrected and future
series are daily.
- **Historical ERA5-Land:** actual hourly values.
- **Station-corrected and QDM (primary) series:** each day's actual ERA5-Land hourly trace is rescaled linearly
  so that its minimum and maximum equal the corrected (or future) daily Tmin and Tmax. This keeps the real
  diurnal shape and the day's weather.
- **Direct route (sensitivity):** only daily Tmin and Tmax exist, so hourly values are rebuilt with the idealized
  daily curve implemented in chillR's `make_hourly_temps`. The curve warms along a sine by day and cools
  logarithmically at night, with sunrise and sunset from latitude. It follows Linvill 1990
  (doi:10.21273/HORTSCI.25.1.14) as documented in chillR (primary not opened).
- **Pre-registered check, in two stages because of the firewall (section 3):**
  - *Procedure:* in every region, for the 1985–2014 dormant seasons, at every anchor-station cell and for the
    region-mean series, hourly values are rebuilt from ERA5-Land daily Tmin and Tmax and compared with the
    actual ERA5-Land hourly values.
  - *Stage 1 (any time):* RMSE of hourly temperature and the error in season-total chill portions.
  - *Stage 2 (after the Phase 4 amendment is registered, before any future data are examined):* RMSE and bias of
    NYUS.1 predicted hardiness for each cultivar; the differences in false-spring frequency and in the date of
    deacclimation onset.
  - *Criterion (stage 2):* the rebuild is adequate if predicted-hardiness RMSE is ≤ 1.0 °C (under half of NYUS.1's own
    validation RMSE of 2.1–2.7 °C) and the false-spring frequency differs by ≤ 0.05 (half the SESOI) in every
    region and cultivar.
  - *If it fails:* direct-route results are flagged as affected by the rebuild, and the size of the error is
    reported alongside them.
  - chillR warns that its curves may be unrealistic for very long or very short days. Minusinsk (53.7° N) is the
    most exposed of our regions.

## 6. Analysis plan

- **H-A1:** logistic model of false-spring occurrence per cell and season in the four cold regions, on
  standardized WVI and MDST with **region fixed effects** (with four regions, fixed effects are preferred to a
  random intercept); standard errors clustered by region × season, because neighbouring cells share the same
  weather in a given season. Effect reported as the average change in false-spring probability
  per 1 SD of WVI. Area analysis on ERA5-Land (bias flagged); site-level analysis on station-corrected series.
- **H-A2a:** Sen's slope with a modified Mann–Kendall test for autocorrelated series (Hamed & Rao 1998,
  doi:10.1016/S0022-1694(97)00125-X) on WVI per winter, 1950–2025. **Primary: the station-corrected series at
  Mountain Grove's anchor station(s).** The ERA5-Land box mean is reported alongside, with the bias flagged.
- **H-A2b, H-A3:** per model, region, scenario and period, the change in the 30-winter mean against the model's
  own 1985–2014 run. Per product, the AR6 robustness classification; then the decision tiers of section 8.
- **H-A4a:** the H-A1 model (four cold regions, region fixed effects) fitted with cultivar (Concord, Cabernet Sauvignon, Riesling; all NYUS.1) as a factor
  and a cultivar × WVI interaction. The contrasts are Concord minus Cabernet Sauvignon and Concord minus Riesling
  in the average change in false-spring probability per 1 SD of WVI, with 95% CIs from the region × season
  clustered errors.
- **H-A4b:** per model, the paired difference in the change in false-spring frequency (Concord minus each
  *vinifera* cultivar, same weather); the decision tiers of section 8 are applied to this difference.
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
   construction, which would make the check circular.
3. A model is **excluded from that region's primary ensemble if ≥ 2 of the 4 metrics lie outside the
   envelope**. It is still reported separately.
4. **Shared product bias:** if a metric lies outside the envelope for ≥ 80% of a product's models in a region,
   it is reported as a limitation of that product there and is not counted towards excluding individual
   models in that region. That product's direct-route false-spring results in that region are flagged as
   unreliable (known case: NEX, Minusinsk; section 5).
5. **Minimum ensemble:** if fewer than 5 of a product's models remain in a region, that product's results
   there are reported per model only, and that product counts as showing no robust change there (section 8).
6. The unscreened ensemble and a performance-and-independence-weighted ensemble are reported as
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

## 8. Decision criteria (support vs refutation)

**Robustness within one product (IPCC AR6, Approach C; Gutiérrez et al. 2021, doi:10.1017/9781009157896.021,
Cross-Chapter Box Atlas.1).**
- For each model, the change Δ (future 30-winter mean minus the model's own 1985–2014 mean) is **significant**
  if |Δ| > γ = √(2/30) × 1.645 × σ. Here σ is the interannual SD of the metric in the model's linearly detrended
  1985–2014 run (AR6's approximation for 20-year periods, adapted to our 30-year periods).
- Per product:
  - **robust increase / decrease:** ≥ 66% of models show a significant change **and** ≥ 80% of models agree
    on the sign;
  - **conflicting:** ≥ 66% significant but < 80% agree on the sign (treated as not robust);
  - **no robust change:** < 66% significant.
- With 12 ISIMIP models, 80% means 10 of 12; with 30 NEX models, 24 of 30.
- For false-spring frequency, a model's change must exceed γ ≈ 0.13–0.17 in annual probability (baseline
  probability 0.1–0.2, σ = √(p(1−p))), which is larger than the SESOI.

**Decision tiers (author's decision 2026-09-27)**, applied per hypothesis and region in the primary scenario
and period:
- **Tier (a), supported:** a robust change in the hypothesised direction in **both** NEX and ISIMIP, **and** an
  ensemble-median change of at least the SESOI in both.
- **Tier (b), product-dependent:** a robust change in the hypothesised direction in only one product, or in both
  without the SESOI being met in both. Reported as structural uncertainty; not support.
- **Tier (c), no robust change:** no robust change in either product.
- **Refuted:** a robust change *against* the hypothesised direction in both products, or tier (c) with both
  ensemble medians within ±SESOI (equivalence; Lakens et al. 2018, doi:10.1177/2515245918770963). A robust
  contrary change in only one product is reported as tier (b), contrary.

**Primary scenario and period: SSP2-4.5, 2071–2100** (author's decision 2026-09-28). Reasons:
1. **Plausibility.** SSP2-4.5 is the intermediate scenario, with CO₂ emissions around current levels until
   mid-century (IPCC 2021, Summary for Policymakers, Box SPM.1, doi:10.1017/9781009157896.001). Current policies
   point to about 3 °C of warming by 2100. Hausfather & Peters (2020, doi:10.1038/d41586-020-00177-3) recommend
   SSP2-4.5 among the more plausible scenarios for impact studies, and SSP5-8.5 only as a clearly labelled
   unlikely worst case.
2. **Detectability.** Within that scenario the late period carries the larger forced change. Because a model's
   false-spring change must exceed γ ≈ 0.13–0.17 (above), a mid-century primary would risk "no robust change" by
   construction rather than by result.
3. **Model validity.** SSP5-8.5 at end of century takes the regions furthest from present climates, where
   hardiness models calibrated on today's climates are least tested.

**Secondary combinations:** SSP2-4.5 2041–2070 (the planning horizon for vineyards planted now) and SSP5-8.5 in
both periods (high end). For these, only the tier and the consistency of direction with the primary result are
reported; they are not required for support.

| Hypothesis | Supported if | Refuted if | Otherwise |
|---|---|---|---|
| H-A1 | site level (station-corrected) and area level (ERA5-Land): average change in false-spring probability per 1 SD of WVI > 0, 95% CI excludes 0, **and** estimate ≥ SESOI; the site-level result is decisive | 95% CI lies entirely below SESOI (equivalence) | inconclusive |
| H-A2a (Mountain Grove) | station-corrected series: Sen's slope > 0, modified MK p < 0.05, and total change ≥ SESOI | slope ≤ 0 with the 95% CI of the total change excluding +SESOI | inconclusive |
| H-A2b | tier (a) for an increase, per region | refuted as defined above | tier (b) or (c) |
| H-A3 | tier (a) for an increase in FSF, per steady-cold region | refuted as defined above | tier (b) or (c) |
| H-A4a | both contrasts (Concord minus each *vinifera* cultivar) > 0, their 95% CIs exclude 0, and each is ≥ the SESOI | for both contrasts, the 95% CI lies entirely below the SESOI | inconclusive |
| H-A4b | tier (a) for a positive difference against **both** *vinifera* cultivars, per steady-cold region | refuted as defined above, against both | tier (b) or (c) |
| H-B1 | (descriptive) "snow effect dominates" where snow effect > −(air effect) in ≥ 80% of the screened models **and** S1 and S2 agree on sign | - | reported as "not robust" |

**SESOI (smallest effect size of interest; author's decision 2026-09-27):**
- FSF: **0.10** in annual probability for a projected change (one more affected season per decade); **0.05**
  per 1 SD of WVI for H-A1.
- WVI: **5% of the 1985–2014 mean WVI** (total change over 1950–2025 for H-A2a; period change for H-A2b).
- Cultivar contrasts (H-A4): the same SESOIs, applied to the difference (0.05 per 1 SD of WVI for H-A4a; 0.10 for
  H-A4b).

Multiple testing: the confirmatory tests are H-A1 (one test), H-A2a (one test, Mountain Grove), H-A2b (two
regions), H-A3 (two regions) and H-A4 (a: one test with two contrasts; b: two regions), each in the primary scenario
and period. H-A4 requires both contrasts to succeed (an intersection–union test), so no correction is needed
across its contrasts. H-A2b, H-A3 and H-A4b use the ensemble decision tiers, not p-values. All other region,
scenario and period combinations are reported in full.

## 9. Sensitivity and robustness analyses (pre-specified)

- **Frost threshold:** false-spring frequency with LT10 and LT90 instead of LT50 (a range of damage thresholds).
- **False-spring route:** direct route (hardiness model on each product's own daily series) vs the primary QDM
  route (section 5); agreement or disagreement is reported for every region, scenario and period. NEX in
  Minusinsk is flagged as unreliable in the direct route.
- **Cultivars and models:** Sunbelt (WAUS.2); NYUS.1 vs WAUS.2 for Concord. The hybrid group is a fixed
  secondary analysis (section 3).
- **Minusinsk uncovering date:** 1 April and 30 April instead of 15 April.
- **Warm spells:** percentile-based warm spells instead of thaw days.
- **WVI window:** 1 Nov–30 Apr instead of DJF, for H-A1 and H-A2.
- **H-A2a on the raw station record:** Sen's slope and modified Mann–Kendall test on WVI from the raw GHCN-Daily
  TMIN of each Mountain Grove anchor station, with no ERA5-Land and no correction.
  - *Winter completeness:* a winter counts only if each of its months meets the WMO "5/3" rule: at most 5
    missing days, and no run of more than 3 consecutive missing days (WMO-No. 1203, 2017, section 4.4.1, citing
    WMO 1989). Values failing GHCN quality control count as missing. Day-to-day changes are formed only between
    consecutive days that are both present.
  - *Station completeness:* a station is used only if at least 80% of the winters 1951–2025 qualify
    (WMO-No. 1203, section 4.4.2).
  - *Why the stricter rule:* the stricter 5/3 rule is used rather than WMO's current 11/5 rule because WVI is built
    from day-to-day changes, and every missing day breaks two of them.
  - *Availability (presence only, no values; 2026-09-28):* Mountain Grove 2 N qualifies (74 of 75 winters for
    DJF; 71 of 75 for Nov–Apr). Wasola 5N does not (54 and 49 of 75). The sensitivity therefore uses Mountain
    Grove 2 N.
  - *Homogeneity:* the raw record is not homogenized; the observation times recorded in the GHCN-Daily file over
    1950–2025 are listed with the result.
- **Day definition:** UTC days throughout.
- **Ensemble:** unscreened vs screened vs weighted; and the **matched-model subset** (the ISIMIP models that are
  also in NEX, run through both products), which separates the choice of models from the bias-adjustment
  method.
- **Mask:** Minusinsk mask off; mask at 400 and 600 m.
- **Station correction:** raw ERA5-Land at the anchor cells instead of station-corrected series.
- **Project B:**
  - S1 vs S2 snow.
  - Deeper root zone: ERA5-Land layer 3 (28–100 cm).
  - Hardier roots: *V. riparia* root hardiness **−11.4 °C**, cited in Gale & Moyer 2017 from Guo et al. 1987 (a
    secondary citation; primary not opened; unverified). Concord roots about −5 °C (the same review, citing
    Ahmedullah & Kawakami 1986) as a check on the primary stand-in.
  - Burial offset: **+1.1 °C** at 20 cm (Wang Jing et al. 2022, doi:10.3969/j.issn.1000-6362.2022.08.004; winter
    mean effect of 60 cm soil cover in Ningxia; range +0.2 to +2.7 °C; unverified).
  - Root LT10 (−4.0 °C) and LT90 (−7.0 °C).

## 10. Known limitations (stated before the analysis)

- **Day-to-day sequencing at sites.** The station correction matches distributions but does not restore the order
  of warm and cold days, and ERA5-Land is too smooth in basins and valleys. False-spring counts are therefore
  likely biased low. That is conservative for detecting increases (H-A1, H-A3, H-A4). It is **not** conservative
  for refutation by equivalence: a low bias makes "no meaningful change" more likely, so any such refutation is
  reported with this caveat.
- **Hardiness models.** They were calibrated in New York, Washington and Wisconsin; transfer to Siberian and
  Far-Eastern climates is untested. No *V. amurensis* parameters exist, so Concord and the hybrids are stand-ins.
  The hybrid refit caps spring hardiness at the least-hardy observed LT50.
- **Budbreak** comes from a rule outside NYUS.1 (section 3).
- **Hourly temperatures** for the direct route are rebuilt from daily values (section 5b).
- **Uncovering practice in Minusinsk** rests on an amateur guide, and the condition-based rule is a proxy for
  growers' decisions.
- **Root thresholds** come from own-rooted *vinifera*; hardier values come only from secondary citations.
- **NEX in Minusinsk** has a cold bias shared across its models (section 7).
- **Soil-temperature validation.** Only Russian stations are available, with single daily readings near 14:00
  local time rather than daily minima; there are none near the US regions.
- **All Project A outcomes are potential** (uncovered vines), not observed losses.

## 11. Deviations

Any change after registration is logged in RESEARCH_LOG.md with date and reason, and reported as a deviation.
Analyses not listed here are labelled exploratory.

**Firewall:** no false-spring outcome, including midwinter kill, is computed on study-region weather until the
Phase 4 amendment is registered. Before then, the hardiness models are validated only against observed phenology
and hardiness data (for example the budbreak records of Campos-Arguedas et al. 2026 and the NYUS.1 hardiness data),
with the model run only for the sites and seasons that have observations (even where these lie inside a study
region, such as Geneva, NY), and only validation error metrics (RMSE, bias, correlation) are reported. Use of those
datasets is subject to their licences or the owners' permission. Any breach is logged in RESEARCH_LOG.md and
reported as a deviation.
