"""Create SYNTHETIC data so every pipeline runs end-to-end without downloads.
None of these numbers are real findings.

    python examples/make_demo_data.py && python -m vitigaps.climate --config examples/demo_config.yaml
"""
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

rng = np.random.default_rng(42)
root = Path(__file__).resolve().parents[1]
out = root / "data" / "raw" / "demo"
out.mkdir(parents=True, exist_ok=True)


def fake_climate(years, warming, path):
    time = pd.date_range(f"{years[0]}-01-01", f"{years[1]}-12-31", freq="D")
    lat = np.linspace(42, 50, 12)
    lon = np.linspace(-2, 8, 12)
    doy = time.dayofyear.values
    seasonal = 11 * np.sin(2 * np.pi * (doy - 110) / 365)          # peaks late July
    base = 11.0 + seasonal[:, None, None] - 0.7 * (lat[None, :, None] - 46) \
           + 0.1 * (lon[None, None, :] - 3) + warming
    # year-to-year and day-to-day noise
    yr_anom = rng.normal(0, 0.7, len(np.unique(time.year)))[time.year - years[0]]
    tmean = base + yr_anom[:, None, None] + rng.normal(0, 2.5, (len(time), 1, 1))
    dtr = 11 + rng.normal(0, 1.5, tmean.shape)
    ds = xr.Dataset(
        {"tasmax": (("time", "lat", "lon"), (tmean + dtr / 2).astype("float32")),
         "tasmin": (("time", "lat", "lon"), (tmean - dtr / 2).astype("float32"))},
        coords={"time": time, "lat": lat, "lon": lon})
    for v in ds.data_vars:
        ds[v].attrs["units"] = "degC"
    ds.to_netcdf(path)


def fake_meta(path, n_studies=28):
    cultivars = {"Syrah": "aniso", "Grenache": "iso", "Cabernet Sauvignon": "iso",
                 "Tempranillo": "aniso", "Merlot": "intermediate"}
    rows = []
    for s in range(n_studies):
        cv = rng.choice(list(cultivars))
        timing = rng.choice(["pre_veraison", "post_veraison", "season_long"])
        src = rng.choice(["measured_here", "cited", "assumed"], p=[.3, .4, .3])
        zone = rng.choice(["Csa", "Csb", "BSk", "Cfb"])
        u = rng.normal(0, 0.05)                                     # study random effect
        for season in range(rng.integers(1, 4)):
            for outcome, true in [("yield", -0.18), ("anthocyanins", 0.10), ("tss", 0.02)]:
                eff = true + u + (0.08 if (outcome == "anthocyanins" and timing == "pre_veraison") else 0) \
                      + (-0.08 if (outcome == "yield" and cultivars[cv] == "aniso") else 0)
                n = int(rng.choice([3, 4, 5, 6]))
                mc = {"yield": 12.0, "anthocyanins": 1.2, "tss": 23.0}[outcome]
                mt = mc * np.exp(eff + rng.normal(0, 0.04))
                cv_ = rng.uniform(0.05, 0.18)
                report_se = rng.random() < 0.3
                rows.append({
                    "study_id": f"Demo{2000 + s}", "doi": "", "year": 2000 + s, "country": "", "site": "",
                    "climate_zone": zone, "cultivar": cv, "hydraulic_class": cultivars[cv],
                    "hydraulic_class_source": src, "season": 2000 + s + season, "outcome": outcome,
                    "treatment_label": "RDI", "control_label": "full", "stress_metric":
                    rng.choice(["stem_wp", "leaf_wp", "soil_moisture"]),
                    "stress_value_mpa": round(rng.uniform(-1.6, -0.9), 2), "stress_timing": timing,
                    "mean_t": round(mt, 3), "sd_t": "" if report_se else round(mt * cv_, 3),
                    "se_t": round(mt * cv_ / np.sqrt(n), 3) if report_se else "", "n_t": n,
                    "mean_c": round(mc, 3), "sd_c": "" if report_se else round(mc * cv_, 3),
                    "se_c": round(mc * cv_ / np.sqrt(n), 3) if report_se else "", "n_c": n,
                    "units": "", "data_source": "synthetic", "extractor": "demo", "notes": "SYNTHETIC"})
    pd.DataFrame(rows).to_csv(path, index=False)


if __name__ == "__main__":
    fake_climate((1991, 2010), 0.0, out / "baseline.nc")
    fake_climate((2041, 2060), 2.0, out / "plus2C.nc")
    fake_meta(out / "meta_demo.csv")
    print(f"Synthetic demo data written to {out}")
