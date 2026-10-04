# Amendment 2 to the preregistration: *V. amurensis* fitting protocol (version submitted for registration)

**Registration amended:** "Winter temperature variability, false-spring risk and snow-insulated root-zone risk
for cold-hardy grapevines across six regions, 1950–2100", OSF registration **doi:10.17605/OSF.IO/J2R4T**
(registered 2026-09-30; project https://osf.io/k6ecj). Registered commit `c4a12cf`, tag `prereg-osf`,
PREREGISTRATION.md SHA-256 `7b6e82424f2cab433861ab62a06cc6221a658cfdf60850449e5dadb40c338106`.

**As amended by:** Amendment 1, OSF registration **doi:10.17605/OSF.IO/QZ7SM** (registered 2026-10-03; project
https://osf.io/f52k7), file `AMENDMENT_1_879c0e4.md`, commit `879c0e4`, SHA-256
`4f7403895032144c8165691536c8f8b93be7f5a7ee1f58c0c983b7805987adb6`.

**Note on the registered files:** the registration doi:10.17605/OSF.IO/J2R4T holds the repository at commit
c4a12cf (`coldvine_repo_c4a12cf.zip`, SHA-256 `167f8c9fff7e77701638a0a93b0e51d6d29bba8ed0bb7b9d9a0a134ce511dcc2`)
and a separate file, `PREREGISTRATION_registered_99a5ec8.md` (SHA-256
`d3ae1111ebf8e89c0811814104d85b6f604375469f92ba4b505e79cde1e68250`), the same document at the earlier commit
99a5ec8. They differ only in a closing section 12 and its pointer in the author line, both absent from c4a12cf, and
in two table cells ('—' in 99a5ec8, '-' in c4a12cf). The analysis plan is the same; this amendment amends the
c4a12cf version. Section 12 of the 99a5ec8 copy is the AI-use statement, restated for the whole study in section 9.

**Purpose:** fix, before any fit is run, how NYUS.1 parameters for *V. amurensis* are estimated, validated and used
(Amendment 1, section 7).

**Status:** the data arrived on 2026-10-02 and have been inventoried and checked only: counts, dates, units,
consistency checks and a comparison with the values stated in Londo & Kovaleski 2017
(`docs/phase4/amurensis_*.csv`). No model has been run on them. The author made the choices below on 2026-10-02 and
revised them on 2026-10-04, before any fit, so that the primary fit uses the data as published (section 2).

---

## 1. Data

| Set | Source | Accessions | Winters | Size |
|---|---|---|---|---|
| Field LTE | J. Londo; Londo & Kovaleski 2017, *Am J Enol Vitic* 68:203–212 (doi:10.5344/ajev.2016.16090) | PI 588634, PI 588640 | 2012–13, 2013–14, 2014–15: 10, 14 and 11 sampling dates, both accessions on every date | 564 exotherms; 3–12 per accession and date |
| Lab deacclimation | A. Kovaleski; Kovaleski, Reisch & Londo 2018, *AoB PLANTS* 10:ply066 (doi:10.1093/aobpla/ply066) | PI 588632, PI 588635, PI 588641 | collections 2014–15 to 2016–17 | 17 experiments (Table S1); 730 rows, 677 after removing repeated day-0 rows |

- **The lab clones (PI 588632, PI 588641, PI 588635) are different accessions from the field accessions (PI 588634,
  PI 588640).** All five are *V. amurensis*. The fit treats the species as one group, as Kovaleski et al. 2018 did
  for the lab data.
- Checks (`docs/phase4/amurensis_checks.csv`):
  - The field compilation reproduces its 70 accession-date summaries and the original workbook means exactly.
  - **Against Londo & Kovaleski 2017:** the mean of the two accession means, each the original workbook mean, agrees
    within 0.05 °C with the *V. amurensis* values stated on p. 208: the greatest hardiness of each winter (−26.5,
    −31.0 and −32.6 °C) and the loss of 5.4 °C in mid-January 2013. Each winter's first value lies in the paper's
    range for all species (pp. 207–208), and the accessions match Table 1.
  - **Sampling periods (p. 205):** the compiled dates end on 30 April 2014, after the published end of 17 April
    2014. The first 2012–13 sample is dated 10 Nov 2012 in the compilation (freezer runs on 8 and 9 Nov), and the
    published period starts on 6 Nov. The other ends match.
  - All 17 Table S1 experiments are in the lab file, each with a length equal to its last sampling day.
  - The plan's chill portions agree with a recomputation from NEWA Geneva weather within 3.3 portions.

## 2. Cleaning rules (fixed before the fit)

**General rule** (author, 2026-10-04): the field data as published by Londo & Kovaleski 2017 are the primary
version. Anything that differs from them is a sensitivity fit (section 3).

**Field LTE: primary fitting data**
- **One value per date: the mean of the two accession means, as in the paper.** Each accession's value is its
  original workbook mean (the exotherms inside the original AVERAGE range); their mean reproduces the published values
  (section 1). NYUS.1 was likewise fitted to per-date means. This replaces the author's choice of 2026-10-02 (all exotherms of both
  accessions pooled; commit a2e3ef6), made before any fit; the pooled mean is now a sensitivity fit.
- **Dates: the published sampling periods** (p. 205): 6 Nov 2012 to 31 March 2013, 14 Nov 2013 to 17 April 2014
  and 14 Nov 2014 to 1 April 2015, with the dates of the compilation's summary sheets.
  - **30 April 2014 is excluded** (both accessions; 9 exotherms). It lies after the published end of sampling, and
    the paper ends collections when budbreak was evident, so these buds were probably breaking. **This reverses the
    author's earlier choice (2026-10-02) to keep it, made before any fit.**
  - 14 and 17 April 2014 are kept: they lie inside the published period. The compilation flags them, with 30 April,
    as possible spring-freeze sampling (the 14 April run is labelled "pre freeze").
  - The first 2012–13 sample keeps its compiled date, 10 Nov 2012, which lies inside the published period. The
    paper's 6 Nov is the start of sampling for all 33 genotypes. The date is queried with J. Londo (section 7).
- **PI 588634's run of 2013-03-31 is included**, as in the published means: all 12 of its exotherms are inside the
  original AVERAGE range. The source workbook labels the run "NOT A GOOD RUN" (freezer 1). **This reverses the
  author's earlier choice (2026-10-02) to exclude it, made before any fit.** Excluding it is a sensitivity fit.
- **Exotherms outside the original AVERAGE ranges** are not in the published means, so they are not in the primary
  fit: 6 exotherms on five accession-dates. Two of them are PI 588634's two coldest exotherms of 2014-04-02, left
  out by a range that looks like an error. They enter the pooled and median sensitivity fits.
- **Result:** 34 dates (10, 13 and 11 per winter), 68 accession means, 549 exotherms.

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
  - m = |floor(mean of the 15 most negative per-date values)| in the fitting data.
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

- **Selection:** the lowest RMSE between predicted and observed per-date values, as in the authors' code
  (`which.min` of RMSE). Ties go to the lowest mean per-winter RMSE.
- **Edge rule:** if the best value of a parameter lies on the edge of its range, that range is extended by one step on
  that side and the search is repeated, once. This is reported. It is not in the authors' protocol; it is added
  because their ranges were set for other cultivars.
- **Reported:** for each parameter, whether the best value lies inside the authors' original range (the right-hand
  column above; for k_deacc, 1.3–2.4).
- **Sensitivity fits**, each with the same procedure, on the primary fitting data except as stated. Their parameters
  and errors are reported beside the primary fit; the primary parameters are used in the study.
  1. Without the April 2014 samples: 14 and 17 April also excluded (32 dates).
  2. With 30 April 2014 (35 dates).
  3. All exotherms pooled: the mean of all exotherms of both accessions on each date, including those outside the
     original ranges (the per-date value chosen on 2026-10-02).
  4. Accession medians: the median of each accession's exotherms in place of its original mean.
  5. One value per accession and date (68 values).
  6. Without PI 588634's run of 2013-03-31 (that date then rests on PI 588640 alone).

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
- By the author's choice, the hardiness validation and stage 2 of the hourly check (Amendment 1, sections 9 and 10)
  also run only after this registration.

## 7. Open questions

- The author has asked A. Kovaleski about data sharing. Questions on the lab data follow: the 13 °C regime, the
  363.28 collection date, plan treatments missing from the file, how the chill portions were computed, the outlier
  list, and budbreak data.
- Questions on the field data go to J. Londo, among them the first 2012–13 sampling date and the end of sampling in
  2013–14.
- Answers that arrive after registration are reported, not acted on.

## 8. Implementation

| Step | Code |
|---|---|
| Readers and cleaning rules | `coldvine.amurensis` (`read_deacc`, `split_day0`, `read_plan`, `read_field`, `field_means`, `species_means`, `in_published_period`), tested on synthetic data |
| Inventory, checks and counts of the fitting data | `scripts/amurensis_inventory.py` (commit `8e73654`) |
| NYUS.1 model and inputs | `coldvine.hardiness` (`nyus1_season`, `nyus1_kdeacc`, `daily_inputs`) |
| Fit, leave-one-winter-out validation, lab check | to be written and tested on synthetic data after registration and before the fit; the commit used is recorded in RESEARCH_LOG.md |

## 9. AI-use statement (whole study)

This statement applies to the whole study: the preregistration (doi:10.17605/OSF.IO/J2R4T), its amendments and the
analysis code. It restates section 12 of the 99a5ec8 copy of the preregistration (see the note at the top), which
the registered c4a12cf version does not contain.

Claude Code (Anthropic; model Claude Opus 5.5), an AI coding assistant, was used to write analysis code, process
data and screen literature, and to draft the text of the preregistration and its amendments. Code was verified with
automated tests and against independent calculations. Claude (Anthropic), via the Claude app, was used for advice on
study design and for review of these documents. The author reviewed all decisions and these documents and takes full
responsibility for the content. Claude is not an author.
