"""POST HOC plausibility check (not registered; decides nothing): predicted Finger Lakes midwinter-kill seasons
(NYUS.1 LT50, station-corrected sites, local days) for Riesling and Cabernet Sauvignon, set beside winters with
documented winter injury (sources in RESEARCH_LOG.md, 2026-10-17).

    $env:PYTHONPATH="src;scripts"; .venv\\Scripts\\python scripts\\posthoc_fl_midwinter_kill.py

Output: docs/phase6/posthoc_fl_midwinter_kill.csv (number of the four sites with predicted kill, per season)
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTED = {2004: "Jan 2004 freeze", 2005: "2004-05 (Cornell Chronicle 2007)", 2014: "2013-14 survey",
              2015: "2014-15 survey", 2022: "Jan 2022"}


def main():
    s = pd.read_pickle(ROOT / "outputs/phase6/outcomes_site.pkl")
    d = s[(s.series == "station-corrected") & (s.daydef == "local") & (s.region == "finger_lakes")]
    t = pd.DataFrame({cv: d.groupby("season")[f"mk|NYUS.1 {cv} LT50"].agg(lambda x: int(x.astype(float).sum()))
                      for cv in ["Riesling", "Cabernet Sauvignon"]})
    t["documented_injury"] = t.index.map(DOCUMENTED).fillna("")
    t.index.name = "season (spring year)"
    t.to_csv(ROOT / "docs/phase6/posthoc_fl_midwinter_kill.csv")
    print(t.loc[list(DOCUMENTED)])
    for cv in ["Riesling", "Cabernet Sauvignon"]:
        for lo, lab in [(1951, "1951-2025"), (2000, "2000-2025")]:
            x = t.loc[lo:, cv]
            print(cv, lab, "seasons:", len(x), ">=1 site:", (x >= 1).sum(), ">=3 sites:", (x >= 3).sum(), "all 4:", (x == 4).sum())
    print("Riesling >=3 sites since 2000:", list(t.loc[2000:][t.loc[2000:, "Riesling"] >= 3].index))


if __name__ == "__main__":
    main()
