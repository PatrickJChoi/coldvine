# viti-gaps

Desk-research toolkit for two contested questions in viticulture:

1. **Does deficit irrigation improve grape quality, and does it depend on cultivar water behaviour?** → systematic search (`openalex`) + meta-analysis (`meta`)
2. **How much wine-growing area does warming remove once cultivar switching is allowed?** → climate indices + suitability scenarios (`climate`)

```
python3 -m venv .venv   # Windows: py -3.12 -m venv .venv
make install     # installs exact versions from requirements-lock.txt into .venv
make test        # unit tests (live API tests: set VITIGAPS_LIVE=1, run pytest -m live)
make demo        # runs everything on SYNTHETIC data -> outputs/demo/
```

`requirements.txt` lists the direct dependencies; `requirements-lock.txt` pins every package to the
versions last verified. Without `make` (e.g. plain Windows PowerShell), run the recipes directly:

```
.venv\Scripts\python -m pip install -r requirements-lock.txt
.venv\Scripts\python -m pytest -q
$env:PYTHONPATH = "src"
.venv\Scripts\python examples\make_demo_data.py
.venv\Scripts\python -m vitigaps.meta --config examples/demo_config.yaml
.venv\Scripts\python -m vitigaps.climate --config examples/demo_config.yaml
```

## Repo layout

```
config.yaml                 all settings for real runs
src/vitigaps/openalex.py    search -> dedupe -> prioritised screening sheet (+ optional OA PDFs)
src/vitigaps/meta.py        lnRR effect sizes, REML random effects, study-clustered meta-regression, forest plots
src/vitigaps/climate.py     GST, Winkler GDD, Huglin, heat days, GFV-style veraison, suitability, adaptation comparison
src/vitigaps/doi.py         check that cited DOIs resolve:  python -m vitigaps.doi NOVELTY_REPORT.md
src/vitigaps/config.py      UTF-8 config loader (non-English search terms work on Windows)
configs/phase1_novelty.yaml Phase 1 literature search (EN/RU/ZH); results in NOVELTY_REPORT.md + docs/phase1/
scripts/check_indices_real_cell.py   GDD/Huglin for a real ERA5-Land cell vs a hand loop and xclim (docs/phase2/)
scripts/benchmark_memory.py          peak memory, whole grid vs dask-chunked
data/DATA_SOURCES.md        where every dataset came from, when, and under what terms
DATA_PLAN.md                Phase 3 plan: sources, variables, sizes, access
configs/regions.yaml        the six study regions: site, bounding box, local standard UTC offset (draft)
scripts/estimate_data_sizes.py       download sizes / request counts per region and source
RESEARCH_LOG.md, PARAM_SOURCES.md   decision log; every model parameter with its source and status
data/extraction_template.csv + data/CODEBOOK.md    what to extract from each paper, and how
data/cultivar_params.csv    PLACEHOLDER cultivar thresholds (replace before real use)
scripts/metafor_check.R     cross-check in R (metafor + clubSandwich CR2)
examples/                   synthetic data generator + demo config
```

## Workflow 1: systematic review and meta-analysis

1. **Register a protocol first** (OSF). Fix the question, inclusion criteria, outcomes, and moderators before you see results.
2. `make search`. Produces `screening.csv` sorted by a transparent keyword priority score, plus `search_log.csv` for your PRISMA diagram. Works without a key (throttled, 1000 credits/day as of 2026-09); a free OpenAlex key raises the budget 10x. Set it as the environment variable `OPENALEX_API_KEY`, never in `config.yaml`. `mailto` is optional.
3. **Screen by hand.** The score only orders the queue. Also search Web of Science/Scopus if you can, and hand-search reference lists; OpenAlex alone will miss some papers.
4. **Extract** into `data/extraction_template.csv` following `data/CODEBOOK.md`. Every number must be checked against the paper, and 20% should be double-extracted.
5. `make meta`. Outputs per outcome: pooled % change, I², Egger-type small-study test (at ≥10 studies), and moderator tables with cluster-robust tests.
6. Cross-check the headline models with `scripts/metafor_check.R`.

**The key analysis for the literature conflict** is the `hydraulic_class` × `hydraulic_class_source` pair: does the cultivar effect hold only when water behaviour was measured rather than assumed?

## Workflow 2: climate suitability

1. **Get daily Tmax/Tmin** for your region as NetCDF: a baseline (e.g. CHELSA-W5E5 or ERA5-Land, 1981–2010) and bias-adjusted CMIP6 futures (e.g. ISIMIP3b). Use several GCMs per scenario; single-model results are not publishable.
2. **Replace `data/cultivar_params.csv`** with sourced values. Thermal-time thresholds come from the Parker et al. GFV papers; GST ranges come from Jones-style maturity groupings. Check the base temperature and start day match `climate.py` (base 0 °C from season day 60).
3. Set `incumbent_cultivars` to what the region grows now, then `make climate`.
4. Main output is `adaptation_comparison.csv`: the share of today's viable area kept with incumbents only vs with any cultivar in the portfolio.

**Before you trust results:**
- Validate predicted veraison against observed phenology or historical harvest-date records for your region.
- Run sensitivity analysis on `latest_veraison_doy`, `max_heat_days` and `suitable_year_fraction`.

## Known limitations (state these in any write-up)

- Suitability here is thermal only: no water balance, frost, disease pressure, or soils.
- Suitable-area shares use the latitude-weighted grid, not planted area. Mask to vineyard land-cover for realistic numbers.
- Robust tests use the CR1 correction. With fewer than about 20 studies, prefer the CR2 results from the R script.
- The demo outputs are synthetic and mean nothing.
