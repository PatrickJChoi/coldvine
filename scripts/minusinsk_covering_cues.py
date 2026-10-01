"""Calendar dates of the local covering cues at the Minusinsk anchor stations, 1985-2014 (amendment 1, section 6).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\minusinsk_covering_cues.py

The Khakassia guide gives the covering of grapevines as weather cues (Dobrodomov 2012, p. 39: at the first
persistent morning frosts; Alekseeva 2012, p. 28: final covering with the onset of stable cold weather) and one
usual date (Alekseeva 2012, p. 27: mid-October). This script dates the two cues each autumn, with the 3-day run
of the registered uncovering rule, to check that the proposed range of covering dates (1 October - 1 November)
spans them:
  first persistent morning frosts: first day from 1 September completing 3 consecutive days with Tmin < 0 degC;
  onset of stable cold:            first day from 1 September completing 3 consecutive days with (Tmax+Tmin)/2 < 0.
GHCN-Daily values with quality flags are dropped; autumns (1 Sep - 31 Dec) with more than 5 missing days are skipped.
Weather statistics only: no hardiness model is run. Output: docs/phase4/minusinsk_covering_cues.csv
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from coldvine.burial import run_completion
from coldvine.stations import read_ghcnd_csv, station_daily

ROOT = Path(__file__).resolve().parents[1]
YEARS = range(1985, 2015)
CUES = {"first persistent morning frosts (3 days Tmin < 0)": "tasmin",
        "onset of stable cold (3 days mean < 0)": "tmean"}


def main():
    elig = pd.read_csv(ROOT / "docs/phase3/station_anchor_eligibility.csv")
    rows = []
    for _, st in elig[(elig.region == "minusinsk") & elig.anchor].iterrows():
        d = station_daily(read_ghcnd_csv(ROOT / "data/raw/ghcnd/by_station" / f"{st.id}.csv.gz"))
        d["tmean"] = (d.tasmin + d.tasmax) / 2
        for y in YEARS:
            w = d.loc[f"{y}-09-01":f"{y}-12-31"].asfreq("D")
            if len(w) < 122 or w[["tasmin", "tasmax"]].isna().sum().max() > 5:
                continue
            for cue, col in CUES.items():
                day = run_completion(w.index, w[col] < 0, f"{y}-09-01", count_before_first=False)
                rows.append({"station": st["name"], "year": y, "cue": cue, "date": day,
                             "doy": day.dayofyear if day is not None else None,
                             "in_range": day is not None and pd.Timestamp(y, 10, 1) <= day <= pd.Timestamp(y, 11, 1)})
    r = pd.DataFrame(rows)

    def mmdd(doy):   # day of year as a non-leap-year date
        return (pd.Timestamp("2001-01-01") + pd.Timedelta(days=round(doy) - 1)).strftime("%d %b")

    out = []
    for (cue, station), g in list(r.groupby(["cue", "station"])) + [((c, "all stations"), r[r.cue == c]) for c in CUES]:
        q = g.doy.dropna().quantile([0.1, 0.5, 0.9])
        out.append({"cue": cue, "station": station, "autumns": int(g.doy.notna().sum()), "p10": mmdd(q[0.1]),
                    "median": mmdd(q[0.5]), "p90": mmdd(q[0.9]),
                    "share_1Oct_1Nov": round(float(g.in_range.mean()), 2)})
    out = pd.DataFrame(out)
    out.to_csv(ROOT / "docs/phase4/minusinsk_covering_cues.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
