# Novelty report (Phase 1)

Date: 2026-09-23. Search config: [`configs/phase1_novelty.yaml`](configs/phase1_novelty.yaml).
Search log and shortlist: [`docs/phase1/`](docs/phase1/). DOI check: `python -m vitigaps.doi NOVELTY_REPORT.md`.

## Bottom line

| Project | Rating | One-sentence reason |
|---|---|---|
| **A: Amur grape paradox** | **Partly done** | The mechanism is published, and a 2026 study already shows freeze risk rising in some climates and falling in others as winters warm. Nobody we found has done it for *V. amurensis*, tested "steady vs fluctuating winters" directly, or covered the Eurasian sites. |
| **B: Snow paradox** | **Open** (with a caveat) | "Less snow → colder soil" is well documented for forests and wildlife, and burial is well studied agronomically. We found no study combining snow trends, soil temperature at root depth and root-kill thresholds for buried vines. Caveat: we could not search the main Russian and Chinese databases, where such work is most likely to exist. |

**Recommendation: proceed with both, but narrow Project A** (details at the end). Project B is the more novel of the two.

---

## How the search was done

- **OpenAlex** (free scholarly index): 45 queries in four topic groups, in English, Russian and Chinese; the top 200 results per query by relevance; publication years 1970–2026. Types searched: articles, reviews, book chapters, dissertations, preprints and reports. Result: 6,347 records, **4,534 unique**. Queries, hit counts and dates are in `docs/phase1/search_log.csv`.
- **Other open sources**, used to fill gaps and fetch abstracts: Crossref, Semantic Scholar, Europe PMC full text, the HAL open archive, publisher pages (AJEV, *Journal of Fruit Science*, *Chinese Journal of Agrometeorology*), and general web search for Russian and Chinese terms.
- **Screening:** records were ordered by a transparent keyword score, then I read titles, and then abstracts of anything plausibly relevant. The score only sets reading order.
- **"Read" column below:** *abstract* = abstract read; *full text* = paper opened; *title only* = no abstract reachable, so the summary is the title's claim and nothing more.

### What we could not reach (coverage gaps)

| Source | Why | Consequence |
|---|---|---|
| **eLIBRARY.ru** (main Russian index) | Login required, no open API | Russian research on covered viticulture (Siberia, Minusinsk, Omsk) and on *V. amurensis* in Primorye is largely invisible to us. |
| **CyberLeninka** (Russian open access) | Its robots.txt forbids automated search and API use | Only individual article pages found through web search were read. |
| **CNKI / Wanfang** (Chinese indexes) | Subscription | Chinese burial-zone, soil-temperature and 山葡萄 (*V. amurensis*) phenology literature is only partly visible. |
| **Web of Science / Scopus / Google Scholar** | Subscription, or no API and bot-blocking | Not used. |
| **Publisher pages** (Elsevier, Springer, Nature) | Block automated access | Three papers are listed as *title only*. |

**OpenAlex coverage of non-English work is thin.** Both Russian queries on *амурский виноград* returned **0** records. Chinese queries were matched character by character and pulled in 301 Japanese papers. Only 71 Russian and 182 Chinese records came back, and nearly all were irrelevant.

---

## The 25 closest papers

Years are print years from Crossref. "Project" shows which question the paper bears on most.

### (a) *V. amurensis* dormancy, deacclimation and spring-frost risk

| # | Paper | DOI | Read | One-line summary | Project |
|---|---|---|---|---|---|
| 1 | Kovács, Byers, Kaps & Saenz 2003, *Am J Enol Vitic* 54:8–14 | 10.5344/ajev.2003.54.1.8 | abstract | Seven *V. amurensis* hybrids in southern Missouri (2000/01) had short endodormancy and broke bud 2–3 weeks before Vignoles. A late spring frost killed 37–93% of young shoots (nodes 1–5). The authors conclude the species has little value where winters fluctuate. | A |
| 2 | Ferguson et al. 2014, *Am J Enol Vitic* 65:59–71 | 10.5344/ajev.2013.13098 | abstract | Hardiness and budbreak model for 23 genotypes (*V. vinifera*, *V. labruscana*). Cold-origin genotypes deacclimate faster and break bud earlier, "paradoxically" leaving them more exposed to spring frost in warmer environments. | A, D |
| 3 | Kovaleski, Reisch & Londo 2018, *AoB Plants* ply066 | 10.1093/aobpla/ply066 | abstract + full-text search | Deacclimation rate as a function of temperature and chilling for *V. vinifera*, *V. aestivalis*, *V. amurensis* (3 USDA clones) and *V. riparia*. The rate rises with accumulated chill. The *V. amurensis* data were the noisiest (19.5% outliers removed). | A |
| 4 | Londo & Kovaleski 2025, *J Exp Bot* 76:3158–3171 | 10.1093/jxb/eraf045 | abstract | 31 varieties over 3 winters: maximum deacclimation rate ranged 1.03–2.87 °C/day. Hardiness and deacclimation rates correlate with where the wild species live or the cultivar originated. The response to chilling is conserved across varieties. | A |
| 5 | Campos-Arguedas et al. 2026, *New Phytol* 250:2203–2220 | 10.1111/nph.71074 | abstract | **Closest to Project A.** A hardiness model run on historical weather at 8 North American and European sites (Cabernet Sauvignon, Riesling, Concord) predicts budbreak (RMSE 7.3 days). Freeze-damage risk **rises or falls with warming depending on mean dormant-season temperature** (Nov–Apr). Warming advances budbreak where that mean is below 10 °C and delays it above. | A, B, D |
| 6 | Zhao et al. 2020, *Sci Hortic* 259:108760 | 10.1016/j.scienta.2019.108760 | abstract | LT50 of 32 *V. amurensis* accessions (stain-based, dormant season, 2 years) ranged **−40.4 to −26.8 °C**. Hardiness peaked in November. Soluble sugars correlated best with overwintering ability. | A |
| 7 | Jones, Bogdanoff & Wolkovich 2024, *Am J Bot* 111:e16270 | 10.1002/ajb2.16270 | abstract | 9 years of bud-hardiness data for 18 *V. vinifera* genotypes at 13 sites: maximum hardiness −23.6 °C, with about 2 °C variation between genotypes. Freeze-injury risk near the species' cold range edge has fallen since the 1980s (1949–2016 analysis). | A |

### (b) False-spring / spring-frost risk trends for grapevine under warming

| # | Paper | DOI | Read | One-line summary | Project |
|---|---|---|---|---|---|
| 8 | Sgubin et al. 2018, *Agric For Meteorol* 250–251:226–242 | 10.1016/j.agrformet.2017.12.253 | abstract (HAL) | France: 8 climate models × 3 phenology models × 9 varieties. Post-budburst frost probability **rises** significantly in Alsace, Burgundy and Champagne under 2 of 3 phenology models. The phenology model chosen dominates the uncertainty. | A |
| 9 | Molitor et al. 2014, *Aust J Grape Wine Res* 20:160–168 | 10.1111/ajgw.12059 | abstract | Luxembourg: last frost advances faster than budburst, so frost-damage frequency **falls** (not to zero) in 2021–2050 and 2069–2098. | A |
| 10 | Meier, Fuhrer & Holzkämper 2018, *Int J Biometeorol* 62:991–1002 | 10.1007/s00484-018-1501-y | abstract | Swiss Rhone Valley, 12 phenology models: budburst advances by about the same amount as the last frost. Risk **falls at the warmer site and rises at the cooler one**, with large uncertainty from the climate models. | A |
| 11 | Mosedale, Wilson & Maclean 2015, *PLoS ONE* 10:e0141218 | 10.1371/journal.pone.0141218 | abstract | South-west England: frost risk **rises** under many projections as budbreak advances. Highly sensitive to the phenology model: models that include a chilling requirement show exposure falling. | A |
| 12 | Leolini et al. 2018, *Field Crops Res* 222:197–208 | 10.1016/j.fcr.2017.11.018 | abstract (truncated in source) | Europe, 4 varieties (very early to late), RCP4.5/8.5 to 2095: budbreak and flowering come earlier, especially in north-eastern Europe. **The frost-frequency conclusion was cut off in every copy we could reach.** | A |
| 13 | Vautard et al. 2023, *Nat Hazards Earth Syst Sci* 23:1045–1058 | 10.5194/nhess-23-1045-2023 | abstract | Attribution study of the April 2021 French frost. Climate change made such frosts 1.2 °C milder, but earlier budburst means post-budburst cold extremes are now about 2 °C **colder** than pre-industrial (observations). | A |

### (c) Snow cover and soil temperature for buried or covered vines

| # | Paper | DOI | Read | One-line summary | Project |
|---|---|---|---|---|---|
| 14 | Wang Jing et al. 2022, *Chin J Agrometeorol* 43(8):633–643 (in Chinese) | 10.3969/j.issn.1000-6362.2022.08.004 | abstract + first page (PDF) | Two winters of burial-thickness trials (0–60 cm soil) in Ningxia. 60 cm of soil raised the 20-cm daily minimum soil temperature by 0.2–2.7 °C, and freezing injury fell as thickness rose. Lateral roots were hurt more than the main root. | B |
| 15 | Wang Suyan et al. 2017, *Acta Ecol Sin* 37 (in Chinese) | 10.5846/stxb201604180721 | abstract | Helan Mountains since 1981: fewer days below −17 °C and fewer days with 20-cm soil below −4 °C. But **spring frosts after vines are uncovered became more frequent and colder.** | A, B |
| 16 | Kumpan et al. 2018, *Vestnik Kazan State Agrarian Univ* 12:29–33 (in Russian) | 10.12737/article_5a1d9297422a68.17243776 | abstract (English) | Trench (buried) culture in Omsk region, 2012–2016: bud winterkill of 26–53% depending on cultivar. Overwintering "largely depends on the presence and height of the snow cover". | B |
| 17 | Wang, Wang & Li 2020, *OENO One* 54:523–541 | 10.20870/oeno-one.2020.54.3.2971 | abstract | China, 1967–2016 station data: the suitable viticulture zone expanded northward by about 0.2 million km² per decade. **The soil-burying line moved only in Shandong and Hebei.** | B |
| 18 | Gale & Moyer 2017, *Am J Enol Vitic* 68:468–477 | 10.5344/ajev.2017.16109 | abstract (open access) | Own-rooted Merlot and Chardonnay roots do **not** harden through winter the way buds do. Root LT10/LT50/LT90 = −4.0/−5.8/−7.0 °C. | B |
| 19 | Campbell et al. 2010, *Hydrol Process* 24:2465–2480 | 10.1002/hyp.7666 | abstract | Hubbard Brook forest: about 1 °C of warming cut snow depth and duration. Modelled to 2100, maximum frost depth shows **no major change**, freeze–thaw events rise slightly, and days with frozen soil fall. | B |
| 20 | Brown & DeGaetano 2011, *Agric For Meteorol* 151:947–956 | 10.1016/j.agrformet.2011.02.014 | **title only** | Title: winter soil surface temperatures are cooling in a warming north-eastern USA. Abstract not reachable. | B |
| 21 | Zhu et al. 2019, *Nat Clim Change* 9:886–893 | 10.1038/s41558-019-0588-4 | **title only** | Title: climate change causes functionally colder winters for snow-cover-dependent organisms. Abstract not reachable; **read before Phase 4**, because it may already map the "snow paradox" at global scale. | B |

### (d) Bud cold-hardiness models and how well they transfer

| # | Paper | DOI | Read | One-line summary | Project |
|---|---|---|---|---|---|
| 22 | Ferguson et al. 2011, *Ann Bot* 107:389–396 | 10.1093/aob/mcq263 | abstract | The original daily "dynamic thermal time" bud-hardiness model (Cabernet Sauvignon, Chardonnay, Concord; up to 22 years of data), r² 0.82–0.89. | D |
| 23 | Kovaleski et al. 2023, *Agric For Meteorol* 331:109324 | 10.1016/j.agrformet.2023.109324 | abstract | States that the Washington-built WAUS.2 model "underperforms in other regions". Builds NYUS.1 (Geneva, NY data), which cuts RMSE by up to 37% and errs on the conservative side. | D |
| 24 | Wang et al. 2024, *Hortic Res* 11:uhad286 | 10.1093/hr/uhad286 | abstract | NYUS.2: machine-learning model trained on multi-region North American data, RMSE 1.36 °C. Beat earlier models at every test region. | D |
| 25 | Wang & Londo 2025, *Database* baaf055 | 10.1093/database/baaf055 | abstract + full-text search | VineColD: NYUS.2.1 run on 17,985 stations (30–55° latitude, both hemispheres), 1960–2024, **54 cultivars (21 *vinifera*, 33 hybrids; no *V. amurensis*)**. Gives historical maximum hardiness and cold damage. | A, D |

---

## What is already answered

1. **The mechanism behind Project A.** Genotypes from cold climates lose hardiness faster once chilling is met, so they break bud early and are exposed to spring frost in milder or fluctuating climates. This is established qualitatively (#1), quantitatively (#2, #4) and physiologically (#3).
2. **The direction of frost-risk change depends on climate.** This holds for vinifera (#8–#13) and in the 2026 hardiness-model study (#5). Risk goes up in some places and down in others, and the regional studies disagree mainly because they use different phenology models (#8, #11).
3. **Hardiness models are known not to transfer well between regions.** Models built on data from several regions exist (#23–#24), and a global historical hardiness database exists for 54 mainstream cultivars (#25).
4. **"Less snow can mean colder soil" is established for forests and snow-dependent organisms** (#19–#21; Groffman et al. 2001 in the supplementary list). It doesn't always appear: at Hubbard Brook, modelled maximum frost depth did not change (#19).
5. **Burial protects roots by a measurable amount.** About +1 °C on average at 20 cm under 60 cm of soil in Ningxia (#14). China's national "burial line" barely moved from 1967 to 2016 (#17).

## What looks open

1. **Project A for *V. amurensis* and its hybrids.** No study we found projects their false-spring risk across climates, or compares their native range (Primorye / north-east China) with the regions where they've been introduced (Missouri, New York).
2. **An explicit test of "steady vs fluctuating winters".** Published work uses mean dormant-season temperature (#5), not a measure of how much winter temperatures swing.
3. **CMIP6 multi-model futures with hardiness-based false-spring indices for the six project regions**, especially the Eurasian sites. The European studies use older scenario sets (RCP) and phenology-only models.
4. **Project B as a whole.** Nobody we found combines snow-depth trends, soil temperature at root depth, a burial layer and root-kill thresholds to map where buried vines gain or lose protection as the climate warms.
5. **Root-kill thresholds for *V. amurensis* and cold-hardy rootstocks.** Only vinifera roots are well measured (#18); see the fact checks below.

## Ratings with reasoning

**Project A: partly done.** The core idea is in print (#1, #2), and #5 already does the general "warming changes freeze risk differently by climate" analysis for three mainstream cultivars. Our contribution would be specific: *V. amurensis* and its hybrids, a direct measure of winter variability, CMIP6 futures and Eurasian sites. **Feasibility risk:** *V. amurensis* hardiness data are thin. The only open deacclimation data we found come from 3 clones at Geneva, NY and were the noisiest in that study (#3), and VineColD's 54 cultivars don't include it (#25).

**Project B: open (unverified in Russian and Chinese databases).** Each ingredient exists separately: the physics (#19–#21), the practice (#14, #16) and root thresholds (#18). Nobody we found has combined them for vines. The risk is that the Russian or Chinese agronomic literature, which we couldn't search, has done a regional version.

## Recommendation

**Proceed with both, and narrow Project A.** My suggestions, all of which are your calls:

1. **Project A**
   - **Build on NYUS.1 / Campos-Arguedas (#5, #23) rather than Ferguson alone.** That's the current state of the art, and reviewers will expect a comparison with it.
   - **Define a winter-variability measure up front** (for example, the number of warm spells above a threshold during ecodormancy) so the "steady vs fluctuating" hypothesis becomes a testable prediction rather than a narrative.
   - **Check early whether *V. amurensis* parameters exist.** If not, fall back to the cold-hardy hybrids in NYUS.2 as proxies and say so plainly. Asking the Cornell/USDA Geneva group (Londo, Kovaleski) about unpublished *V. amurensis* hardiness data may be the fastest route.
   - **Run at least two budbreak/hardiness models.** The literature's biggest uncertainty is which phenology model is used (#8, #11).
2. **Project B**
   - **Read Zhu et al. 2019 and Brown & DeGaetano 2011 in full first** (you or a library can get the PDFs).
   - **Decide how to represent the burial mound.** ERA5-Land soil layers describe natural ground, not a vine under 20–60 cm of heaped soil. This is a method choice for you before Phase 4.
   - **If you or a collaborator can reach eLIBRARY and CNKI, run the Russian and Chinese queries in `configs/phase1_novelty.yaml` there before claiming novelty.**
3. **Not assessed here:** Tampa (Pierce's disease) and Santa Cruz (heat) modules. They aren't part of the novelty claims for A or B.

---

## Fact checks on the brief

| Claim in brief | Status | Evidence |
|---|---|---|
| Kovács et al. 2003: *V. amurensis* hybrids lost 37–93% of young shoots to a late spring frost in Missouri | **Confirmed** (abstract) | "killing 37 to 93% of the young shoots at node positions 1 through 5"; 7 hybrid selections, 2000/01, "southern Missouri". The Mountain Grove site name is not in the abstract (not checked). |
| *V. amurensis* survives about −45 °C | **Not confirmed. Recommend replacing it.** | The Wikipedia sentence has **no citation**. A 2023 Chinese review (Zhang, Liu & Xin, *J Fruit Sci* 40:350–362, DOI 10.13925/j.cnki.gsxb.20220317) says canes and buds survive −40 to −50 °C, but credits the figure to Wang Jun 2000 (*Special Economic Animal and Plant* 3(4):2–3), a **2-page article on developing the *V. amurensis* industry**, not a measurement study. Russian nursery sites say −35…−40 °C (not citable). **The best primary measurement found: LT50 as low as −40.4 °C in the hardiest of 32 accessions (#6).** A possible primary source, He & Niu 1989 (*Acta Horticulturae Sinica* 16:81–88), has no DOI and is only on CNKI; I couldn't access it. Suggested wording: "among the most cold-hardy *Vitis* species; measured LT50 as low as about −40 °C in the hardiest accessions (Zhao et al. 2020)". |
| (Same Wikipedia sentence) roots survive about −16 °C | **Not confirmed** | Uncited on Wikipedia. The Chinese review gives −15 to −16 °C, credited to the same trade article. No primary *V. amurensis* root measurement found. For comparison, **vinifera** root LT50 is −5.8 °C (#18). This matters for Project B's root thresholds. |

---

## Also relevant (supplementary; DOIs checked, not in the top 25)

| Paper | DOI | Read | Note |
|---|---|---|---|
| North, Workmaster & Atucha 2022, *Physiol Plant* 174:e13717 | 10.1111/ppl.13717 | abstract | Deacclimation potential vs chill and temperature in cold-climate hybrids. |
| Londo & Kovaleski 2019, *Aust J Grape Wine Res* 25:276–285 | 10.1111/ajgw.12389 | abstract | 43 *V. riparia* genotypes; midwinter hardiness is driven by the environment, spring deacclimation differs by genotype. |
| Kartschall et al. 2015, *Meteorol Z* 24:189–200 | 10.1127/metz/2015/0534 | abstract | Germany (Riesling), 1901–2100: spring-frost risk changes little. |
| Allstadt et al. 2015, *Environ Res Lett* 10:104008 | 10.1088/1748-9326/10/10/104008 | abstract | Contiguous US under CMIP5: false-spring risk rises in the Great Plains and parts of the Midwest, flat or falling elsewhere. |
| Chamberlain et al. 2019, *Glob Change Biol* 25:2209–2220 | 10.1111/gcb.14642 | abstract | Review of false-spring metrics; warns that simple indices miss species and climate detail (relevant to our frost-threshold sensitivity test). |
| Chamberlain et al. 2021, *New Phytol* 229:323–334 | 10.1111/nph.16851 | abstract | European trees: the drivers of false-spring risk have shifted with warming. |
| Wan et al. 2023, *Stress Biology* 3:40 | 10.1007/s44154-023-00119-9 | abstract | Review of burial vs no-burial overwintering in north-west China. |
| Groffman et al. 2001, *Biogeochemistry* 56:135–150 | 10.1023/a:1013039830323 | **title only** | "Colder soils in a warmer world": snow-manipulation experiment in a hardwood forest. |
| Chung & Yun 2008, *Korean J Agric For Meteorol* 10:94–101 | 10.5532/kjafm.2008.10.3.094 | abstract | South Korea (Campbell Early): the area with a ≥60-day cold-tolerant period shrinks from 58% of land (1971–2000) to under 3% (2071–2100). |
| Saxena et al. 2022, arXiv | 10.48550/arxiv.2209.10585 | abstract | Multi-task deep learning for grape cold hardiness across cultivars (30 years of data). |
| Goebel et al. 2025, arXiv | 10.48550/arxiv.2504.13142 | abstract | Transfer learning: predict hardiness for cultivars that only have phenology data. |
| Gao et al. 2014, *Sci Hortic* 174:155–163 | 10.1016/j.scienta.2014.05.002 | abstract | Root hardiness ranking of rootstocks and cultivars (Beta and Frontenac hardiest); no temperatures given in the abstract. |
| Zhang, Liu & Xin 2023, *J Fruit Sci* 40:350–362 (in Chinese) | 10.13925/j.cnki.gsxb.20220317 | full text (pp. 1–3, 9–10) | Review; the source of the −40 to −50 °C / −15 to −16 °C figures traced above. |
