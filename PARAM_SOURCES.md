# Parameter sources

Every model parameter used in an analysis must have a row here (brief, Rule 1).

- Values are extracted only from sources that could actually be opened; record the exact table/figure and page.
- Every new value starts as `unverified` and is changed to `confirmed` upon direct verification against the primary literature.
- If a source cannot be accessed, leave `value` blank and say so in `notes`.
- DOIs must resolve before being listed (Rule 2); record the date checked.

| parameter | value | units | cultivar / region | source (authors year, journal) | DOI (resolved on) | table / figure / page | status | extracted by, date | notes |
|---|---|---|---|---|---|---|---|---|---|
| Root lethal temperature, LT10 | −4.0 | °C | *V. vinifera* Merlot + Chardonnay, own-rooted roots (pooled) | Gale & Moyer 2017, *Am J Enol Vitic* 68:468–477 | 10.5344/ajev.2017.16109 (2026-09-23) | abstract | unverified | Patrick Choi, 2026-09-23 | Electrolyte leakage. Paper is open access; table and page not yet checked in the full text. For Project B root thresholds. |
| Root lethal temperature, LT50 | −5.8 | °C | same | same | same | abstract | unverified | Patrick Choi, 2026-09-23 | Roots showed no dynamic acclimation (<1.2 °C variation across preconditioning). |
| Root lethal temperature, LT90 | −7.0 | °C | same | same | same | abstract | unverified | Patrick Choi, 2026-09-23 | |
| Root maximum cold hardiness (median) | −5.9 / −5.7 | °C | Chardonnay / Merlot | same | same | abstract | unverified | Patrick Choi, 2026-09-23 | |
| Dormant LT50, range across accessions | −40.4 to −26.8 | °C | 32 *V. amurensis* accessions (China), 2 dormant seasons | Zhao et al. 2020, *Sci Hortic* 259:108760 | 10.1016/j.scienta.2019.108760 (2026-09-23) | abstract (via Semantic Scholar) | unverified | Patrick Choi, 2026-09-23 | TTC-staining method. Tissue not stated in abstract. Full text not accessible (Elsevier). Best primary figure found for *V. amurensis* midwinter hardiness. |
| *V. amurensis* survives "−45 °C" | *(blank)* | °C | *V. amurensis* | Wikipedia (sentence has no citation) | - | - | **not confirmed** | Patrick Choi, 2026-09-23 | No primary source found. A Chinese review gives −40 to −50 °C but cites a 2-page industry article (Wang Jun 2000). See NOVELTY_REPORT.md, fact checks. |
| *V. amurensis* roots survive "−16 °C" | *(blank)* | °C | *V. amurensis* roots | Wikipedia (no citation); Zhang, Liu & Xin 2023, *J Fruit Sci* 40:350–362, p. 352 (−15 to −16 °C, cites Wang Jun 2000) | 10.13925/j.cnki.gsxb.20220317 (2026-09-23) | p. 352 | **not confirmed** | Patrick Choi, 2026-09-23 | No primary measurement found. Possible primary sources on CNKI, not accessed: He & Niu 1989; Guo et al. 1989 (*Acta Hortic Sin*). |
| Burial effect on 20-cm daily minimum soil temperature (60 cm soil vs none) | +0.2 to +2.7 (winter); mean +1.1 | °C | Wine grapes, Helan Mountains, Ningxia; winters 2019/20 and 2020/21 | Wang Jing et al. 2022, *Chin J Agrometeorol* 43(8):633–643 | 10.3969/j.issn.1000-6362.2022.08.004 (2026-09-23) | abstract, p. 633 | unverified | Patrick Choi, 2026-09-23 | Candidate for the burial-mound adjustment in Project B (method choice to evaluate). |
| Winter freeze-injury critical air temperature | −17 | °C | Buried wine grapes, Ningxia | Wang Suyan et al. 2017, *Acta Ecol Sin* 37 | 10.5846/stxb201604180721 (2026-09-23) | abstract | unverified | Patrick Choi, 2026-09-23 | Stated as the local critical temperature (冬季受冻临界气温). Origin of the threshold not traced. |
| Huglin day-length coefficient k by abs(latitude) | ≤40: 1.00; (40,42]: 1.02; (42,44]: 1.03; (44,46]: 1.04; (46,48]: 1.05; (48,50]: 1.06 | - | all | Huglin 1978, **primary not accessed**. Cited as *C R Acad Agric Fr* 64:1117 (Hall & Jones 2010) and as Symp. Int. Écologie de la Vigne, Constanța, pp. 89–98 (Tonietto & Carbonneau 2004, doi:10.1016/j.agrformet.2003.06.001); both from Crossref-deposited reference lists. Values as implemented in xclim 0.62.0 `huglin_day_length_latitude_coefficient(method="huglin")` | no DOI | xclim source code + docstring | unverified | Patrick Choi, 2026-09-24 | Our `huglin_k` matches xclim's bands exactly. |
| Huglin k above 50° latitude | 1.06 (model implementation) | - | Minusinsk (~53.7 N) only | **No published value**: Huglin's table stops at 50°. xclim's docs say the default is 1.0, but its code gives 2.0 (bug, see RESEARCH_LOG 2026-09-24) | - | - | **Method decision 2026-09-24: hold the last tabulated value (1.06)** | Patrick Choi, 2026-09-24 | Alternatives considered: 1.0 (no adjustment), or a day-length formula (Hall & Jones 2010, *Aust J Grape Wine Res* 16:389–404, doi:10.1111/j.1755-0238.2010.00100.x; xclim "jones" method). |
| Huglin window | Apr 1–Sep 30 (N); Oct 1–Mar 31 (S) | - | all | as documented in xclim 0.62.0 (citing Huglin 1978) | - | docstring | unverified | Patrick Choi, 2026-09-24 | xclim notes that the ICCLIM implementation runs to Oct 31 instead. |
| Winkler GDD base and window | base 10 °C; Apr 1–Oct 31 (N), Oct 1–Apr 30 (S); daily mean = (Tmax+Tmin)/2, negative days count 0 | °C | all | Amerine & Winkler 1944, *Hilgardia* 15:493–675 (details from Crossref), **not opened** | 10.3733/hilg.v15n06p493 (2026-09-24) | - | unverified | Patrick Choi, 2026-09-24 | Code matches this definition (hand loop and xclim agree to 1e-6, Ithaca 1991–2020). |

## Current state (2026-09-24)

- Rows dated 2026-09-23 are literature values from the Phase 1 novelty check. **None is confirmed and none is
  used in any model yet.**
- Rows dated 2026-09-24 document index definitions that **the code already uses** (GDD, Huglin). They are
  unverified against the primary sources, which were not accessible. Huglin k above 50° is a methodological choice (hold 1.06). `data/cultivar_params.csv` still contains **PLACEHOLDER values only**; they exist to
test the pipeline and must not be used for any result.
