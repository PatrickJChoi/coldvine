# Amendment 1 to the preregistration: hardiness-model details (version submitted for registration)

**Registration amended:** "Winter temperature variability, false-spring risk and snow-insulated root-zone risk
for cold-hardy grapevines across six regions, 1950–2100", OSF registration **doi:10.17605/OSF.IO/J2R4T**
(registered 2026-09-30; project https://osf.io/k6ecj). Registered commit `c4a12cf`, tag `prereg-osf`,
PREREGISTRATION.md SHA-256 `7b6e82424f2cab433861ab62a06cc6221a658cfdf60850449e5dadb40c338106`.
**Purpose:** fix, before any future-scenario data are examined and before any false-spring outcome is computed on
study-region weather, the details that the registration left to this amendment (sections 3 and 5b): model and
parameters, season, chill, hourly inputs, budbreak, damage thresholds, post-budbreak window, and the Minusinsk
hardiness state at uncovering. It also fixes the validation plan and states how *V. amurensis* and NYUS.2.3 enter.
**Status:** every choice below was made by the author on 2026-09-30, with the updates of 2026-10-02 in sections 2
and 7. No false-spring outcome or midwinter kill has been computed on study-region weather (firewall intact), and no
hardiness model has been run on independent validation data. **One registered rule changes:** spring frosts for the
hybrid group (section 5).

---

## 1. What was done before this amendment (all firewall-compliant)

| Step | Result | Record |
|---|---|---|
| Implementation of NYUS.1, WAUS.2, the Dynamic chill model and chillR's hourly rebuild | Transcribed from the authors' code (NYUS.1_CHmodel, VitisPhenology) and chillR 0.77; unit-tested | `src/coldvine/{hardiness,chill,hourly}.py` |
| Check against the source paper (Kovaleski et al. 2023) on its own Geneva data, published parameters | **Every published metric reproduced to two decimals** (table below) | `docs/phase4/source_check_nyus1_waus2.csv` |
| Hourly rebuild check, stage 1 (section 5b) | Hourly RMSE 1.7–2.3 °C in the four cold regions; chill at 31 May within about 1% (median) | `docs/phase4/hourly_check_stage1_summary.csv` |
| Inventory of observed LT50 data (NYUS.2.3) and overlap with NYUS.1's data | Independent validation sets identified (section 9) | `docs/phase4/lt50_*.csv` |
| Pedigree check (VIVC) of all 69 NYUS.2.3 cultivars | *V. amurensis* ancestry only in Fleurtai and Soreli, about five generations back | `docs/phase4/cultivar_pedigrees.csv` |
| Validation weather: ERA5-Land hourly 2 m temperature at all 46 observed-LT50 sites of the study cultivars, 1 August 2005 to 31 July 2026 (24 requests, 323 grid points, 274 MB) | For the 45 sites in the validation sets: nearest land cell 1–6 km away, no missing hours, weather for every validation date. **No model run.** | `docs/phase4/validation_inputs.csv` |
| Covering cues for buried vines dated at the Minusinsk and Abakan stations, 1985–2014 | Weather statistics only (section 6) | `docs/phase4/minusinsk_covering_cues.csv` |
| Uncovering, covering and burial-input rules | Implemented; unit-tested on synthetic data only | `src/coldvine/burial.py` |

| Cultivar | NYUS.1 RMSE_cal | RMSE_val | bias_val | r_val | n | WAUS.2 RMSE | bias | r |
|---|---|---|---|---|---|---|---|---|
| Concord | 2.09 (2.09) | 2.72 (2.72) | 1.28 (1.28) | 0.92 (0.92) | 113 (113) | 4.14 (4.14) | 3.12 (3.12) | 0.88 (0.88) |
| Cabernet Sauvignon | 1.47 (1.47) | 2.27 (2.27) | −1.04 (−1.04) | 0.92 (0.92) | 69 (69) | 3.63 (3.63) | 3.03 (3.03) | 0.92 (0.92) |
| Riesling | 1.61 (1.61) | 2.12 (2.12) | −1.46 (−1.46) | 0.95 (0.95) | 109 (109) | 2.24 (2.24) | 1.54 (1.54) | 0.94 (0.94) |

Our value (published value; Kovaleski et al. 2023, Table 2 and Fig. 4). Bias = mean(observed − predicted).

## 2. Model and parameters

- **Primary: NYUS.1** (Kovaleski et al. 2023, doi:10.1016/j.agrformet.2023.109324) for Concord (primary stand-in),
  Cabernet Sauvignon and Riesling (comparison cultivars, H-A4).
  - LT50 parameters: Kovaleski et al. 2023, Table 2.
  - LT10 and LT90 parameters (sensitivity): Campos-Arguedas et al. 2026 (doi:10.1111/nph.71074), Table S2, as in
    the authors' code.
  - All values are listed in PARAM_SOURCES.md.
- **Hybrid group: WAUS.2** refitted by North et al. 2021 (doi:10.5344/ajev.2021.21001) for Brianna, Frontenac, La
  Crescent, Marquette and Petite Pearl. Sensitivity: Sunbelt, and WAUS.2 for Concord (Ferguson et al. 2014).
- **WAUS.2 form:** the exponent θ is applied to the deacclimation logistic term in both endodormancy and
  ecodormancy. Ferguson et al. 2014 add θ to "the logistic component" of the deacclimation equation and do not
  restrict it to one phase. The NYUS.1 authors' Figures.Rmd uses this form, and it reproduces their published
  WAUS.2 metrics (section 1). Two of their per-cultivar files (Concord, Riesling) instead fix the exponents at 1
  (endodormancy) and 7 (ecodormancy).
  - A. Kovaleski wrote that he **believes** the fixed exponents in the Concord and Riesling files are a mistake
    (personal communication to the author, 2026-10-02). The registered form is unchanged.
  - **Sensitivity (pre-registered):** every WAUS.2 run (the hybrid group and the WAUS.2 runs for Concord and
    Sunbelt) is repeated with θ fixed at 1 in endodormancy and 7 in ecodormancy, as in those files. These fixed-θ
    runs remain the registered sensitivity analysis.

## 3. Season, chill and inputs

- **Season: 1 August to 31 July, hardiness −6 °C (−n) on 1 August.** This follows Campos-Arguedas et al. 2026, whose
  budbreak thresholds are adopted (section 4). NYUS.1's own analysis ran 1 September to 31 May; that season would
  miss budbreak and post-budbreak frosts after 31 May in the cold regions. Sensitivity: 1 September start.
- **Chill:** Chill Portions from the Dynamic model as implemented in chillR 0.77 (T + 273 K), accumulated hourly from
  1 August. NYUS.1 uses each day's mean of the cumulative total.
- **Daily inputs:** Tmax and Tmin on local-standard-time days.
- **Hourly inputs** (for chill), as registered in section 5b:
  - actual ERA5-Land hourly values (historical);
  - each day's real ERA5-Land hourly trace rescaled to the station-corrected or QDM daily Tmin/Tmax;
  - chillR's rebuild from daily values for the direct route.

## 4. Budbreak, damage thresholds and events

- **Deacclimation onset:** the day after the season's most negative predicted LT50 (registered).
- **Predicted budbreak (BBCH 07), NYUS.1:** the first day on or after onset on which the projected LT50 reaches
  +10 °C (Cabernet Sauvignon, Riesling) or +5 °C (Concord). These are the thresholds of Campos-Arguedas et al. 2026,
  which they derived from Kovaleski et al. 2018 (doi:10.1093/aobpla/ply066).
- **Predicted budbreak, WAUS.2 sensitivity runs (Concord, Sunbelt):** Ferguson et al. 2014's rule, the first day on or
  after onset with predicted hardiness ≥ −6.4 °C (*V. labruscana*).
- **Damage threshold on each day:** predicted hardiness at the damage level, never less hardy than the green-tissue
  minimum of Campos-Arguedas et al. 2026 (after Gardea 1987). The minimum is −1.2 °C at LT50, and −0.82 and −1.6 °C
  at LT10 and LT90. This replaces the green-tissue values of Ferguson et al. 2014 named as candidates in section 3.
- **False-spring event day:** on or after onset, daily Tmin below the damage threshold. Consecutive event days form
  one event. **The post-budbreak window runs to the end of the season (31 July).** This matches Campos-Arguedas
  et al., who accumulated damage over the whole season.
- **Midwinter kill:** before onset, daily Tmin below the predicted LT50 (registered).

## 5. Hybrid group: dormant-bud false springs (lower bound) only; a change to a registered rule

- **Registered rule:** the stand-in row of section 3 counts the hybrids' spring frosts "with the budbreak and
  green-tissue rule".
- **Why it cannot be applied:** the WAUS.2 refit caps predicted hardiness at each hybrid's least-hardy observed LT50
  (−9 to −11.4 °C). Its predictions therefore never reach any sourced budbreak threshold (Ferguson et al. 2014:
  ≥ −6.4 °C for *V. labruscana*, ≥ −2.2 °C for *V. vinifera*). No budbreak rule exists for these cultivars.
- **Amended rule:** for the hybrids, a false-spring event day is a day from deacclimation onset to the end of the
  season with Tmin below the predicted LT50. Post-budbreak frosts are not assessed, and the cap makes late-spring
  events too few, so the counts are a **lower bound**.
- **Label:** wherever hybrid outcomes appear (tables, figures, text), they are labelled **"dormant-bud false springs
  (lower bound)"**.
- **Not comparable with Concord:** hybrid outcomes come from a different model (WAUS.2 refitted on two seasons at one
  site, against NYUS.1). They omit post-budbreak frosts, and the cap removes late-spring events. So hybrid frequencies
  are not comparable with Concord's. They are reported as a separate secondary group, never pooled with Concord or
  set against it, and they enter none of H-A1 to H-A4.

## 6. Minusinsk: hardiness state at uncovering

Events are counted only from the uncovering date (registered: fixed 15 April, sensitivity 1 and 30 April;
condition-based secondary).

- **Primary: air temperature drives hardiness throughout** ("potential if uncovered"), as for every other region.
- **Sensitivity: burial.** From the covering date until the uncovering date, the hardiness model is driven by soil
  temperature instead of air temperature. Air is used before covering and after uncovering.
  - Soil series: ERA5-Land soil layer 1 (0–7 cm), hourly, at the same cells as the air series. Daily maximum,
    minimum and chill portions are computed from the spliced hourly series. The canes lie on the ground surface, and
    layer 1 is the soil layer at that level. It includes the insulation of the natural snowpack but not that of the
    cover, so it is the less insulated, colder choice among the soil layers.
  - **Covering dates: 1 October, 15 October and 1 November**, each run with the registered primary uncovering date
    (15 April):
    - 15 October: the usual date in an Abakan grower's account (Alekseeva 2012, p. 27: autumn pruning "usually
      mid-October", after which the canes are laid under the cover; p. 32: final pruning a few days before);
    - 1 October and 1 November: the two local cues, whose dates vary between years. 1 October stands for
      covering "at the first persistent morning frosts" (Dobrodomov 2012, p. 39). 1 November stands for final
      covering "with the onset of stable cold weather" (Alekseeva 2012, p. 28). Both accounts are in the Khakassia
      National Library collection (2012), an amateur-practice source, listed in PARAM_SOURCES.md.
    - Check (weather only), at the Minusinsk and Abakan stations, 1985–2014, with the 3-day run of the uncovering
      rule (`docs/phase4/minusinsk_covering_cues.csv`):
      - first persistent morning frosts (3 days with Tmin < 0 °C): median 28 September (10th–90th percentile
        10 September – 15 October);
      - onset of stable cold (3 days with mean < 0 °C): median 25 October (14 October – 5 November).
      - So 1 October – 1 November brackets both cues, with the usual date in the middle.
  - Outcome: the registered Minusinsk post-uncovering false-spring counts (air Tmin against the predicted
    hardiness), for the same cultivars. Midwinter kill is not recomputed under burial.
  - **Historical period only (1950–2025):** the future climate products contain no soil temperature.
- **Limitations of the burial sensitivity:**
  - The models were calibrated on aerial buds, not buried ones.
  - The cover in the local source is a dry cover (boards, fabric, film, sawdust bags), not a soil mound.
  - Air (no cover) and soil layer 1 (an insulated cover) are meant to bracket the covered bud. A cover under film
    may warm above both on sunny spring days, which neither run captures.
- **Clarification of the condition-based uncovering date (registered wording unchanged):** the rule is applied on
  each day from 1 March to the 3 days ending that day, so a qualifying run may begin in late February.

## 7. *V. amurensis*: exploratory secondary group

- **Status: received 2026-10-02; inventoried only; the fitting protocol will be registered in Amendment 2 before
  any fit.**
  - From A. Kovaleski: the lab deacclimation data of Kovaleski et al. 2018 and the AoB PLANTS supplement.
  - From J. Londo: the field LTE data of Londo & Kovaleski 2017.
  - Requested by the author on 2026-10-01.
- Why raw data were needed: the published papers alone cannot parameterize *V. amurensis* in NYUS.1 or WAUS.2.
  - Kovaleski et al. 2018 gives lab deacclimation rates for three clones. These could constrain NYUS.1's
    deacclimation terms (k_deacc, a, and possibly b), but the paper reports chill in a different metric.
  - Acclimation and maximum hardiness need the field LTE series of Londo & Kovaleski 2017 (three winters), which
    is not public.
- **Plan, to be fixed in Amendment 2:**
  1. Fit NYUS.1 for *V. amurensis* with the NYUS.1 authors' grid-search protocol (RMSE on the field series), with
     the lab rates as a check on the deacclimation terms.
  2. Validate by leaving one winter out.
  3. Report as an **exploratory** secondary group, outside the confirmatory hypotheses. With three clones, three
     winters and one site, it cannot carry confirmatory weight.
- Fleurtai and Soreli, the only cultivars with Amur ancestry in the table, have too few rows (19 each) and too
  distant an ancestry to stand in for *V. amurensis*.

## 8. NYUS.2.3: comparison model only

- NYUS.2.3 (Wang et al. 2024, *Hortic Res* 11:uhad286, published online December 2023, doi:10.1093/hr/uhad286;
  MIT licence) is used only to compare predicted LT50 trajectories with NYUS.1. It is never used for hypothesis
  tests or false-spring outcomes.
- It is a machine-learning model trained on all 21,743 rows, including the Canadian monitoring data. So no
  independent test exists within the released table, and its internal validation RMSE (about 1.1–1.2 °C) is not an
  external test.
- It can extrapolate poorly outside its training climates (sites 33.7–50.0° N; LT50 as low as −35.7 °C). Every
  comparison flags days whose temperature features fall outside the training range, which is expected for Minusinsk
  winters and for futures.
- The published model runs only on Linux (Python 3.10, AutoGluon 1.4.0). It would run in a Linux container or WSL on
  this machine, and the environment would be recorded.

## 9. Validation plan (error metrics only; no refitting)

- **Observations:** NYUS.2.3 rows not used to fit each model, averaged per cultivar, site and date (311 dates have
  2–4 samples). All fall between September and April.

| Model | Cultivar | Set | Dates (rows) |
|---|---|---|---|
| NYUS.1 | Concord | Geneva, seasons 2022–2025 (after NYUS.1's data) | 88 (88) |
| NYUS.1 | Concord | other US sites (Michigan, Lake Erie); no Canadian rows exist | 100 (100) |
| NYUS.1 | Cabernet Sauvignon | Geneva, seasons 2022–2026 | 107 (107) |
| NYUS.1 | Cabernet Sauvignon | Canadian monitoring | 689 (715) |
| NYUS.1 | Cabernet Sauvignon | all sites except Geneva | 912 (938) |
| NYUS.1 | Riesling | Geneva, seasons 2022–2026 | 107 (107) |
| NYUS.1 | Riesling | Canadian monitoring | 1,099 (1,256) |
| NYUS.1 | Riesling | all sites except Geneva | 1,328 (1,485) |
| WAUS.2 refit | Frontenac / Marquette / Petite Pearl | Quebec | 465 / 492 / 243 |
| WAUS.2 refit | Frontenac / La Crescent / Marquette / Petite Pearl | all sites except Madison WI | 491 / 85 / 934 / 243 |
| WAUS.2 refit | Brianna | none (all rows from the refit's own site) | 0 |
| WAUS.2 (Ferguson 2014), sensitivity | Concord / Cabernet Sauvignon / Riesling | all sites except Prosser WA | 414 / 1,037 / 1,606 |

- **Weather:** ERA5-Land hourly 2 m temperature at the nearest land cell to each site, on local standard time
  (already downloaded; section 1). Inputs as in section 3.
- **Runs:** NYUS.1 with the registered season (1 August) and with its authors' season (1 September to 31 May). The
  WAUS.2 runs use the whole season, with the registered θ and with θ fixed at 1 and 7 (section 2).
- **Reported per model, cultivar and set:** n, RMSE, bias (observed − predicted) and r. No model is refitted.
  - **NYUS.1:** a validation RMSE above **1.5 times** its published validation RMSE (2.72, 2.27 and 2.12 °C) is
    flagged. A flag is reported as a limitation for that cultivar and does not change any analysis.
  - **WAUS.2 refit (hybrids): reported without a flag.** Its only published error is in-sample (RMSE 1.01 °C; North
    et al. 2021 fitted and evaluated it on the same two seasons), shown for context only.
  - The WAUS.2 sensitivity model (Concord, Cabernet Sauvignon, Riesling) and the fixed-θ runs are reported without
    a flag.
- **Code and timing:** `scripts/validate_hardiness.py --run`, prepared before registration and not yet run. It runs in
  Phase 5, after this amendment is registered.

## 10. Hourly rebuild check, stage 2 (registered criterion unchanged)

After this amendment is registered and before any future data are examined:
- For each region, 1985–2014, rebuilt versus actual hourly values: NYUS.1 hardiness RMSE and bias per cultivar,
  and differences in false-spring frequency and onset date.
- Criterion: hardiness RMSE ≤ 1.0 °C and |ΔFSF| ≤ 0.05. If it fails, direct-route results are flagged.
- Stage 1 context: season-end chill agrees within about 1% (median), but mid-season running totals differ by up to 12
  portions at some cells.
- The burial sensitivity (section 6) is not part of stage 2.

## 11. Firewall

- `configs/firewall.yaml` records `amendment_registered: false`. Code that would compute false-spring outcomes on
  study-region weather calls `coldvine.firewall.check`, which raises until the amendment's OSF reference is entered.

## 12. Implementation

| Rule | Code |
|---|---|
| NYUS.1, WAUS.2, daily inputs and chill | `coldvine.hardiness` (`nyus1_season`, `waus2_season`, `daily_inputs`), `coldvine.chill.dynamic_model` |
| Hourly rebuild and rescaling | `coldvine.hourly` (`make_hourly_temps`, `rescale_hourly`) |
| WAUS.2 θ sensitivity | `coldvine.hardiness.WAUS2_FIXED_THETA` (passed to `waus2_season`) |
| Onset, budbreak, damage thresholds, events, midwinter kill | `coldvine.falsespring.season_events` (`BUDBREAK_CH`, `WAUS2_BUDBREAK_HC`, `GREEN_CAP`; `budbreak_ch=None` and `HYBRID_LABEL` for the hybrids) |
| Uncovering dates, covering dates, burial splice | `coldvine.burial` (`condition_uncovering`, `covered`, `splice`) |
| Validation | `scripts/validate_hardiness.py` |
| Firewall | `coldvine.firewall.check` |

The code commit implementing this amendment is recorded at registration.
