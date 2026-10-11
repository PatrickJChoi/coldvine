# Results: winter variability, false springs and snow insulation for cold-hardy grapevines

Plain-language summary of the preregistered study (base registration doi:10.17605/OSF.IO/T39A5; Amendment 1
doi:10.17605/OSF.IO/AUWF7; Amendment 2 doi:10.17605/OSF.IO/CWUZH). Every number comes from the committed outputs in
`docs/phase5`, `docs/phase6` and `docs/phase6b`; the full record of decisions is in RESEARCH_LOG.md.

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
| H-A1: more variable winters, more false springs (historical) | confirmatory | **Supported** (site level decides) – with caveats below |
| H-A2a: winter variability has increased in Mountain Grove (historical) | confirmatory | **Refuted** |
| H-A4a: Concord's false-spring risk rises more with variability than vinifera's (historical) | confirmatory | **Refuted** |
| H-A2b: winter variability will increase (Finger Lakes, Mountain Grove) | confirmatory | Finger Lakes **refuted**; Mountain Grove **no robust change** |
| H-A3: false springs will become more common in the steady-cold regions | confirmatory | Primorsky **refuted**; Minusinsk **no robust change** |
| H-A4b: Concord's future increase will exceed vinifera's (steady-cold regions) | confirmatory | **Refuted** in both regions |
| H-B1: does the snow effect outweigh the air effect for buried vines? | descriptive | Finger Lakes, Minusinsk: snow effect dominates; Primorsky: not robust; Mountain Grove: per-model only |

---

## Historical results (1951–2025)

### H-A1 – supported, at site level only (confirmatory)

At the 14 station-corrected sites, one standard deviation more winter variability raises the chance of a Concord
false spring by **6.8 percentage points (95% CI 2.8–10.8)**, above the pre-set smallest effect of interest (5 points).
The registration makes the site-level result decisive, so H-A1 is **supported**. It must always be read with:

- **area level (ERA5-Land grid) not supported:** −0.5 points (CI −2.3 to +1.2);
- supported with the LT10 damage threshold, the Nov–Apr variability window and UTC days;
- **inconclusive with LT90**;
- **CI below the effect of interest with raw ERA5-Land** at the same sites (no station correction).

So the result depends on the station correction, which makes nights at the stations 1–2.5 °C colder than ERA5-Land
(a known ERA5-Land warm bias in basins and valleys). Figure (d) shows the fitted relationship; the raw binned shares
rise at low and middle variability but not at the highest values, which the averaged model curve smooths over.

![H-A1](docs/figures/fig_d_ha1_historical.png)

### H-A2a – refuted (confirmatory)

Winter variability at Mountain Grove's stations **fell** (Sen's slope −0.003 °C/yr; total −0.22 °C over 1951–2025,
CI −0.41 to −0.02; modified Mann–Kendall p = 0.025), the opposite of the registered direction, as most of the
literature expected. Variability also fell in every other region (descriptive). The raw station sensitivity agrees
(−1.32 °C), though that record changed its observation time in the 1980s.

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

- **Primorsky:** the model predicts essentially **no false springs there now or in the future** (change ≈ +0.01), so
  H-A3 is refuted by equivalence. Primorsky's cold, dry winters accumulate chill slowly, so buds stay very hardy until
  April and lose hardiness only after the frosts end.
  - Caveat: the registration warns that refutation by equivalence is not conservative, because site false-spring
    counts are probably biased low.
  - With a zero baseline, any tiny change counts as "significant" in the robustness test; one weighted-ensemble
    sensitivity therefore shows a spurious "product-dependent" result from a +0.008 change.
- **Minusinsk:** false springs become *less* frequent (median −0.11 in both ensembles), but fewer than 66% of models
  show a significant change, so the registered verdict is **no robust change**.
- Finger Lakes and Mountain Grove (two-sided, reported): no increase; Mountain Grove decreases in every model
  (−0.23 to −0.28) but just misses the 66% significance share.

### H-A4b – refuted (confirmatory)

In both steady-cold regions, Concord's projected change does not exceed that of either vinifera cultivar, in every
route, ensemble, scenario and period (one weighted-ensemble exception, contrary in direction).

### H-A2b – refuted (Finger Lakes), no robust change (Mountain Grove) (confirmatory)

Winter variability is projected to **fall** by about 21% in the Finger Lakes (robust in both ensembles) and by about
7–8% in Mountain Grove (models disagree).

### Midwinter kill, alongside the steady-cold results (registered rule)

![midwinter kill](docs/figures/fig_b_midwinter_kill.png)

In Minusinsk, uncovered buds are predicted to be killed in midwinter in almost every season, now and in 2071–2100,
for all three cultivars. Spring frost there is a secondary concern for uncovered vines; burial is what matters. In
Primorsky midwinter kill roughly halves by 2071–2100 (Concord 0.30 → 0.13–0.15; Cabernet Sauvignon 0.87 → 0.51–0.59;
Riesling 0.72 → 0.32–0.38).

### H-B1 – buried vines: air vs snow (descriptive)

![H-B1](docs/figures/fig_c_hb1_effects.png)

Days per winter with root-zone (7–28 cm) soil below −5.8 °C; median [range] over the snow-screened models:

| Region | Baseline | Air effect | Snow effect | Net change | Verdict |
|---|---|---|---|---|---|
| Primorsky | 25.7 | −21.2 [−21.7, −12.1] | +27.8 [+15.6, +39.1] | +1.1 [−9.7, +3.2] | not robust (75% of models) |
| Minusinsk | 0.9 | −0.6 [−0.7, −0.5] | +6.1 [+2.7, +10.0] | +0.8 [+0.1, +1.7] | snow effect dominates |
| Finger Lakes | 0.0 | 0.0 | +1.5 [+0.5, +4.4] | 0.0 | snow effect dominates* |
| Mountain Grove | 0.0 | 0.0 | +0.1 [0.0, +0.1] | 0.0 | per-model only (2 models) |

\*Finger Lakes soil essentially never reaches −5.8 °C today, so warming cannot lower exposure (the air effect is
fixed at zero) and any snow loss counts as "snow dominates" under the registered rule.

The effects do not add up to the net change: losing snow under today's cold air would expose roots a lot, but warmer
future air largely cancels it. The degree-day snow cross-check (S2) agrees on the sign everywhere it applies, but
gives a much larger net increase in Minusinsk (+26.8 days) than the primary method (S1).

## What this means for growers

- **Variable winters are not getting worse.** Day-to-day winter temperature swings have been falling and are projected
  to keep falling, consistent with most climate studies.
- **False springs are not projected to become more frequent** in the cold regions studied; in Mountain Grove and
  Minusinsk they become less frequent. In steadily cold Primorsky the hardiness model predicts almost none.
- **Concord is not more at risk than Cabernet Sauvignon or Riesling** in these analyses, historically or in future.
- **The bigger threats in the steady-cold regions are different:** midwinter kill of uncovered vines (near-certain in
  Minusinsk, falling in Primorsky), and, for buried vines, the loss of snow insulation, which in Minusinsk and the
  Finger Lakes outweighs the effect of warmer air on root-zone frost.

## Secondary and exploratory groups

- **Cold-climate hybrids** (Brianna, Frontenac, La Crescent, Marquette, Petite Pearl; WAUS.2 refit; secondary,
  dormant-bud false springs only, a **lower bound**): no robust increase anywhere. Decreases in the Finger Lakes and
  Mountain Grove (robust in at least one ensemble for most hybrids); near zero in Minusinsk and Primorsky.
- ***V. amurensis* (exploratory):** the NYUS.1 fit (Amendment 2) predicts *V. amurensis* hardiness better than
  Concord's parameters (leave-one-winter-out RMSE 3.24 vs 4.43 °C), but its individual parameters are poorly
  identified and must not be interpreted. **Its false-spring projections (Amendment 2, section 5) have not been run.**

## Limitations

- All outcomes are model predictions for uncovered buds ("potential if uncovered"); the hardiness models were
  calibrated in New York, Washington and Wisconsin and are untested in Siberia and the Russian Far East.
- Station correction fixes temperature distributions, not day-to-day sequences; ERA5-Land is too smooth in valleys, so
  false-spring counts are probably biased low. This matters most for the refutations by equivalence (H-A3 Primorsky).
- H-A1 depends on the station correction (see above).
- The direct-route sensitivity is flagged in the Santa Cruz Mountains and Mountain Grove (the hourly rebuild failed its
  check there) and for NEX in Minusinsk (shared cold bias).
- The day definition did not fully cancel in two checks (Primorsky mean Tmin, Minusinsk winter variability).
- 29 of the 30 registered NEX models (CMCC-CM2-SR5 unavailable; logged deviation).
- Project B: B3 is a statistical soil model (validated on held-out low-snow winters, error 1.2–1.9 °C at 7–28 cm);
  snow-envelope screening in Minusinsk and Primorsky rests on ERA5-Land alone; Mountain Grove has only two
  snow-screened models.
- Several analysis details the registration did not specify were fixed as logged interpretations before the
  corresponding data were analysed (RESEARCH_LOG.md); none was registered as an amendment.

Figures: `scripts/make_figures.py` (no new analysis).
