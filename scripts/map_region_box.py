"""Map a study region's bounding box on shaded elevation, with named towns marked.

    .venv\\Scripts\\python scripts\\map_region_box.py minusinsk --towns Minusinsk Abakan --margin 2.5

Elevation: NOAA ETOPO1 (1 arc-minute) subset from the NOAA ERDDAP server (no account; free use and
redistribution). Reference: Amante, C. and B. W. Eakins (2009), ETOPO1 1 Arc-Minute Global Relief Model,
NOAA Technical Memorandum NESDIS NGDC-24. Town coordinates: Open-Meteo geocoding API.
Output: docs/maps/<region>_box.png; raw subset cached in data/raw/etopo/.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import requests
import xarray as xr
import yaml

ROOT = Path(__file__).resolve().parents[1]
ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.nc"
# Text and mark tokens (dataviz reference palette, light mode)
SURFACE, INK, INK_2 = "#fcfcfb", "#0b0b0b", "#52514e"
BOX_COLOR, TOWN_COLOR = "#2a78d6", "#eb6834"      # categorical slots 1 and 2


def box_outline(box):
    """Closed lon/lat outline of a [north, west, south, east] box."""
    n, w, s, e = box
    return [w, e, e, w, w], [s, s, n, n, s]


def fetch_etopo(n, w, s, e, cache: Path) -> xr.DataArray:
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        q = f"?altitude%5B({s}):1:({n})%5D%5B({w}):1:({e})%5D"
        r = requests.get(ERDDAP + q, timeout=300)
        r.raise_for_status()
        cache.write_bytes(r.content)
    return xr.open_dataset(cache)["altitude"]


def geocode(name: str, country: str) -> tuple[float, float]:
    h = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": name, "count": 1, "countryCode": country}, timeout=60).json()["results"][0]
    return h["latitude"], h["longitude"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("region")
    ap.add_argument("--towns", nargs="*", default=[])
    ap.add_argument("--country", default="RU")
    ap.add_argument("--margin", type=float, default=2.0, help="degrees shown around the box")
    ap.add_argument("--zmax", type=float, default=1500, help="top of the colour scale (m); higher = darkest")
    ap.add_argument("--label-sides", nargs="*", default=[], help="'left' or 'right' per town, to avoid overlaps")
    a = ap.parse_args(argv)
    reg = yaml.safe_load(open(ROOT / "configs" / "regions.yaml", encoding="utf-8"))["regions"][a.region]
    n, w, s, e = reg["box"]
    N, W, S, E = n + a.margin, w - a.margin, s - a.margin, e + a.margin
    z = fetch_etopo(N, W, S, E, ROOT / "data" / "raw" / "etopo" / f"etopo1_{a.region}.nc")

    aspect = 1 / np.cos(np.deg2rad((N + S) / 2))            # km-correct aspect at this latitude
    height = 6.2
    width = min(11.0, height * (E - W) / ((N - S) * aspect) + 1.9)   # + room for the colour bar
    fig, ax = plt.subplots(figsize=(width, height + 0.9), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    img = ax.pcolormesh(z.longitude, z.latitude, z.clip(min=0), cmap="Greys", vmin=0, vmax=a.zmax,
                        shading="auto", rasterized=True)
    ax.contour(z.longitude, z.latitude, z, levels=[500], colors=[INK_2], linewidths=0.6, linestyles="--")
    ax.contour(z.longitude, z.latitude, z, levels=[1000], colors=[INK_2], linewidths=0.9)
    ax.plot([], [], "--", color=INK_2, lw=0.8, label="500 m contour")
    ax.plot([], [], "-", color=INK_2, lw=0.9, label="1000 m contour")
    bx, by = box_outline(reg["box"])
    ax.plot(bx, by, color=BOX_COLOR, lw=2, solid_joinstyle="round", label="Proposed box")
    for i, t in enumerate(a.towns):
        lat, lon = geocode(t, a.country)
        side = a.label_sides[i] if i < len(a.label_sides) else "right"
        ax.plot(lon, lat, "o", ms=8, color=TOWN_COLOR, mec=SURFACE, mew=2, zorder=5,
                label="Towns" if i == 0 else None)
        ax.annotate(t, (lon, lat), xytext=(-9 if side == "left" else 9, 0), textcoords="offset points",
                    ha="right" if side == "left" else "left", va="center", fontsize=10, color=INK, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.2", fc=SURFACE, ec="none", alpha=0.85))
    ax.set_xlim(W, E); ax.set_ylim(S, N)
    ax.set_aspect(aspect)
    ax.set_xlabel("Longitude (°E)", color=INK_2); ax.set_ylabel("Latitude (°N)", color=INK_2)
    ax.tick_params(colors=INK_2, labelsize=8)
    for sp in ax.spines.values():
        sp.set_color("#d9d8d4")
    cb = fig.colorbar(img, ax=ax, shrink=0.8, pad=0.03, extend="max")
    cb.set_label("Elevation (m), ETOPO1", color=INK_2); cb.ax.tick_params(colors=INK_2, labelsize=8)
    cb.outline.set_edgecolor("#d9d8d4")
    ax.set_title(f"{reg['name']}\nProposed box {s}–{n}°N, {w}–{e}°E", fontsize=11, color=INK, loc="left")
    ax.legend(loc="lower left", fontsize=8, frameon=True, facecolor=SURFACE, edgecolor="#d9d8d4", labelcolor=INK)
    out = ROOT / "docs" / "maps" / f"{a.region}_box.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(out, dpi=170, facecolor=SURFACE); plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
