import pandas as pd
from coldvine.lt50 import match_dates, read_nyus1, region, season


def test_season_labels_follow_the_spring_year():
    s = season(pd.Series(["2014-07-31", "2014-08-01", "2015-03-01"]))
    assert s.tolist() == [2014, 2015, 2015]


def test_region_groups():
    assert region(42.88, -77.03) == "Geneva NY" and region(43.16, -79.32) == "Niagara ON"
    assert region(49.11, -119.55) == "Okanagan BC" and region(33.67, -101.82) == "other"


def test_read_nyus1_averages_over_labs_and_match(tmp_path):
    p = tmp_path / "ch.csv"
    p.write_text("Cultivar,LTE,Date,PI,DataType,Location\n"
                 "Cabernet_Sauvignon,-10,10/15/15,A,RawLTE,Geneva\nCabernet_Sauvignon,-12,10/15/15,B,RawLTE,Geneva\n"
                 "Concord,-20,1/2/16,A,RawLTE,Geneva\n")
    m = read_nyus1(p)
    cs = m[m.Cultivar == "Cabernet Sauvignon"].iloc[0]
    assert cs.LTE == -11 and cs.n_buds == 2 and cs.season == 2016
    b = pd.DataFrame({"Cultivar": ["Cabernet Sauvignon"], "Date": [pd.Timestamp("2015-10-15")], "LT50": [-11.2]})
    j = match_dates(m, b, "LTE", "LT50")
    assert j.in_b.tolist() == [True, False] and bool(j.same_value.iloc[0])
