"""Validation of the bud-hardiness models against independent observed LT50 (amendment 1, section 9).

    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\validate_hardiness.py              # inputs check only
    $env:PYTHONPATH="src"; .venv\\Scripts\\python scripts\\validate_hardiness.py --run        # Phase 5: error metrics

Observations: NYUS.2.3 LT50 table (Wang et al. 2024), rows not used to fit each model (sets below), averaged per
cultivar, site and date (some sites have 2-4 samples per date). Weather: ERA5-Land hourly 2 m temperature at the
nearest land cell to each site (scripts/fetch_validation_weather.py), on local standard time. Model inputs as in
coldvine.hardiness.daily_inputs (chill portions accumulated hourly from 1 August).
Runs (model, variant):
  NYUS.1 (Concord, Cabernet Sauvignon, Riesling; LT50 parameters): registered season 1 August - 31 July with
    CH = -n on 1 August (amendment 1, section 3), and the authors' season 1 September - 31 May (sensitivity);
  WAUS.2 refit (North et al. 2021; five hybrids) and WAUS.2 (Ferguson et al. 2014; the three NYUS.1 cultivars,
    sensitivity model): whole 1 August - 31 July season, daily mean temperature; registered theta (each
    cultivar's, both dormancy phases) and the sensitivity with theta fixed at 1 and 7 (WAUS2_FIXED_THETA).
Reported per model, variant, cultivar and set: n (dates), RMSE, bias (observed - predicted) and r, next to a
published reference RMSE where one exists. Only NYUS.1 is flagged, when RMSE > 1.5 x its published validation
RMSE; a flag is reported as a limitation for that cultivar and changes no analysis. The hybrid refit has only an
in-sample reference and is reported without a flag; so are the WAUS.2 sensitivity runs. No model is refitted.
Error metrics only: no hardiness series or frost counts are written (Geneva is inside the Finger Lakes study box;
PREREGISTRATION section 3).
Outputs: docs/phase4/validation_inputs.csv (always); docs/phase5/validation_lt50.csv (with --run).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from coldvine.era5land import open_variable
from coldvine.firewall import check
from coldvine.hardiness import NYUS1, WAUS2, WAUS2_FIXED_THETA, daily_inputs, nyus1_season, waus2_season
from coldvine.lt50 import read_nyus23
from coldvine.stations import nearest_land_cell

ROOT = Path(__file__).resolve().parents[1]
LT50 = ROOT / "data/raw/external/NYUS.2/Training and feature importance quantification/All_training_data_NYUS_2_3_LT50.csv"
WX = ROOT / "data" / "raw" / "era5land_ts" / "validation"
NYUS1_CVS = ["Concord", "Cabernet Sauvignon", "Riesling"]
HYBRIDS = ["Brianna", "Frontenac", "La Crescent", "Marquette", "Petite Pearl"]
CANADA = ["Niagara ON", "Lake Erie North Shore ON", "Prince Edward County ON", "Quebec", "Okanagan BC", "Nova Scotia"]
UTC_OFFSET = {"Geneva NY": -5, "Portland NY (Lake Erie)": -5, "Niagara ON": -5, "Lake Erie North Shore ON": -5,
              "Prince Edward County ON": -5, "Quebec": -5, "Michigan": -5, "Nova Scotia": -4, "Madison WI": -6,
              "Prosser WA": -8, "Okanagan BC": -8}
# reference RMSE (degC) shown next to each error: NYUS.1 published validation RMSE (Kovaleski et al. 2023, Fig. 4);
# WAUS.2 refit published in-sample RMSE (North et al. 2021, Results: 1.01 overall; fitted and evaluated on the same
# two seasons), shown for context only
REFERENCE = {("NYUS.1", "Concord"): (2.72, "published validation"),
             ("NYUS.1", "Cabernet Sauvignon"): (2.27, "published validation"),
             ("NYUS.1", "Riesling"): (2.12, "published validation"),
             **{("WAUS.2 refit (North et al. 2021)", cv): (1.01, "published in-sample") for cv in HYBRIDS}}
FLAGGED = {"NYUS.1"}               # flagged only against a published validation (out-of-sample) RMSE
FLAG_FACTOR = 1.5


def utc_offset(region: str, lon: float) -> int:
    """Standard-time offset; the few 'other' sites are in Ontario and Pennsylvania (UTC-5) or Texas (UTC-6)."""
    return UTC_OFFSET.get(region, -5 if lon > -85 else -6)


def observations() -> pd.DataFrame:
    d = read_nyus23(LT50)
    d = d[d.Cultivar.isin(NYUS1_CVS + HYBRIDS)]
    return d.groupby(["Cultivar", "lat", "lon", "Date"], as_index=False).agg(
        LT50=("LT50", "mean"), samples=("LT50", "size"), region=("region", "first"), season=("season", "first"))


def validation_sets(o: pd.DataFrame) -> list[tuple[str, str, str, pd.DataFrame]]:
    """(model, cultivar, set, observations) for the independent sets of amendment 1, section 9."""
    out = []
    for cv in NYUS1_CVS:
        x = o[o.Cultivar == cv]
        gen = x.region == "Geneva NY"
        out.append(("NYUS.1", cv, "Geneva, seasons 2022-2026", x[gen & (x.season >= 2022)]))
        if cv == "Concord":
            out.append(("NYUS.1", cv, "other US sites", x[~gen]))
        else:
            out.append(("NYUS.1", cv, "Canadian monitoring", x[x.region.isin(CANADA)]))
            out.append(("NYUS.1", cv, "all sites except Geneva", x[~gen]))
        out.append(("WAUS.2 (Ferguson et al. 2014)", cv, "all sites except Prosser WA", x[x.region != "Prosser WA"]))
    for cv in HYBRIDS:
        x = o[o.Cultivar == cv]
        out.append(("WAUS.2 refit (North et al. 2021)", cv, "all sites except Madison WI", x[x.region != "Madison WI"]))
        out.append(("WAUS.2 refit (North et al. 2021)", cv, "Quebec", x[x.region == "Quebec"]))
    return [s for s in out if len(s[3])]


def weather_index() -> dict:
    """t2m (lazy) per downloaded site group."""
    return {g.name: open_variable(sorted(g.glob("tile*.zip")), "t2m") for g in sorted(WX.iterdir()) if g.is_dir()}


def site_weather(groups: dict, lat: float, lon: float, offset: int) -> tuple[pd.Series, dict]:
    """Hourly 2 m temperature (degC, local standard time) at the nearest land cell, from the group holding the site."""
    for name, h in groups.items():
        la, lo = h.latitude.values, h.longitude.values
        if la.min() - 0.05 <= lat <= la.max() + 0.05 and lo.min() - 0.05 <= lon <= lo.max() + 0.05:
            clat, clon = nearest_land_cell(h.isel(valid_time=0), lat, lon)
            s = h.sel(latitude=clat, longitude=clon).load().to_series() - 273.15
            s.index = pd.DatetimeIndex(s.index) + pd.Timedelta(hours=offset)
            km = 111.2 * np.hypot(clat - lat, (clon - lon) * np.cos(np.deg2rad(lat)))
            return s, {"group": name, "cell_lat": clat, "cell_lon": clon, "distance_km": round(float(km), 1),
                       "missing_hours": int(s.isna().sum())}
    raise KeyError(f"no downloaded weather for site {lat}, {lon}")


def complete_days(daily: pd.DataFrame, hourly: pd.Series) -> pd.DataFrame:
    """Days with 24 non-missing hours only."""
    n = hourly.notna().groupby(hourly.index.normalize()).sum()
    return daily[n.reindex(daily.index).eq(24)]


def window(w: pd.DataFrame, a: pd.Timestamp, b: pd.Timestamp) -> pd.DataFrame | None:
    """Days a..b if weather starts on day a and has no gaps (it may end early, e.g. in the last season)."""
    x = w.loc[a:b]
    ok = len(x) and x.index[0] == a and len(x) == (x.index[-1] - a).days + 1
    return x if ok else None


NYUS1_VARIANTS = {"registered (from 1 Aug)": ((8, 1), (7, 31)), "authors' season (1 Sep - 31 May)": ((9, 1), (5, 31))}
WAUS2_VARIANTS = {"registered (theta per cultivar)": {}, "theta fixed 1/7 (sensitivity)": WAUS2_FIXED_THETA}


def predict(daily: pd.DataFrame, cultivar: str) -> dict[tuple[str, str], pd.Series]:
    """Predicted LT50 per day for each (model, variant), indexed by date."""
    out = {}
    for s, w in daily.groupby("season"):
        if cultivar in NYUS1_CVS:
            for variant, ((m0, d0), (m1, d1)) in NYUS1_VARIANTS.items():
                x = window(w, pd.Timestamp(s - 1, m0, d0), pd.Timestamp(s, m1, d1))
                if x is not None:
                    ch = nyus1_season(x.MaxC.to_numpy(), x.MinC.to_numpy(), x.Portions.to_numpy(), NYUS1[(cultivar, 50)])
                    out.setdefault(("NYUS.1", variant), []).append(pd.Series(ch, index=x.index))
        model = "WAUS.2 (Ferguson et al. 2014)" if cultivar in NYUS1_CVS else "WAUS.2 refit (North et al. 2021)"
        x = window(w, pd.Timestamp(s - 1, 8, 1), pd.Timestamp(s, 7, 31))
        if x is not None:
            for variant, theta in WAUS2_VARIANTS.items():
                ch = waus2_season(x.Tmean.to_numpy(), WAUS2[cultivar], **theta)
                out.setdefault((model, variant), []).append(pd.Series(ch, index=x.index))
    return {k: pd.concat(v) for k, v in out.items()}


def metrics(e: pd.DataFrame) -> dict:
    err = e.LT50 - e.pred
    varies = len(e) > 2 and e.LT50.std() > 0 and e.pred.std() > 0
    return {"n_dates": int(len(e)), "rmse": round(float(np.sqrt((err ** 2).mean())), 2), "bias_obs_minus_pred":
            round(float(err.mean()), 2), "r": round(float(np.corrcoef(e.LT50, e.pred)[0, 1]), 2) if varies else np.nan}


def summarize(sets, p: pd.DataFrame) -> pd.DataFrame:
    """Error metrics per model, variant, cultivar and set; flag (NYUS.1 only) when RMSE > FLAG_FACTOR x reference."""
    rows = []
    for model, cv, name, s in sets:
        for variant in sorted(p[p.model == model].variant.unique()):
            sel = p[(p.model == model) & (p.variant == variant) & (p.Cultivar == cv)]
            e = s.merge(sel[["lat", "lon", "Date", "pred"]], on=["lat", "lon", "Date"])
            if len(e):
                m = metrics(e)
                ref, kind = REFERENCE.get((model, cv), (None, None))
                flag = bool(m["rmse"] > FLAG_FACTOR * ref) if model in FLAGGED else None
                rows.append({"model": model, "variant": variant, "cultivar": cv, "set": name, **m,
                             "reference_rmse": ref, "reference_kind": kind, "flag": flag})
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true", help="run the models and write error metrics (Phase 5)")
    a = ap.parse_args(argv)
    check("validation_error_metrics")                      # always allowed; recorded for clarity
    o = observations()
    sets = validation_sets(o)
    needed = pd.concat([s[3] for s in sets]).drop_duplicates(["Cultivar", "lat", "lon", "Date"])
    groups = weather_index()
    inputs, preds = [], []
    for (lat, lon), obs in needed.groupby(["lat", "lon"]):
        region = obs.region.iloc[0]
        hourly, info = site_weather(groups, lat, lon, utc_offset(region, lon))
        daily = complete_days(daily_inputs(hourly), hourly)
        covered = obs.Date.isin(daily.index)
        inputs.append({"lat": lat, "lon": lon, "region": region, "utc_offset_h": utc_offset(region, lon), **info,
                       "first_day": daily.index.min().date(), "last_day": daily.index.max().date(),
                       "validation_dates": int(len(obs)), "dates_with_weather": int(covered.sum())})
        if a.run:
            for cv, oc in obs.groupby("Cultivar"):
                for (model, variant), pr in predict(daily, cv).items():
                    m = oc.merge(pr.rename("pred"), left_on="Date", right_index=True)
                    preds.append(m.assign(model=model, variant=variant))
    pd.DataFrame(inputs).to_csv(ROOT / "docs/phase4/validation_inputs.csv", index=False)
    print(pd.DataFrame(inputs).to_string(index=False))
    if not a.run:
        return
    res = summarize(sets, pd.concat(preds))
    out = ROOT / "docs" / "phase5"
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / "validation_lt50.csv", index=False)
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
