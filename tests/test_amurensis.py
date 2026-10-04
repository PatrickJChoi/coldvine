import openpyxl
import pandas as pd
import pytest
from coldvine.amurensis import (field_means, in_published_period, read_deacc, read_field, read_plan, species_means,
                                split_day0)

ROWS = ["Chill,Species,Cultivar,Temperature,Day,LTE",
        "860.77,Amurensis,1,4,0,24.0", "860.77,Amurensis,1,4,0,25.0", "860.77,Amurensis,1,4,3,23.0",
        "860.77,Amurensis,1,22,0,24.0", "860.77,Amurensis,1,22,0,25.0", "860.77,Amurensis,1,22,3,20.0"]


def test_read_deacc_cr_line_endings_and_sign(tmp_path):
    f = tmp_path / "d.csv"
    f.write_bytes("\r".join(ROWS).encode())                      # CR-only, no final terminator
    d = read_deacc(f)
    assert len(d) == 6 and d.clone.unique().tolist() == ["PI 1"]
    assert d.LTE_C.max() == -20.0 and (d.LTE_C < 0).all()


def test_split_day0_keeps_field_rows_once_and_checks_repeats(tmp_path):
    f = tmp_path / "d.csv"
    f.write_bytes("\r".join(ROWS).encode())
    field, treat = split_day0(read_deacc(f))
    assert len(field) == 2 and sorted(field.LTE_C) == [-25.0, -24.0] and len(treat) == 2
    bad = tmp_path / "bad.csv"
    bad.write_bytes("\r".join(ROWS[:-2] + ["860.77,Amurensis,1,22,0,30.0", ROWS[-1]]).encode())
    with pytest.raises(ValueError):
        split_day0(read_deacc(bad))


def test_read_plan_finds_amurensis_columns_from_label_row(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Experiment name", "Date of collection", "Chill", "Portions", "Temperatures (GC)", "Cultivars"])
    ws.append(["Deacc 1", pd.Timestamp("2014-11-19").to_pydatetime(), 709.22, 30.7, "4,22", "CS", 588632, None, 588653])
    ws.append(["Deacc 2", pd.Timestamp("2015-12-01").to_pydatetime(), 860.77, 38.4, "4,10", "CS", 588632, 588641, None])
    ws.append([None, pd.Timestamp("2016-12-25").to_pydatetime(), 363.28, 9.2, None, "Vinifera", "Amurensis", None, "Riparia"])
    ws.merge_cells("G4:H4")
    f = tmp_path / "plan.xlsx"
    wb.save(f)
    p = read_plan(f)
    assert p.amurensis_clones.tolist() == ["PI 588632", "PI 588632;PI 588641", ""]
    assert p.label_row.tolist() == [False, False, True] and p.portions.tolist() == [30.7, 38.4, 9.2]


def test_field_means_pooled_by_accession_original_and_exclusions():
    e = pd.DataFrame({"season": "2012-13", "PI": ["PI 1", "PI 1", "PI 2", "PI 2"],
                      "sampling_date": pd.to_datetime(["2012-11-10"] * 4), "LTE_C": [-20.0, -22.0, -18.0, -30.0],
                      "in_original_mean": [True, True, True, False]})
    assert field_means(e).LTE_C.item() == -22.5 and field_means(e).n.item() == 4
    assert field_means(e, how="median").LTE_C.item() == -21.0
    assert field_means(e, how="original").LTE_C.item() == -20.0
    assert field_means(e, by_accession=True).LTE_C.tolist() == [-21.0, -24.0]
    assert field_means(e, exclude=[("PI 2", "2012-11-10")]).LTE_C.item() == -21.0


def test_species_means_average_the_accession_means():
    e = pd.DataFrame({"season": "2013-14", "PI": ["PI 1", "PI 1", "PI 1", "PI 2", "PI 2", "PI 1"],
                      "sampling_date": pd.to_datetime(["2014-04-17"] * 5 + ["2014-04-30"]),
                      "LTE_C": [-20.0, -22.0, -24.0, -10.0, -30.0, -5.0],
                      "in_original_mean": [True, True, True, True, False, True]})
    s = species_means(e)                                  # original: PI 1 -22, PI 2 -10 (pooled would be -19)
    assert s.LTE_C.tolist() == [-16.0, -5.0] and s.n_accessions.tolist() == [2, 1] and s.n.tolist() == [4, 1]
    assert species_means(e, how="mean").LTE_C.iloc[0] == -21.0
    one = species_means(e, exclude=[("PI 2", "2014-04-17")])
    assert one.LTE_C.iloc[0] == -22.0 and one.n_accessions.iloc[0] == 1


def test_in_published_period_includes_both_ends():
    x = pd.DataFrame({"season": "2012-13",
                      "sampling_date": pd.to_datetime(["2012-11-05", "2012-11-06", "2013-03-31", "2013-04-01"])})
    assert in_published_period(x).tolist() == [False, True, True, False]
    late = pd.DataFrame({"season": ["2013-14"], "sampling_date": pd.to_datetime(["2014-04-30"])})
    assert not in_published_period(late).item()
    with pytest.raises(KeyError):
        in_published_period(pd.DataFrame({"season": ["2015-16"], "sampling_date": pd.to_datetime(["2015-12-01"])}))


def test_read_field_converts_dates_and_pi(tmp_path):
    f = tmp_path / "f.xlsx"
    pd.DataFrame({"season": ["2012-13"], "PI": [588634], "sampling_date": [pd.Timestamp("2012-11-10")],
                  "LTE_C": [-19.0], "in_original_mean": [True]}).to_excel(f, sheet_name="exotherms", index=False)
    e = read_field(f)
    assert e.PI.item() == "PI 588634" and e.sampling_date.dt.year.item() == 2012
