import pytest
from coldvine.fetch import (cds_daily_request, files_overlapping, grid_box, isimip_bbox, log_manifest, lon360,
                            nex_ncss_params, pick_latest_versions, tiles, tz_string)

BOX = [43.0, -77.5, 42.0, -76.0]


def test_tz_string():
    assert tz_string(-5) == "utc-05:00" and tz_string(10) == "utc+10:00" and tz_string(0) == "utc+00:00"
    with pytest.raises(ValueError):
        tz_string(5.5)


def test_cds_daily_request_is_one_var_one_stat_one_year():
    r = cds_daily_request("2m_temperature", "daily_maximum", 1985, BOX, -5)
    assert r["variable"] == ["2m_temperature"] and r["year"] == "1985" and r["daily_statistic"] == "daily_maximum"
    assert r["time_zone"] == "utc-05:00" and r["area"] == BOX and len(r["month"]) == 12 and len(r["day"]) == 31


def test_nex_params_convert_longitudes():
    assert lon360(-77.5) == 282.5 and lon360(131.0) == 131.0
    p = nex_ncss_params("tasmax", 2050, BOX)
    assert (p["west"], p["east"], p["north"], p["south"]) == (282.5, 284.0, 43.0, 42.0)
    assert p["temporal"] == "all" and "time_end" not in p          # 360_day files have no Dec 31


def test_pick_latest_versions_prefers_v2():
    names = ["tasmax_day_M_ssp245_r1_gn_2015.nc", "tasmax_day_M_ssp245_r1_gn_2015_v2.0.nc",
             "tasmax_day_M_ssp245_r1_gn_2016.nc", "catalog.nc_not_a_year"]
    assert pick_latest_versions(names) == {2015: "tasmax_day_M_ssp245_r1_gn_2015_v2.0.nc",
                                           2016: "tasmax_day_M_ssp245_r1_gn_2016.nc"}


def test_isimip_bbox_and_file_overlap():
    assert isimip_bbox(BOX) == [-77.5, -76.0, 42.0, 43.0]
    names = ["a_1971_1980.nc", "a_1981_1990.nc", "a_1991_2000.nc", "a_2011_2014.nc", "a_2015_2020.nc"]
    assert files_overlapping(names, 1985, 2014) == ["a_1981_1990.nc", "a_1991_2000.nc", "a_2011_2014.nc"]
    w5e5 = ["tasmax_W5E5v2.0_19790101-19801231.nc", "tasmax_W5E5v2.0_19810101-19901231.nc"]
    assert files_overlapping(w5e5, 1985, 1990) == ["tasmax_W5E5v2.0_19810101-19901231.nc"]


def test_manifest_appends_with_header(tmp_path):
    m = tmp_path / "manifest.csv"
    log_manifest(m, source="s", file="f1", bytes=1, request="{}")
    log_manifest(m, source="s", file="f2", bytes=2, request="{}")
    lines = m.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "utc,source,file,bytes,request" and len(lines) == 3


def test_cds_timeseries_request():
    from coldvine.fetch import cds_timeseries_request
    r = cds_timeseries_request(["2m_temperature"], BOX, "1950-01-02", "2026-09-21")
    assert r == {"variable": ["2m_temperature"], "area": BOX, "date": ["1950-01-02/2026-09-21"],
                 "data_format": "netcdf"}


def test_tiles_cover_box_without_overlap():
    from coldvine.fetch import tiles
    t = tiles([54.5, 90.5, 53.0, 93.0])          # Minusinsk: 1.5 x 2.5 deg -> 2 x 3 tiles
    assert len(t) == 6 and t[0] == [54.5, 90.5, 53.5, 91.5] and t[-1] == [53.5, 92.5, 53.0, 93.0]
    assert all(n - s <= 1 + 1e-9 and e - w <= 1 + 1e-9 for n, w, s, e in t)
    area = sum((n - s) * (e - w) for n, w, s, e in t)
    assert abs(area - 1.5 * 2.5) < 1e-9
    assert tiles([43.0, -77.5, 42.0, -76.0]) == [[43.0, -77.5, 42.0, -76.5], [43.0, -76.5, 42.0, -76.0]]


def test_grid_box_pads_nearest_grid_points_by_half_cells():
    assert grid_box([42.8767], [-77.0307]) == [43.05, -77.15, 42.75, -76.85]      # 3 x 3 points around 42.9, -77.0
    b = grid_box([46.228, 45.079], [-73.016, -74.085])
    assert b == [46.35, -74.25, 44.95, -72.85]
    assert len(tiles(b)) == 4                                                       # 1.4 x 1.4 deg -> 2 x 2 tiles
