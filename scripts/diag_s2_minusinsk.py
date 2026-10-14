"""Read-only diagnostic of S2 vs S1 in Minusinsk (no method change; mirrors future_projectB.run_region)."""
import warnings; warnings.simplefilter("ignore")
import numpy as np, pandas as pd
import future_projectB as b
from coldvine.config import load_config
from coldvine.projectb import features, fit_b3, predict_b3, degree_day_snow, exposure
from coldvine.qdm import apply_by_month
region = "minusinsk"; reg = load_config(b.ROOT / "configs/regions.yaml", "regions")[region]
E = b.era5_daily(region, reg)
days = E["days"]; months = days.month.to_numpy(); winters = np.where(months >= 8, days.year + 1, days.year)
base = (winters >= 1985) & (winters <= 2014); win = np.isin(months, [11, 12, 1, 2, 3, 4])
cells = E["flags"][500]
tmean = (E["tx"] + E["tn"]) / 2
X = features(tmean, E["swe"]); co = fit_b3(X, E["soil2"], months, base)
s2h = degree_day_snow(tmean, E["pr"], 3.5)
m = "HadGEM3-GC31-LL"; sc = "ssp245"; y0, y1 = 2071, 2100
new = {}
for v, key, kind in [("tasmax", "tx", "additive"), ("tasmin", "tn", "additive"), ("snw", "swe", "mult"), ("pr", "pr", "mult")]:
    h = b.model_cells(m, v, "historical", E["lat"], E["lon"], reg, region); f = b.model_cells(m, v, sc, E["lat"], E["lon"], reg, region)
    arr = np.empty_like(E[key], dtype=float)
    for k in range(E[key].shape[1]):
        hh = h[k][(h[k].year >= 1985) & (h[k].year <= 2014)]; ff = f[k][(f[k].year >= y0) & (f[k].year <= y1)]
        arr[:, k] = apply_by_month(E[key][:, k], months, hh.v.to_numpy(), hh.month.to_numpy(), ff.v.to_numpy(), ff.month.to_numpy(), kind="additive" if kind == "additive" else "mult")
    new[key] = arr
ft = (new["tx"] + np.minimum(new["tn"], new["tx"])) / 2
s2f = degree_day_snow(ft, new["pr"], 3.5)
sel = (base & win)[:, None] & cells[None, :]
mean = lambda a: float(a[sel].mean())
share_lt3 = lambda a: float((a[sel] < 3).mean())
print("Nov-Apr means over masked cells, 1985-2014 sequence")
for name, sw in [("ERA5-Land SWE", E["swe"]), ("S2 historical", s2h), ("S1 future (QDM of model snw)", new["swe"]), ("S2 future (degree-day, future T and P)", s2f)]:
    print(f"  {name:40s} mean SWE {mean(sw):6.1f} kg/m2; share of days SWE<3: {share_lt3(sw):.2f}")
print(f"  Tmean hist {mean(tmean):.2f}  future {mean(ft):.2f} degC; precip hist {mean(E['pr']):.2f} future {mean(new['pr']):.2f} mm/day")
train_lowsnow = float((E["swe"][sel] < 3).mean())
print(f"B3 training data: share of Nov-Apr cell-days with SWE < 3 kg/m2: {train_lowsnow:.3f}")
for mo in (12, 1, 2):
    c = co[mo]
    print(f"B3 month {mo}: d(soil)/d(T30) at L=0: {c[2]:+.3f}; at L=log(1+60): {c[2] + c[5]*np.log1p(60):+.3f}; d/d(T7) at L=0 {c[1]:+.3f}")
def E_of(t, sw):
    soil = predict_b3(co, features(t, sw), months)
    ex = exposure(soil[:, cells], months, winters, -5.8, 0.0); return float(ex[(ex.index >= 1985) & (ex.index <= 2014)].values.mean())
for lab, t, sw in [("hist air, S2 hist snow", tmean, s2h), ("future air, S2 hist snow", ft, s2h), ("hist air, S2 future snow", tmean, s2f), ("future air, S2 future snow", ft, s2f), ("hist air, zero snow", tmean, np.zeros_like(s2h)), ("future air, zero snow", ft, np.zeros_like(s2h))]:
    print(f"  E({lab}) = {E_of(t, sw):.2f} days")
print("--- blow-up check (all days, masked cells)")
for name, a, ref in [("S1 future SWE", new["swe"], E["swe"]), ("future precip", new["pr"], E["pr"])]:
    x = a[:, cells]; r = ref[:, cells]
    ratio = np.where(r > 0, x / np.where(r > 0, r, 1), np.nan)
    print(f"  {name}: max {np.nanmax(x):.3g}; 99.9th pct {np.nanpercentile(x, 99.9):.3g}; ERA5 max {np.nanmax(r):.3g}; "
          f"days with value > 10x ERA5 max: {int((x > 10 * np.nanmax(r)).sum())} of {x.size}; cells affected: {int((x > 10 * np.nanmax(r)).any(axis=0).sum())} of {x.shape[1]}")
