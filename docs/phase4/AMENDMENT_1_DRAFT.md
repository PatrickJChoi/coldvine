# Amendment 1 to the preregistration: hardiness-model details (DRAFT for the author's review)

**Registration amended:** "Winter temperature variability, false-spring risk and snow-insulated root-zone risk
for cold-hardy grapevines across six regions, 1950–2100" (OSF, submitted 2026-09-30; link to be added).
**Purpose:** fix, before any future-scenario data are examined and before any false-spring outcome is computed on
study-region weather, the details that the registration left to this amendment (sections 3 and 5b): model and
parameters, season, chill, hourly inputs, budbreak, damage thresholds, post-budbreak window, and the Minusinsk
hardiness state at uncovering. It also adds the validation plan and states how *V. amurensis* and NYUS.2.3 enter.
**Status of the data at drafting:** no false-spring outcome or midwinter kill has been computed on study-region
weather (firewall intact). Items marked **[decide]** need the author's choice before registration.

---

## 1. What was done before this amendment (all firewall-compliant)

| Step | Result | Record |
|---|---|---|
| Implementation of NYUS.1, WAUS.2, the Dynamic chill model and chillR's hourly rebuild | Transcribed from the authors' code (NYUS.1_CHmodel, VitisPhenology) and chillR 0.77; unit-tested | `src/coldvine/{hardiness,chill,hourly}.py` |
| Check against the source paper (Kovaleski et al. 2023) on its own Geneva data, published parameters | **Every published metric reproduced to two decimals** (table below) | `docs/phase4/source_check_nyus1_waus2.csv` |
| Hourly rebuild check, stage 1 (section 5b) | Hourly RMSE 1.7–2.3 °C in the four cold regions; chill at 31 May within about 1% (median) | `docs/phase4/hourly_check_stage1_summary.csv` |
| Inventory of observed LT50 data (NYUS.2.3) and overlap with NYUS.1's data | Independent validation sets identified (section 9) | `docs/phase4/lt50_*.csv` |
| Pedigree check (VIVC) of all 69 NYUS.2.3 cultivars | *V. amurensis* ancestry only in Fleurtai and Soreli, about five generations back | `docs/phase4/cultivar_pedigrees.csv` |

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
  Crescent, Marquette and Petite Pearl. WAUS.2 is run as in the NYUS.1 authors' Figures.Rmd (θ on both
  deacclimation terms), the form that reproduces the published WAUS.2 metrics. Sensitivity: Sunbelt, and WAUS.2 for
  Concord (Ferguson et al. 2014).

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
- **Predicted budbreak (BBCH 07):** the first day on or after onset on which the projected LT50 reaches +10 °C
  (Cabernet Sauvignon, Riesling) or +5 °C (Concord). These are the thresholds of Campos-Arguedas et al. 2026, which
  they derived from Kovaleski et al. 2018 (doi:10.1093/aobpla/ply066).
- **Damage threshold on each day:** predicted hardiness at the damage level, never less hardy than the green-tissue
  minimum of Campos-Arguedas et al. 2026 (after Gardea 1987). The minimum is −1.2 °C at LT50, and −0.82 and −1.6 °C
  at LT10 and LT90. This replaces the green-tissue values of Ferguson et al. 2014 named as candidates in section 3.
- **False-spring event day:** on or after onset, daily Tmin below the damage threshold. Consecutive event days form
  one event. **Post-budbreak window: to the end of the season (31 July) [decide].** This matches Campos-Arguedas
  et al., who accumulated damage over the whole season. The alternative is 30 days after budbreak.
- **Midwinter kill:** before onset, daily Tmin below the predicted LT50 (registered).
- Implemented in `coldvine.falsespring` (tested on synthetic data only).

## 5. Hybrid group: budbreak cannot be predicted **[decide]**

The WAUS.2 refit caps hardiness at each hybrid's least-hardy observed LT50 (−9 to −11.4 °C). No sourced budbreak
rule exists for these parameters, so post-budbreak frost cannot be assessed for the hybrids. Options:
- **(a) Recommended:** the hybrid outcome is limited to *dormant-bud* false springs (frost below predicted hardiness
  between onset and the end of the season) and is labelled as such. The cap makes these counts conservative (too
  few events late in spring).
- **(b)** Use Concord's NYUS.1 budbreak date as a proxy for the hybrids (not sourced; not recommended).
- **(c)** Drop the hybrids from false-spring outcomes and report midwinter kill only.

## 6. Minusinsk: hardiness state at uncovering **[decide]**

Events are counted only from the uncovering date (registered: 15 April; condition-based secondary). The open question
is what drives the bud's hardiness while it is buried. Options:
- **(a) Recommended for simplicity:** air temperature throughout ("potential if uncovered" hardiness). This probably
  overstates deacclimation during burial, and so overstates events after uncovering.
- **(b)** ERA5-Land soil layer 1 (0–7 cm) hourly temperature during burial as a proxy for the mound, air before burial
  and after uncovering. This is more realistic but needs a burial date. The only source found gives "at the first
  persistent morning frosts" (Dobrodomov 2012, p. 39), with no day given. The model was also calibrated on aerial
  buds, not buried ones.

## 7. *V. amurensis*: exploratory secondary group, only if raw data are obtained **[decide]**

- The available data cannot parameterize *V. amurensis* in NYUS.1 or WAUS.2 as published:
  - Kovaleski et al. 2018 gives lab deacclimation rates for three clones. These could constrain NYUS.1's
    deacclimation terms (k_deacc, a, and possibly b). But the paper reports chill in a different metric, the fitted
    parameters sit in supplementary tables I could not download, and the raw rates are not public.
  - Acclimation and maximum hardiness need the field LTE series. Londo & Kovaleski 2017 has three winters of these
    for the same accessions, but they are not public; I read only the abstract.
- **Proposal:**
  1. Ask J. Londo for both raw data sets (the Cornell data he has permitted).
  2. Fit NYUS.1 for *V. amurensis* with the NYUS.1 authors' grid-search protocol (RMSE on the field series), with
     the lab rates as a check on the deacclimation terms.
  3. Validate by leaving one winter out.
  4. Report as an **exploratory** secondary group, outside the confirmatory hypotheses. With three clones, three
     winters and one site, it cannot carry confirmatory weight.
- The fitting protocol would be registered in a further amendment before any fit is run.
- Fleurtai and Soreli, the only cultivars with Amur ancestry in the table, have too few rows (19 each) and too
  distant an ancestry to stand in for *V. amurensis*.

## 8. NYUS.2.3: comparison model only

- NYUS.2.3 (Wang et al., doi:10.1093/hr/uhad286; MIT licence) is used only to compare predicted LT50 trajectories
  with NYUS.1, never for hypothesis tests or false-spring outcomes.
- It is a machine-learning model trained on all 21,743 rows, including the Canadian monitoring data. So no
  independent test exists within the released table, and its internal validation RMSE (about 1.1–1.2 °C) is not an
  external test.
- It can extrapolate poorly outside its training climates (sites 33.7–50.0° N; LT50 as low as −35.7 °C). Every
  comparison flags days whose temperature features fall outside the training range, which is expected for Minusinsk
  winters and for futures.
- The published model runs only on Linux (Python 3.10, AutoGluon 1.4.0). It would run in a Linux container or WSL on
  this machine, and the environment would be recorded.

## 9. Validation plan (error metrics only; no refitting)

Rows not used to fit each model, from the NYUS.2.3 table (`docs/phase4/lt50_validation_sets.csv`):

| Model | Cultivar | Independent rows |
|---|---|---|
| NYUS.1 | Cabernet Sauvignon | Canadian monitoring 715; Geneva 2022–2026 (temporal hold-out) 107 |
| NYUS.1 | Riesling | Canadian monitoring 1,256; Geneva 2022–2026 107 |
| NYUS.1 | Concord | Geneva 2022–2025 88; other US sites 100 (no Canadian rows) |
| WAUS.2 refit | Marquette / Frontenac / Petite Pearl | Quebec 554 / 528 / 272 |
| WAUS.2 refit | La Crescent | Geneva 85 |
| WAUS.2 refit | Brianna | none (all rows from the refit's own site) |

- Weather: ERA5-Land hourly 2 m temperature at each validation site's cell, via the CDS time-series product, 2005–2026.
  That is a new, small download of well under 1 GB **[approve]**.
- Reported: RMSE, bias and correlation per cultivar and set, next to the published calibration and validation
  errors. A validation RMSE above 1.5 times the model's published validation RMSE is flagged in the results; the
  model is not refitted.

## 10. Hourly rebuild check, stage 2 (registered criterion unchanged)

After this amendment is registered and before any future data are examined:
- For each region, 1985–2014, rebuilt versus actual hourly values: NYUS.1 hardiness RMSE and bias per cultivar,
  and differences in false-spring frequency and onset date.
- Criterion: hardiness RMSE ≤ 1.0 °C and |ΔFSF| ≤ 0.05. If it fails, direct-route results are flagged.
- Stage 1 context: season-end chill agrees within about 1% (median), but mid-season running totals differ by up to 12
  portions at some cells.

## 11. Firewall

- `configs/firewall.yaml` records `amendment_registered: false`. Code that would compute false-spring outcomes on
  study-region weather calls `coldvine.firewall.check`, which raises until the amendment's OSF reference is entered.
- The code commit implementing this amendment is recorded at registration.
