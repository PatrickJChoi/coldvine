# Preregistration methodological items: explanations, evaluation, and decisions

> **Decisions finalized 2026-09-27; kept as the record of the reasoning.** Items 2, 3, 5 (day definitions), 6, 7
> and 9 were adopted as evaluated, with additions. Item 1: AR6 thresholds kept, with decision tiers and a
> single primary scenario and period (SSP2-4.5, 2071-2100). Item 4: station-corrected values are now
> primary at sites. Item 8: superseded by the tiers. Item 9: Project A is labelled "potential if uncovered", and
> spring frost after uncovering is also counted in Minusinsk. Item 10: stations added. Author: Patrick Choi,
> University of South Florida. See PREREGISTRATION.md revision 3 and RESEARCH_LOG.md (2026-09-27).

Prepared 2026-09-26 (evening) to systematically evaluate open methodological choices for the preregistration.
For each item: what it means in plain language, the proposed value with its basis (literature sources or
quantitative reasoning), and sensitivity implications of alternative choices.

Items already settled in earlier evaluations of 2026-09-26 are not repeated: H-A2 direction and Finger Lakes status,
the warm-spell metrics, ERA5-Land side by side with stations, and both products as ensembles.

---

## 1. When does a projected change "hold"? (new; section 8)

**What it means.** A 30-year average from one model differs from its historical average partly by chance,
because winters vary. So we first ask, model by model, whether the change is larger than that chance
variation. Then, within each product (NEX, ISIMIP), we ask whether most models show a real change and nearly
all agree on its direction. Conclusions must hold in both products.

**Recommendation.** Use the IPCC AR6 rule for robust projected changes (Approach C, Cross-Chapter Box Atlas.1
in Gutiérrez et al. 2021, doi:10.1017/9781009157896.021; I read the chapter text):
- a model's change is significant if it exceeds γ = √(2/30) × 1.645 × σ, where σ is the interannual SD in that
  model's detrended 1985–2014 run (AR6 gives this approximation for 20-year periods; here applied to 30);
- robust change in a product: **≥ 66% of models significant and ≥ 80% agree on the sign**;
- a conclusion **holds** if both products show a robust change in the same direction **and** the median
  change is at least the SESOI (item 2) in both.

AR6 states that it does *not* use the 66% sign-agreement rule, to avoid communicating weak confidence. The
previous draft used that rule, so this is a tightening. With 12 ISIMIP models, 80% means 10 agree. With 30 NEX
models it means 24. With Project B's 5 models it means 4 of 5.

**Sensitivity and alternatives.**
- *Sign agreement only, at 66%* (IPCC SR1.5/SROCC style; the old draft): more conclusions would "hold", and some
  would rest on 8 of 12 models agreeing, which AR6 considers weak.
- *90% sign agreement* (AR5): stricter; ISIMIP would need 11 of 12 models, and fewer conclusions would hold.
- *No SESOI requirement:* small but consistent changes would count as findings even if they don't matter to
  growers.
- *Hold in either product* instead of both: this loses the protection against the circularity you raised
  (ISIMIP is adjusted to an ERA5-based reference), and results would depend on which product we happened to
  pick.

## 2. Smallest effect sizes of interest (SESOI; section 8)

**What it means.** The SESOI is the smallest change considered practically important. Two jobs: a statistically
"significant" but trivial effect does not count as support, and if the whole confidence interval lies inside
±SESOI indicates **no meaningful effect** (an equivalence test; Lakens et al. 2018,
doi:10.1177/2515245918770963). Without a SESOI a null result can only ever be "inconclusive". The values must
come from practical relevance or reasoning, not from the data being analysed.

**Recommendations.**

| Quantity | Recommended SESOI | Basis |
|---|---|---|
| Change in false-spring frequency (H-A3; also H-A2b-style "holds") | **0.10** in annual probability (one more affected season per decade) | *Practical:* one event can remove a large share of shoots (hybrids lost 37–93% of shoots in one Missouri frost; Kovács et al. 2003), so one more loss season per decade materially changes expected returns. *Resolution:* a single model's 30-season estimate at p ≈ 0.2 has SE ≈ 0.07, so a difference between two periods has SE ≈ 0.10. Smaller changes can't be resolved model by model. |
| H-A1: false-spring probability per 1 SD of WVI | **0.05** | Chosen so that a steady-vs-fluctuating contrast of 2 SD in WVI produces the same 0.10 change as above. The relation matters only if variability shifts risk by as much as the change considered important in projections. |
| WVI change (H-A2a total 1950–2025; H-A2b per period) | **5% of the 1985–2014 mean WVI** | Day-to-day temperature changes are close to Gaussian (Schneider et al. 2015). For a Gaussian, a 5% larger SD makes swings beyond 2 baseline SDs **1.25×** as frequent (beyond 2.5 SD, 1.39×). That is the smallest change in large swings considered material. |

**Sensitivity and alternatives.**
- *False-spring 0.05:* claims of small changes become possible, but per-model estimates can't resolve them, so
  "holds" would rely on agreement between noisy models. *0.20:* only roughly doubling-type changes count; more
  results end up "inconclusive" rather than supported or refuted.
- *H-A1 as a standardized coefficient of 0.2* (old draft): harder to interpret for a yes/no outcome and not tied
  to the projection SESOI.
- *WVI 2.5%* (swings 1.12× as frequent): very small shifts would count. *10%* (1.52×): only large changes count.
  The old draft's **0.1 °C per decade** is about 0.75 °C over 75 years, i.e. **16–22% of typical WVI**
  (3.4–4.8 °C in ERA5-Land across the three pilot boxes). That demands roughly twice as many large swings before H-A2 could be supported,
  and most real outcomes would be inconclusive.

## 3. Screening Rule A: thresholds and references (section 7)

**What it means.** Before looking at any future data, models whose historical winters are clearly
unrealistic for a region are excluded. The numbers decide how strict "clearly" is.

**Changes from the previous draft.** (a) The products' own references (GMFD for NEX, W5E5 for
ISIMIP) are removed from the envelope. Each product matches its own reference in 1985-2014 by construction,
so including them makes the check circular. (b) They are replaced by ERA5-Land
corrected with the station evidence. Otherwise the envelope would inherit ERA5-Land's known smoothing in basins,
and models that are right about variability would be penalised. (c) Widening: 1.96 × √2 × σ/√30, the 95% range
for the difference between two independent 30-winter means. The old draft used 2 × σ/√30, the SE of one mean
rather than of a difference.

**Recommendation.** Exclude a model if **≥ 2 of the 4** metrics (WVI, thaw days, coldest night, mean Tmin) fall
outside the envelope. Basis: remove only clearly unrealistic models (McSweeney et al. 2015); heavier culling
does not reliably improve regional projections (Pierce et al. 2009). Requiring two failures prevents one
awkward metric from removing a model.

**What the choices do on the historical pilot** (5 models, Finger Lakes and Minusinsk; Primorsky left out until
the model grids are land-masked). Historical data only: `scripts/screening_preview.py`,
`docs/phase3/screening_preview*.csv`. Rule-B and snow thresholds cannot be previewed yet.

Number of the 5 pilot models excluded, shown as **≥ 1 / ≥ 2 / ≥ 3 of 4 metrics outside**:

| Widening | Station-corrected reference | Finger Lakes ISIMIP | Finger Lakes NEX | Minusinsk ISIMIP | Minusinsk NEX |
|---|---|---|---|---|---|
| 2 σ/√30 (old draft) | no | 5 / 3 / 1 | 5 / 5 / 4 | 5 / 5 / 5 | 5 / 5 / 5 |
| 2 σ/√30 (old draft) | yes | 2 / 0 / 0 | 5 / 2 / 0 | 5 / 0 / 0 | 5 / 4 / 0 |
| 1.96 √2 σ/√30 | no | 3 / 1 / 0 | 5 / 5 / 2 | 5 / 5 / 5 | 5 / 5 / 5 |
| **1.96 √2 σ/√30 (recommended)** | **yes** | 0 / **0** / 0 | 3 / **0** / 0 | 3 / **0** / 0 | 5 / **4** / 0 |
| 3 √2 σ/√30 (lenient) | no | 0 / 0 / 0 | 5 / 4 / 1 | 5 / 5 / 5 | 5 / 5 / 5 |
| 3 √2 σ/√30 (lenient) | yes | 0 / 0 / 0 | 0 / 0 / 0 | 2 / 0 / 0 | 5 / 3 / 0 |

What this shows:
- **Without the station-corrected reference, every model fails in Minusinsk under every variant.** ERA5-Land
  is 2–3 °C too warm there and too smooth, and both products are closer to the stations than ERA5-Land is.
  NEX and ISIMIP mean Tmin is −22.3 to −23.5 °C, against −20.0 for ERA5-Land and −22.7 station-corrected.
  So the station correction is essential, not a refinement.
- **Under the recommended rule, NEX loses 4 of its 5 pilot models in Minusinsk.** Only MPI-ESM1-2-HR passes.
  Their coldest nights are −44.5 to −46.8 °C, against −36.1 station-corrected. Their WVI is 6.6–7.0 °C, just above the
  envelope's upper edge of 6.55. The Finger Lakes lose none.

**A new problem this exposes.** The Minusinsk failures are shared by nearly all NEX models.
That points to NEX's reference (GMFD, whose quantiles BCSD imposes on every model) rather than to the models.
Screening is meant to remove unrealistic *models*. A bias common to the whole product is a product limitation.
If it removes most NEX models, and conclusions must hold in both products, then **H-A3 could not be
supported in Minusinsk whatever the models project.** Options:
- **(a) Shared-bias clause (adopted recommendation):** if a metric lies outside the envelope for ≥ 80% of a
  product's models in a region, treat it as a shared product bias. Report it as a limitation and don't count it
  towards excluding individual models there. On the pilot this leaves NEX Minusinsk with 0 exclusions. It
  costs little for the primary false-spring route: QDM uses only each model's *changes*, not its levels. It
  matters for the direct route (sensitivity), where NEX's too-cold nights would add spurious frost events in
  Minusinsk. So that route is flagged there.
- **(b) Keep the rule as is:** NEX's Minusinsk ensemble may fall below a usable size, and H-A3 there can at
  best be "product-dependent".
- **(c) Fall back to the unscreened NEX ensemble when too few models remain:** simple, but it lets the flagged
  bias back in unannounced.
- In every option, set a **minimum ensemble size** for Rule A. Minimum **5 models** per product and region;
  below that, report per model only. That is enough for the 80% sign rule to mean something: 4 of 5.

**Methodological disclosure.** The widening, the "≥ 2 of 4" rule and the station-corrected reference were chosen from published
practice and reasoning *before* running this preview. The **shared-bias clause and the minimum size were
proposed *after* seeing the preview**, so the preregistration explicitly discloses that (section 0).

**Additional criteria:** Rule B's 50% snow-cover plausibility cut and the minimum of 3 models per region (reasoned: with
fewer than 3 models, "80% agreement" is not meaningful).

## 4. Day definitions for futures: within-model delta approach and refinements (section 5)

**What it means.** All future products use UTC days, which is now tested for GMFD, W5E5 and the models. Historical
analysis uses local days. The approach: express futures as each model's change against its own historical
run, so the day definition cancels. The stationarity check supports this (Finger Lakes: the local-vs-UTC
difference did not change between 1951–1987 and 1988–2025).

**Recommendation.** Adopt this within-model delta approach, with a split by metric type:
- *Threshold and count metrics* (false-spring frequency, thaw days, root-zone exposure): apply each model's
  quantile changes to the local-day ERA5-Land series (QDM; Cannon et al. 2015) and recount. Counts respond
  non-linearly to model biases: NEX's coldest nights are 6–9 °C too cold at Minusinsk. A count's change inside
  a biased model can be misleading even when the day definition cancels.
- *Sequencing and variability metrics* (WVI, warm spells): within each model, because QDM
  keeps the historical day-to-day sequence and cannot carry sequencing changes.
- **Trade-off on false springs.** For false springs, QDM gives the right baseline, but it keeps history's
  sequence. So a projected change in how winters *fluctuate* reaches false-spring counts only through changes
  in the distribution, not in the order of warm and cold days. This bears on Project A's question. Pre-specify **both**: QDM route primary (correct baseline, comparable with the historical H-A1
  analysis) and a **direct route** as a sensitivity. The direct route runs the hardiness model on each
  product's own adjusted daily series and takes the change against the same model's historical run; it keeps
  the model's sequencing. Report whether the two agree.

**Sensitivity and alternatives.**
- *Deltas within models for everything:* simpler, but count metrics
  inherit each model's baseline bias.
- *QDM for everything:* WVI and warm-spell changes would be mostly lost.
- *Only one false-spring route:* if QDM only, Project A cannot detect sequencing changes. If direct only, the baseline
  false-spring level differs from model to model and from the historical analysis.

## 5. False-spring event: details for the Phase 4 amendment (section 3)

**What it means.** The structure is fixed now: deacclimation, then frost below predicted hardiness; or after
budbreak, frost below a damage threshold. The numbers come from papers and are fixed in a registered amendment
before any future data are examined. Choices to preview:

| Choice | Recommendation | Basis / sensitivity implications |
|---|---|---|
| Hardiness model | **NYUS.1** (Kovaleski et al. 2023), unless better hybrid parameters are available by Phase 4 | Its abstract says it beats WAUS.2 by up to 37% RMSE, but parameters are published only for **Concord, Cabernet Sauvignon and Riesling**. NYUS.2 / VineColD cover 33 hybrids but are machine-learning models. Full text PDF placed in `literature/` for parameter extraction in Phase 4. |
| Stand-in cultivars | **Concord** (the only non-*vinifera* with published NYUS.1 parameters) as primary; **Riesling** as a *vinifera* contrast; cold-hardy hybrids added if parameters arrive (e.g. via the Londo/Kovaleski email) | Otherwise "cold-hardy hybrids" would rest on models or parameters lacking verified primary sources. |
| Damage level | predicted **LT50** primary; LT10 and LT90 as sensitivity | LT50 is the standard hardiness summary; evaluation requires a range of thresholds. LT10 gives more events, LT90 fewer. |
| Post-budbreak threshold and window | **blank until sourced** (Rule 1) | Needed because the Missouri losses (Kovács et al. 2003) were to shoots after budbreak. |
| Daily vs hourly Tmin | **daily Tmin (local day)** primary; frost duration from hourly data as exploratory | Stations anchor site-level claims and are daily. |
| Uncovered vines everywhere | **yes** (including Minusinsk, where vines are normally buried) | Project A asks where uncovered cold-hardy vines would face false springs. The alternative is to drop Minusinsk from Project A. |

## 6. H-A1 statistical model (section 6)

**What it means.** H-A1 relates false-spring occurrence to WVI across cells and seasons. Neighbouring 0.1° cells
share the same weather each season. Tens of thousands of cell-seasons therefore carry roughly the information
of about 450 region-seasons (6 regions × 75 winters).

**Recommendation.** Logistic mixed model on occurrence (yes/no per cell and season) with standard errors
**clustered by region × season**; effect reported as the change in probability per 1 SD of WVI.

**Sensitivity and alternatives.** *Linear model on counts with cell-clustered SEs* (old draft): confidence
intervals far too narrow, so almost any effect would look significant. *Aggregate to region-seasons first:*
honest but throws away within-region contrasts.

## 7. H-A2b: confirmatory tests on unseen future data (section 2)

Structured into two confirmatory parts: historical Mountain Grove (H-A2a) and future WVI change in Mountain Grove
and the Finger Lakes (H-A2b), maintaining the registered direction. **Note:** the literature
(section 1b) predicts a *decrease*, so refutation is the more likely outcome, which would itself be a clear,
publishable result.

## 8. How many periods and scenarios must agree (section 8)

**Recommendation.** A directional hypothesis counts as supported in a region only if it holds in both periods
under both scenarios. Anything less is reported as "partial" with the pattern described. **Alternative:** e.g. "supported if it holds in 2071–2100 under SSP5-8.5", the strongest signal. That is more
lenient and invites the question of why that cell was picked.

## 9. Project B root zone (section 3)

| Choice | Recommendation | Basis / sensitivity implications |
|---|---|---|
| Soil layer | ERA5-Land **layer 2 (7–28 cm)** primary; layer 3 (28–100 cm) sensitivity | It contains 20 cm, the depth of the burial-effect measurements (Wang Jing et al. 2022) and the shallowest routine Russian station depth used for validation. Layer 3 is warmer in winter and gives less exposure. |
| Lethal threshold | root **LT50 −5.8 °C**; LT10 −4.0 and LT90 −7.0 as sensitivity | Gale & Moyer 2017, own-rooted *vinifera* (abstract; unverified in PARAM_SOURCES). Rootstock and hybrid roots are likely hardier, but lacking verified primary sources. Exposure is therefore likely overstated, which is conservative for H-B1. |
| Burial mound | **no adjustment** in primary; +1.1 °C at 20 cm (Wang Jing et al. 2022, one site, two winters) as sensitivity | A single-site constant offset is weak evidence. Including it in the primary result would reduce exposure everywhere by the same amount. |
| Validation detail | compare station soil readings with ERA5-Land **at the reading hour (~14:00 local)**, not with daily minima | Russian stations read once a day in snowy winters; under snow at 20 cm the daily cycle is small, but like-with-like is cleaner. |

## 10. Smaller items

- **Stations for Mountain Grove, Tampa, Santa Cruz Mountains:** add GHCN-Daily stations (under 1 MB) before the
  confirmatory analysis, because stations anchor site-level claims and H-A2a is confirmatory in Mountain Grove.
  Recommended; no downside except a small amount of work.
- **Authors and affiliations** for the OSF registration: Patrick Choi, University of South Florida (sole author).
