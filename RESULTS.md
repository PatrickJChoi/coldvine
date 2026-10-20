# Results: winter variability, false springs and snow insulation for cold-hardy grapevines

Plain-language summary of the preregistered study (base registration doi:10.17605/OSF.IO/T39A5; Amendment 1
doi:10.17605/OSF.IO/AUWF7; Amendment 2 doi:10.17605/OSF.IO/CWUZH). Every number comes from the committed outputs in
`docs/phase5`, `docs/phase6` and `docs/phase6b`; the full record of decisions is in RESEARCH_LOG.md.

**Bottom line.** Historically, more variable winters went with more false springs at the station-corrected sites
(H-A1 supported as registered), but post hoc checks show this link only in the Finger Lakes. By 2071–2100 (SSP2-4.5),
false springs for Concord, Cabernet Sauvignon and Riesling are not projected to increase by as much as the pre-set
smallest effect of interest (10 percentage points) in any of the four cold regions; the only robust increase is about
2 points, from a near-zero baseline, for Riesling in Primorsky (one of the two ensembles). Winter variability is
projected to fall in all four cold regions (robustly in the Finger Lakes and Minusinsk), and Concord's false-spring
risk does not rise more with variability, or with warming, than that of Cabernet Sauvignon or Riesling. For buried
vines, the change in days per winter with root-zone frost is: Primorsky +0.4 on a baseline of 25.7 (milder air and
thinner snow nearly cancel); Minusinsk +0.3 on a baseline of 0.9 (thinner snow outweighs milder air, but the sign
differs between models); Finger Lakes and Mountain Grove 0 (the soil essentially never reaches the threshold, now or in
future).
Results for buds in the Russian regions rely on hardiness models never tested there.

**Confirmatory** results test a hypothesis registered before the data were seen, with a pre-set decision rule.
**Descriptive** and **exploratory** results are reported for context and decide nothing.

All vine outcomes are **"potential if uncovered"**: what a hardiness model predicts for buds left exposed, not
observed damage.

---

## The questions in brief

- **Project A:** do false springs (buds lose cold hardiness in a warm spell, then a frost hits them) depend on how
  *variable* winters are, and will warming make them more common, especially where winters are steadily cold today
  (Primorsky in the Russian Far East, the Minusinsk basin in southern Siberia)? Is the cold-origin grape Concord more
  exposed than the European wine grapes Cabernet Sauvignon and Riesling?
- **Project B:** for vines buried over winter, does warming's loss of insulating snow outweigh the milder air, so that
  roots are exposed to lethal frost as often or more often?

Regions: Finger Lakes (NY), Mountain Grove (MO), Primorsky, Minusinsk (the four cold regions); Tampa and the Santa
Cruz Mountains (descriptive only). Futures: SSP2-4.5 in 2071–2100 is the primary scenario and period; SSP2-4.5
2041–2070 and SSP5-8.5 in both periods are secondary.

## Verdicts at a glance

| Hypothesis | Type | Registered verdict |
|---|---|---|
| H-A1: more variable winters, more false springs (historical) | confirmatory | **Supported** (site level decides); rests on the Finger Lakes alone – see caveats |
| H-A2a: winter variability has increased in Mountain Grove (historical) | confirmatory | **Refuted** |
| H-A4a: Concord's false-spring risk rises more with variability than vinifera's (historical) | confirmatory | **Refuted** |
| H-A2b: winter variability will increase (Finger Lakes, Mountain Grove) | confirmatory | Finger Lakes **refuted**; Mountain Grove **no robust change** |
| H-A3: false springs will become more common in the steady-cold regions | confirmatory | Primorsky **refuted**; Minusinsk **no robust change** |
| H-A4b: Concord's future increase will exceed vinifera's (steady-cold regions) | confirmatory | **Refuted** in both regions |
| H-B1: does the snow effect outweigh the air effect for buried vines? | descriptive | Finger Lakes, Minusinsk: snow effect dominates; Primorsky: not robust; Mountain Grove: per-model only |

The hardiness models behind every Primorsky and Minusinsk result for buds are untested outside North America (see
Limitations).

---

## Historical results (1951–2025)

### H-A1 – supported, at site level only (confirmatory)

**In plain words: the link between variable winters and false springs is seen in the Finger Lakes; without the Finger
Lakes the estimate is about zero** (post hoc check, below).

The registered effect: at the 14 station-corrected sites, one standard deviation more winter variability raises the
chance of a Concord false spring by **6.8 percentage points (95% CI 2.8–10.8)**, above the pre-set smallest effect of
interest (5 points). For context, the same fit averaged over the regions other than Primorsky (which has no false
springs) gives +9.6 points. The registration makes the site-level result decisive, so H-A1 is **supported**. It must always be read with:

- **area level (ERA5-Land grid) not supported:** −0.5 points (CI −2.3 to +1.2);
- supported with the LT10 damage threshold, the Nov–Apr variability window and UTC days;
- **inconclusive with LT90**;
- **CI below the effect of interest with raw ERA5-Land** at the same sites (no station correction);

  The result therefore depends on the station correction, which makes nights at the stations 1–2.5 °C colder than
  ERA5-Land (a known ERA5-Land warm bias in basins and valleys). Figure (d) shows the fitted relationship and the
  binned shares.

- in figure (d), the raw binned false-spring shares rise at low and middle variability but not at the highest values,
  which the fitted curve (averaged over sites and seasons) smooths over. A **post hoc** diagnostic (not registered;
  `scripts/posthoc_fig_d_by_region.py`, figure below) shows that this flattening mainly reflects region composition:
  of the 184 site-seasons more than 1 SD above the mean, 140 are from Minusinsk, where false springs are rare (14% of
  seasons), and 14 from Primorsky, where the model predicts none. Within regions the relationship
  is not uniform: the share rises with variability in the Finger Lakes (33–41% in the low bins, 63% in the 1.0–1.5 SD bin), is flat at 8–17% in Minusinsk
  with a lower share in its highest bin (6%, 16 seasons), falls across Mountain Grove's narrow range (67% to 43%), and
  is zero throughout Primorsky. With region removed (each outcome and WVI minus its region mean), the binned shares
  rise, though not steadily (least-squares slope +0.024 per SD, a linear-probability slope not comparable with the
  registered estimate). In plain words: within regions, the positive relationship appears mainly in the Finger
  Lakes. H-A1 remains supported as registered.
- **Leaving out one region at a time (post hoc**, `scripts/posthoc_ha1_loro.py`**; registered model refitted, decides
  nothing):** effect per SD of variability, in percentage points (95% CI):
  - all regions (registered): +6.8 (2.8 to 10.8);
  - without the Finger Lakes: **+0.4 (−5.0 to +5.8)**;
  - without Minusinsk: +7.3 (3.1 to 11.6);
  - without Mountain Grove: +7.5 (3.8 to 11.3);
  - without Primorsky: +8.2 (3.4 to 13.1).

  The site-level result therefore rests on the Finger Lakes. Without them the estimate is close to zero, and its CI
  spans the effect of interest (5 points) as well as zero.
- **Primorsky in the registered fit (post hoc check):** Primorsky has no false spring in any season, so its region
  term cannot be estimated (perfect separation). The fitting routine stops without converging, with that term near
  −21 on the logit scale (fitted probabilities below 1e-10); the warning was suppressed in the registered run. This
  does not affect the variability coefficient or its standard error: refitting without Primorsky's seasons, keeping
  the same standardization, gives the same coefficient (0.514) and an SE that differs only in the fourth decimal
  (0.1637 vs 0.1639, from the number of clusters). It does affect the size of the reported effect: the registered
  average marginal effect averages over all site-seasons, and Primorsky's 28.6% contribute almost zero. Averaged
  over the other regions only, the same fit gives +9.6 points per SD.

![post hoc diagnostic for figure d](docs/figures/posthoc_fig_d_by_region.png)

![H-A1](docs/figures/fig_d_ha1_historical.png)

### H-A2a – refuted (confirmatory)

Winter variability at Mountain Grove's stations **fell** (Sen's slope −0.003 °C/yr; total −0.22 °C over 1951–2025,
CI −0.41 to −0.02; modified Mann–Kendall p = 0.025), the opposite of the registered direction, as most of the
literature expected. Variability also fell in every other region (descriptive). The raw station sensitivity agrees
in direction (−1.32 °C), but its trend is likely inflated by the change of observation time from 17:00 to 07:00 in
1988 (record not homogenized): in a **post hoc** check, the raw station's winter variability exceeds the
station-corrected series at the same station by 1.04 °C on average before the change and by 0.28 °C after it, and
within each period the raw trend is small (−0.17 °C over 1951–1987, −0.13 °C over 1989–2025, scaled to 74 years).

### H-A4a – refuted (confirmatory)

Concord's false-spring risk does **not** rise more steeply with variability than that of Cabernet Sauvignon or Riesling
(contrasts −1.7 and −1.5 points; both CIs below the effect of interest). In several sensitivities Concord's slope is
significantly smaller.

## Future results (2071–2100, SSP2-4.5)

Each model's projected change is applied to the historical weather at each site (quantile delta mapping), and the
change is judged by IPCC AR6 robustness in each of two ensembles (NEX-GDDP-CMIP6, 29 models; ISIMIP3b, 12 models),
after screening out models that misrepresent each region's winters.

### H-A3 – refuted (Primorsky), no robust change (Minusinsk) (confirmatory)

![false-spring change](docs/figures/fig_a_false_spring_change.png)

- **Primorsky.** **First caveat: the hardiness models are untested outside North America.**
  The model predicts essentially **no false springs there now or in the future** (change ≈ +0.01), so
  H-A3 is refuted by equivalence. Primorsky's cold, dry winters accumulate chill slowly, so buds stay very hardy until
  April and lose hardiness only after the frosts end.
  - Caveat: the registration warns that refutation by equivalence is not conservative, because site false-spring
    counts are probably biased low.
  - With a zero baseline, any tiny change counts as "significant" in the robustness test; one weighted-ensemble
    sensitivity therefore shows a spurious "product-dependent" result from a +0.008 change.
- **Minusinsk.** **First caveat: the hardiness models are untested outside North America.**
  False springs become *less* frequent (median −0.11 in both ensembles), but fewer than 66% of models
  show a significant change, so the registered verdict is **no robust change**.
- Finger Lakes and Mountain Grove (two-sided, reported): no increase; Mountain Grove decreases in every model
  (−0.23 to −0.28) but just misses the 66% significance share.

### H-A4b – refuted (confirmatory)

**First caveat: the hardiness models are untested outside North America.**
In both steady-cold regions, Concord's projected change does not exceed that of either vinifera cultivar, in every
route, ensemble, scenario and period (one weighted-ensemble exception, contrary in direction).

### H-A2b – refuted (Finger Lakes), no robust change (Mountain Grove) (confirmatory)

Winter variability is projected to **fall** by about 21% in the Finger Lakes (robust in both ensembles) and by about
7–8% in Mountain Grove (models disagree).

### Midwinter kill, alongside the steady-cold results (registered rule)

*Midwinter kill* means that, on at least one day before the buds start to lose hardiness, the night's minimum
temperature falls below the predicted LT50, the temperature at which half the buds die. It is predicted bud damage,
not vine death, and growers often compensate by leaving more buds when pruning.

![midwinter kill](docs/figures/fig_b_midwinter_kill.png)

**First caveat: the hardiness models are untested outside North America.**
In Minusinsk, uncovered buds are predicted to be killed in midwinter in almost every season, now and in 2071–2100,
for all three cultivars. Spring frost there is a secondary concern for uncovered vines; burial is what matters. In
Primorsky midwinter kill roughly halves by 2071–2100 (Concord 0.30 → 0.13–0.15; Cabernet Sauvignon 0.87 → 0.51–0.59;
Riesling 0.72 → 0.32–0.38).

### H-B1 – buried vines: air vs snow (descriptive)

![H-B1](docs/figures/fig_c_hb1_effects.png)

The registered rule (PREREGISTRATION.md, verbatim): *(descriptive) "snow effect dominates" where snow effect >
−(air effect) in ≥ 80% of the screened models **and** S1 and S2 agree on sign*; otherwise *reported as "not robust"*.
No smallest effect of interest is registered for H-B1, so changes are reported as numbers only, without calling them
meaningful or negligible. **H-B1 describes relative change, not absolute root-kill risk:** the soil temperatures are
ERA5-Land's natural-ground soil layers with no burial mound (a +1.1 °C mound offset from one site is a sensitivity
only), and the −5.8 °C threshold is the root LT50 of own-rooted *vinifera* (Gale & Moyer 2017, abstract; not
verified against the full text); rootstock and hybrid roots are likely hardier. The hardiness models are not used
here. Days per winter with root-zone (7–28 cm) soil below −5.8 °C, SSP2-4.5 2071–2100; median
[range] over the snow-screened models, with S1 (the climate models' own snow) as the primary snow source:

| Region | Baseline (1985–2014) | Air effect | Snow effect | Net change | Net, relative to baseline | Verdict |
|---|---|---|---|---|---|---|
| Primorsky | 25.7 | −21.2 [−21.7, −12.1] | +27.1 [+14.9, +38.6] | +0.4 [−9.9, +2.7] | +1.7% | not robust (snow > −air in 3 of 4 models) |
| Minusinsk | 0.9 | −0.6 [−0.7, −0.5] | +5.8 [+2.1, +9.8] | +0.3 [−0.5, +1.2] | +35% | snow effect dominates (4 of 4; S1 and S2 agree) |
| Finger Lakes | 0.0 | 0.0 | +1.4 [+0.5, +4.4] | 0.0 | undefined (zero baseline) | snow effect dominates* (4 of 4) |
| Mountain Grove | 0.0 | 0.0 | +0.1 [0.0, +0.1] | 0.0 | undefined (zero baseline) | per-model results only (2 models pass Rule B) |
| Tampa, Santa Cruz Mtns | 0.0 | 0.0 | 0.0 | 0.0 | undefined | not applicable (no snow); the registered wording yields "not robust", because S2 cannot run without snow and the sign condition cannot be met |

S2 cross-check (degree-day snow model calibrated on ERA5-Land's own temperature and precipitation; corrected run, see
Correction below): net change Primorsky +0.3 [−0.3, +3.6] days (S2 baseline 8.1), Minusinsk +0.8 [−0.1, +1.9] (S2
baseline 0.3); snow effect Primorsky +27.5 [+7.6, +42.6], Minusinsk +7.5 [+0.7, +18.4], Finger Lakes +1.4 [+0.8, +10.6].

- **Primorsky** is a near-cancellation of two large effects: milder air removes about 21 frost days per winter and
  thinner snow adds about 27; the net change is close to zero (−9.9 to +2.7 days across models).
- **Minusinsk:** the direction of both effects is consistent across all models and both snow methods (thinner snow
  raises exposure, milder air lowers it, and the snow effect is the larger), but the magnitude of the net change is
  highly uncertain: −0.5 to +1.2 days with S1 and −0.1 to +1.9 days with S2, so its sign differs between models.
- \*Finger Lakes soil essentially never reaches −5.8 °C today, so warming cannot lower exposure (the air effect is
  fixed at zero) and any snow loss counts as "snow dominates" under the registered rule.
- **Why air + snow ≠ net** (e.g. Minusinsk −0.6 + 5.8 vs +0.3): exposure counts days below a threshold, so the two
  effects interact. Thinner snow adds frost days only when the air is cold enough, and warmer future air removes most
  of those days.

## What this means for growers

- **Variable winters are not getting worse.** Day-to-day winter temperature swings have been falling and are projected
  to keep falling, consistent with most climate studies.
- **False springs are not projected to become more frequent** in the cold regions studied; in Mountain Grove and
  Minusinsk they become less frequent. In steadily cold Primorsky the hardiness model predicts almost none.
- **Concord is not more at risk than Cabernet Sauvignon or Riesling** in these analyses, historically or in future.
- **The bigger threat to uncovered vines in the steady-cold regions is midwinter kill** (predicted near-certain in
  Minusinsk, falling in Primorsky; hardiness models untested there).
- **For buried vines:** in Primorsky, milder air and thinner snow nearly cancel (net +0.4 days per winter on a baseline
  of 25.7). In Minusinsk, the snow effect is about nine times the air effect, but the net change is +0.3 days on a
  baseline of 0.9, and its sign differs between models.

## Secondary and exploratory groups

- **Cold-climate hybrids** (Brianna, Frontenac, La Crescent, Marquette, Petite Pearl; WAUS.2 refit; secondary,
  dormant-bud false springs only, a **lower bound**): no robust increase anywhere. Decreases in the Finger Lakes and
  Mountain Grove (robust in at least one ensemble for most hybrids); near zero in Minusinsk and Primorsky (hardiness
  models untested there).
- ***V. amurensis* (exploratory: NYUS.1 fitted to two accessions at Geneva):** the fit predicts *V. amurensis*
  hardiness better than Concord's parameters (leave-one-winter-out RMSE 3.24 vs 4.43 °C), but its individual
  parameters are poorly identified and must not be interpreted. Projections as set out in Amendment 2, section 5 (four
  cold regions, LT50 only, no budbreak date; figure a), SSP2-4.5 2071–2100, median change NEX / ISIMIP:
  - baseline false-spring frequency is high: Mountain Grove 0.92, Finger Lakes 0.82, Minusinsk 0.65, Primorsky 0.11;
  - Mountain Grove −0.38 / −0.37 (robust decrease in both ensembles); Minusinsk −0.21 / −0.28 and Primorsky
    −0.03 / −0.05 (no robust change); Finger Lakes +0.06 / +0.06 (no robust change in NEX; models conflict in ISIMIP);
  - midwinter kill of uncovered buds: Minusinsk 1.00 → 0.94, Primorsky 0.41 → 0.19, Finger Lakes 0.11 → 0.00.

  The historical false-spring frequency is high in the fluctuating regions and low in Primorsky. Kovács et al.
  (2003) found early budbreak and heavy spring-frost damage in *V. amurensis* hybrids in southern Missouri, which
  is consistent with the first part; this comparison is exploratory and subject to the next caveat. The fit predicts
  midwinter kill in 41% of Primorsky winters, within the species' native range. One possible explanation (untested):
  the Geneva winters behind the fit do not reach the species' full hardiness. Either way, its absolute kill and
  false-spring levels in Primorsky and Minusinsk are not credible. These results decide nothing and are never pooled with Concord or the
  hybrids.

## Limitations

- **The hardiness models are untested outside North America** (calibrated in New York, Washington and Wisconsin);
  this is the first caveat on every Primorsky and Minusinsk result for buds. All outcomes are model predictions for
  uncovered buds ("potential if uncovered").
- **Plausibility check in the Finger Lakes (post hoc;** `scripts/posthoc_fl_midwinter_kill.py`**).** Documented
  severe winter injury to Finger Lakes *vinifera*:
  - a single January 2004 event (Martinson and White 2004, as cited by OMAFRA, *Impacts of cold temperatures on
    wine grapes*);
  - the 2004–05 winter (Cornell Chronicle, 16 January 2007; possibly the same event under a different label);
  - January–February 2014 (Martinson, Walter-Peterson and Haggerty, *Winter Injury 2014 Wrap Up*, Finger Lakes
    Grape Program, 20 August 2014: 15–100% bud mortality in Finger Lakes *vinifera*);
  - February 2015 (Walter-Peterson, Finger Lakes Grape Program, 18 March 2015: 31% primary-bud injury in
    Riesling, eight sites);
  - January 2022 (Finger Lakes Grape Program quarterly report, April–June 2022: most *vinifera* damaged).

  The model predicts midwinter kill in each of these seasons. For Riesling it predicts kill at 3–4 of the 4 sites in
  2005, 2014, 2015 and 2022, and at 2 sites in 2004; for Cabernet Sauvignon at all 4 sites in all five. But the
  check is weak: the model also predicts kill often. Riesling shows kill at 3 or more sites in 5 of the 26 seasons
  since 2000 (the fifth is 2011, for which no report was found); Cabernet Sauvignon shows kill at all 4 sites in 8.
  No systematic record of injury-free winters exists, so false alarms cannot be counted. The documented severe
  years are therefore captured, but the model's ability to tell severe winters from ordinary ones is not
  established.
- Station correction fixes temperature distributions, not day-to-day sequences; ERA5-Land is too smooth in valleys, so
  false-spring counts are probably biased low. This matters most for the refutations by equivalence (H-A3 Primorsky).
- H-A1 depends on the station correction and on the Finger Lakes (see above).
- The registered H-A1 script suppressed a non-convergence warning (Primorsky's region term cannot be estimated
  because Primorsky has no false springs); the estimate and its SE are unaffected. A post hoc audit reran every
  script that suppressed warnings, with warnings on (`docs/audit/`, RESEARCH_LOG.md 2026-10-17); no warning
  affects a reported number.
- The direct-route sensitivity is flagged in the Santa Cruz Mountains and Mountain Grove (the hourly rebuild failed its
  check there) and for NEX in Minusinsk (shared cold bias).
- The day definition did not fully cancel in two checks (Primorsky mean Tmin, Minusinsk winter variability).
- 29 of the 30 registered NEX models (CMCC-CM2-SR5 unavailable; logged deviation).
- Project B: B3 is a statistical soil model (validated on held-out low-snow winters, RMSE 1.2–1.9 °C at 7–28 cm; no
  pass/fail threshold was set beforehand). Future inputs partly fall outside its training data: the share of future
  Nov–Apr days with any B3 input (7-day or 30-day air temperature, snow) outside the range seen in that month's
  1985–2014 data is 6% in Minusinsk, 7% in Primorsky, 12% in the Finger Lakes and 18% in Mountain Grove with S1 snow
  (median over models; S2: 8%, 8%, 15%, 18%). The model was not changed;
  snow-envelope screening in Minusinsk and Primorsky rests on ERA5-Land alone; Mountain Grove has only two
  snow-screened models.
- Several analysis details the registration did not specify were fixed as logged interpretations before the
  corresponding data were analysed (RESEARCH_LOG.md); none was registered as an amendment.
- The B3 soil-model form, the S2 calibration and the ensemble-weighting setup were not preregistered. They were
  committed to version control (commit afbd747) after the future-scenario files had been downloaded but before any
  was read; the download scripts store only bytes and checksums. This order rests on commit times and cannot be
  independently verified from file-access logs.

## Correction (2026-10-14)

The first run of the Project B snow adjustment contained an implementation error. The multiplicative quantile-delta
step (used for precipitation in S2 and for snow in S1) divided the model's future quantile by its historical one with
no trace threshold or ratio cap, so where a wet reference day met an almost-dry model quantile the ratio exploded
(future precipitation up to 4.5e9 mm/day in Minusinsk). This invalidated the S2 cross-check. It was found after the
first results had been reported and fixed before any rerun, using published defaults only: the precipitation trace of
0.1 mm/day from ISIMIP3BASD (Lange 2019) and the trace handling and ratio cap of Cannon's QDM in the MBC R package
(Cannon et al. 2015), applied to every multiplicative use in all regions and models. S1 changed slightly (snow effect
by at most 3.2 days; Minusinsk net change +0.8 → +0.3); S2 changed throughout; no H-B1 verdict changed. The superseded
numbers are kept in RESEARCH_LOG.md only. Project A (temperatures, additive adjustment) was unaffected.

## AI use

Claude Code (Anthropic) wrote analysis code, processed data, screened literature and drafted text. Claude
(Anthropic), via the Claude app, advised on study design and reviewed documents. The author reviewed all decisions
and takes full responsibility for the work. Claude is not an author.

Figures: `scripts/make_figures.py` (no new analysis); post hoc diagnostics: `scripts/posthoc_fig_d_by_region.py`,
`scripts/posthoc_fl_midwinter_kill.py`.
