# Research log

Newest entries at the bottom. Each entry: date, decision, reason, open questions.
Entries marked **[decision pending]** track methodological questions to evaluate and resolve.

---

## 2026-09-23: Phase 0: orient

### Environment
- Machine: Windows 11, Python 3.12.7 in a project virtualenv (`.venv`), git 2.45.
- `make` and R are **not installed**. `python3` on this machine is the Microsoft Store stub, not real Python.
- Exact package versions pinned in `requirements-lock.txt` (numpy 2.5.3, pandas 3.0.6, xarray 2026.7.0, scipy 1.18.1, ...).

### Decisions
| Decision | Reason |
|---|---|
| Treat `C:\src\viti-gaps\viti-gaps` (inner folder) as the repo root and `git init` there. | It holds README, Makefile, src/. The outer folder only wraps it (probably from unzipping). |
| First commit = files exactly as received. | Gives an untouched baseline to diff against. |
| Project virtualenv instead of installing into the global Python. | Isolates this project's package versions; makes the environment reproducible (Rule 6). |
| Add `requirements-lock.txt` (exact versions) alongside the loose `requirements.txt`. | Rule 6: pin versions. `make install` now installs from the lock file. |
| Add `.gitattributes` forcing LF line endings. | This machine's git converts to CRLF, which can break Makefiles/shell scripts on Linux/Mac. |
| Ran the Makefile recipes directly instead of via `make`. | `make` is not installed on this machine; running recipes directly in PowerShell avoids adding unnecessary system dependencies. |
| Fixed: config files now read as UTF-8 (`vitigaps/config.py`). | On Windows, Russian/Chinese text in config.yaml crashed (UnicodeDecodeError). Needed for Phase 1 multilingual searches. Pure bug fix, no method change. |
| Fixed: `openalex.dedupe` no longer merges distinct non-Latin-title papers. | Title matching kept only a-z/0-9, so all Cyrillic/CJK titles (no DOI) from the same year collapsed into one record. Would silently drop Russian/Chinese literature in Phase 1. |

### Results
- `make test` equivalent: 13/13 original tests passed on arrival; 16/16 after fixes (3 tests added).
- `make demo` equivalent: runs end-to-end on synthetic data; outputs in `outputs/demo/`. Numbers are meaningless by design.

### Weaknesses confirmed by small probes (not yet fixed; scheduled)
1. `climate.add_season_coords` crashes on cftime / `noleap` calendars used by most CMIP6 data. -> Phase 2.
2. `climate.load_scenario` fails on the new Copernicus ERA5 NetCDF layout (`valid_time`, not `time`). -> Phase 2/3.
3. Masked cells (ocean/NaN, common in ERA5-Land at coastal sites like Tampa, Vladivostok, Santa Cruz) get GDD = 0, Huglin = 0, heat days = 0 instead of "missing", which biases regional means downward. -> Phase 2.
4. In leap years every season day-of-year after Feb 28 is shifted by one (Apr 1 = day 92, and Dec 30/31 share day 365). Growing-season windows are off by one day in leap years. -> Phase 2.
5. No dask chunking: whole grids are loaded into memory. -> Phase 2.
6. Screening keyword `RDI` has no word boundaries (matches "accordingly"). Affects screening order only. -> revisit with the deficit-irrigation work.
7. The climate code is growing-season-only (Apr-Oct) and temperature-only; Projects A/B need a dormant-season year (autumn -> spring), snow depth and soil temperature. None of the Phase 4 modules exist yet.
8. `data/cultivar_params.csv` is entirely PLACEHOLDER values (the file says so).

### Open questions
- **[decision pending]** Install GNU make (e.g. via `winget`), or keep running recipes directly in PowerShell?
- **[decision pending]** Flatten the nested `viti-gaps/viti-gaps` folder?
- Kovacs et al. 2003 figures in initial notes (37-93% shoot loss; V. amurensis to about -45 °C) are not yet verified against the source. -> Phase 1.
- The README still frames the repo around deficit irrigation and suitable-area loss (the "Later" project). Rewrite after the Phase 1 novelty check settles the framing.

---
