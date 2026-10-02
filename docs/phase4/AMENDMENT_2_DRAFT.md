# Amendment 2 to the preregistration: *V. amurensis* fitting protocol (final draft for registration)

**Registration amended:** "Winter temperature variability, false-spring risk and snow-insulated root-zone risk
for cold-hardy grapevines across six regions, 1950–2100", OSF registration doi:10.17605/OSF.IO/J2R4T, as amended by
Amendment 1 (`docs/phase4/AMENDMENT_1.md`; OSF link to be added).
**Purpose:** fix, before any fit is run, how NYUS.1 parameters for *V. amurensis* are estimated, validated and used
(Amendment 1, section 7).
**Status:** the data arrived on 2026-10-02 and have been inventoried only: counts, dates, units and consistency
checks (`docs/phase4/amurensis_*.csv`). No model has been run on them. The choices below were made by the author on
2026-10-02.

---

## 1. Data

| Set | Source | Accessions | Winters | Size |
|---|---|---|---|---|
| Field LTE | J. Londo; Londo & Kovaleski 2017, *Am J Enol Vitic* 68:203–212 (doi:10.5344/ajev.2016.16090) | PI 588634, PI 588640 | 2012–13, 2013–14, 2014–15: 10, 14 and 11 sampling dates, both accessions on every date | 564 exotherms; 3–12 per accession and date |
| Lab deacclimation | A. Kovaleski; Kovaleski, Reisch & Londo 2018, *AoB PLANTS* 10:ply066 (doi:10.1093/aobpla/ply066) | PI 588632, PI 588635, PI 588641 | collections 2014–15 to 2016–17 | 17 experiments (Table S1); 730 rows, 677 after removing repeated day-0 rows |

- **The lab clones (PI 588632, PI 588641, PI 588635) are different accessions from the field accessions (PI 588634,
  PI 588640).** All five are *V. amurensis*. The fit treats the species as one group, as Kovaleski et al. 2018 did
  for the lab data.
- Checks so far (`docs/phase4/amurensis_checks.csv`):
  - The field compilation reproduces its 70 accession-date summaries and the original workbook means exactly.
  - All 17 Table S1 experiments are in the lab file, each with a length equal to its last sampling day.
  - The plan's chill portions agree with a recomputation from NEWA Geneva weather within 3.3 portions.
- The field data will also be checked against the figures and tables of Londo & Kovaleski 2017 once the article is
  saved. Any discrepancy is reported. The data are used as compiled unless J. Londo corrects them.

## 2. Cleaning rules (fixed before the fit)

**Field LTE**
- **One value per date:** the mean of all exotherms on that date, both accessions pooled (35 dates). This mirrors
  NYUS.1, which was fitted to per-date means.
- **Excluded:** the 12 exotherms of PI 588634 on 2013-03-31. The source workbook labels that run "NOT A GOOD RUN"
  (flag carried in the compilation's flags sheet). PI 588640's 7 exotherms that day, run in another freezer, are
  kept, so the value for that date rests on PI 588640 alone.
- **Kept:** the April 2014 samples (14, 17 and 30 April; 45 exotherms). The compilation flags them as possible
  spring-freeze sampling, since the 14 April run is labelled "pre freeze". They are field buds measured in spring and
  carry the late deacclimation the model must fit.
- Sampling dates as in the compilation's summary sheets.

**Lab deacclimation**
- LTE converted to negative °C. Day-0 rows kept once per collection: they are field hardiness at collection
  (A. Kovaleski, 2026-10-02: "Day=0 ... means field cold hardiness"), repeated under every temperature treatment.
- **Chill:** the plan's chill portions per collection. Sensitivity: portions recomputed from NEWA Geneva hourly
  weather, accumulated from 1 August.
- **Excluded:** the 13 °C treatment at 1,034.68 chill units, unless A. Kovaleski confirms a constant 13 °C. It is
  probably the plan's "4/22" alternating regime. The paper's chamber list has no 13 °C, and Table S1 uses it in no
  estimate.
- The 363.28-unit collection is kept with the plan's 9.2 portions. Its plan date (2016-12-25) is queried; the check
  does not use it.
- **Rates:** for each experiment, the slope of LTE on days (°C day⁻¹), day-0 rows included, as in Table S1.
  Sensitivity: slopes after removing points with a studentized residual ≥ 2.5 (the paper's rule).

## 3. Fit: NYUS.1 with the authors' grid-search protocol

- **Model and inputs** as registered (Amendment 1, sections 2–3):
  - season from 1 August, CH = −n on 1 August;
  - chill portions from hourly temperature from 1 August;
  - daily MaxC and MinC.
- **Weather:** NEWA Geneva hourly, the record used for NYUS.1 (in the NYUS.1 repository; it covers the three field
  winters).
- **Fixed, as in the authors' code:**
  - Ψ inflection of 66 chill portions, n = 6, T_opt 25 °C, T_max 40 °C, and the constant acclimation term 0.001;
  - m = |floor(mean of the 15 most negative per-date means)| in the fitting data.
- **Grid:** the authors' values, except a wider k_deacc range. *V. amurensis* had the highest deacclimation rates of
  the seven genotypes in Kovaleski et al. 2018, and the authors' ranges were set for other cultivars. In total
  10,160,640 combinations.

| Parameter (code name; paper name) | Values | Authors' original range |
|---|---|---|
| tliml (T_th,low) | −6, −4, −2, 0 | same |
| tlimh (T_th,high) | 6, 8, 10, 12, 14 | same |
| tlimb (b) | 6, 7, 8, 9, 10, 11 | same |
| b (g) | −2.3 to −1.7, step 0.1 | same |
| c (h) | 12 to 24, step 2 | same |
| kdeacc (k_deacc,max) | **1.3 to 3.0, step 0.1** | 1.9–2.4 Concord, 1.3–1.8 Cabernet Sauvignon, 1.7–2.2 Riesling (1.3–2.4 over all three) |
| a | 3.5, 4, 4.5, 5 | same |
| slp (d) | 2 to 7, step 1 | same |
| int (f) | 2, 3, 4, 5 | same |

- **Selection:** the lowest RMSE between predicted and observed per-date means, as in the authors' code (`which.min`
  of RMSE). Ties go to the lowest mean per-winter RMSE.
- **Edge rule:** if the best value of a parameter lies on the edge of its range, that range is extended by one step on
  that side and the search is repeated, once. This is reported. It is not in the authors' protocol; it is added
  because their ranges were set for other cultivars.
- **Reported:** for each parameter, whether the best value lies inside the authors' original range (the right-hand
  column above; for k_deacc, 1.3–2.4).
- **Sensitivity fits**, each with the same procedure. Their parameters and errors are reported beside the primary
  fit; the primary parameters are used in the study.
  1. Without the April 2014 samples (14, 17 and 30 April).
  2. The median instead of the mean on each date.
  3. The original workbook means (the exotherms inside the original AVERAGE ranges).
  4. One value per accession and date (70 values).
  5. PI 588634's 2013-03-31 run included.

## 4. Validation and the lab check (error metrics only; no refitting)

- **Leave one winter out:** fit on two winters, predict the third, for each of the three winters. Reported: RMSE,
  bias (observed − predicted) and r per held-out winter, and pooled.
- **Final parameters:** fitted on all three winters. These are the *V. amurensis* parameters used in the study, and
  they are listed in PARAM_SOURCES.md as fitted here.
- **Benchmark:** Concord's NYUS.1 parameters (the registered stand-in) on the same field data and weather. The report
  states whether the *V. amurensis* fit has the lower leave-one-winter-out RMSE.
- **Lab check, as registered in Amendment 1 (a check only; the lab data are not used to fit).** For each lab
  experiment except the excluded 13 °C one, the observed rate (section 2) is compared with the rate implied by the
  fitted NYUS.1 deacclimation terms, Ψ(portions at collection) × k_deacc(T).
  - The lab clones are different accessions from the field accessions, so this checks the species-level fit against
    other genotypes of the same species.
  - Reported: RMSE, bias and r of the rates, and the slope of observed on implied rates. Kovaleski et al. 2018
    report β = 0.828 for their own model.
  - Reported separately for experiments with T at or above the fitted temperature threshold T_th (deacclimation only
    in NYUS.1) and below it (where NYUS.1 would also acclimate).
- No result in this section changes the parameters or any analysis. The *V. amurensis* group is exploratory and is
  reported with these errors, whatever they show.

## 5. Use in the study

- **Regions: the four cold regions only** (Finger Lakes, Mountain Grove, Primorsky, Minusinsk), as for H-A1.
- **Events** as registered for the NYUS.1 cultivars (Amendment 1, section 4): the damage threshold is the predicted
  hardiness, never less hardy than the green-tissue minimum (−1.2 °C at LT50), with the post-budbreak window to the
  end of the season.
- **Budbreak:** no budbreak threshold exists for *V. amurensis*; Kovaleski et al. 2018 scored budbreak for *V.
  vinifera* and *V. riparia* only. Because the registered post-budbreak window runs to the end of the season, the
  event counts do not depend on a budbreak date. No budbreak date is reported for *V. amurensis*.
- **LT50 only:** no LT10 or LT90 parameters exist for *V. amurensis*.
- **Label:** "exploratory: *V. amurensis*, NYUS.1 fitted to two accessions at Geneva". The group is never pooled with
  Concord or the hybrids and enters no confirmatory hypothesis.

## 6. Firewall and timing

- The fit runs only after this amendment is registered. It uses field LTE and NEWA Geneva weather (inside the Finger
  Lakes box) and writes only parameters and error metrics.
- *V. amurensis* false-spring outcomes on study-region weather follow the fit, so they too come after this
  registration.

## 7. Open questions

- The author has asked A. Kovaleski about data sharing. Questions on the lab data follow: the 13 °C regime, the
  363.28 collection date, plan treatments missing from the file, how the chill portions were computed, the outlier
  list, and budbreak data. A few questions on the field data go to J. Londo.
- If an answer changes a rule above, the rule is revised before registration. Answers that arrive after registration
  are reported, not acted on.

## 8. Implementation

| Step | Code |
|---|---|
| Readers and cleaning rules | `coldvine.amurensis` (`read_deacc`, `split_day0`, `read_plan`, `read_field`, `field_means`), tested on synthetic data |
| Inventory and checks | `scripts/amurensis_inventory.py` |
| NYUS.1 model and inputs | `coldvine.hardiness` (`nyus1_season`, `nyus1_kdeacc`, `daily_inputs`) |
| Fit, leave-one-winter-out validation, lab check | to be written and tested on synthetic data before the fit; commit recorded at registration |
