import pandas as pd
from vitigaps.openalex import _norm_title, dedupe, fetch_query, reconstruct_abstract, score_record


def test_reconstruct_abstract():
    assert reconstruct_abstract({"water": [1], "Deficit": [0], "stress": [2]}) == "Deficit water stress"
    assert reconstruct_abstract(None) == ""


def test_dedupe_by_doi_and_title():
    df = pd.DataFrame({
        "openalex_id": ["W1", "W2", "W3", "W4"],
        "doi": ["10.1/a", "10.1/a", None, None],
        "title": ["A", "A", "Same Title!", "same title"],
        "year": [2010, 2010, 2012, 2012],
    })
    assert len(dedupe(df)) == 2


def test_norm_title_any_script():
    assert _norm_title("Same Title!") == _norm_title("same  title") == "sametitle"
    assert _norm_title("Морозостойкость, Винограда") == "морозостойкостьвинограда"
    assert _norm_title(None) == ""


def test_dedupe_keeps_distinct_non_latin_and_untitled():
    df = pd.DataFrame({
        "openalex_id": ["W1", "W2", "W3", "W4", "W5", "W6"],
        "doi": [None] * 6,
        "title": ["Морозостойкость винограда", "Укрывная культура винограда",
                  "山葡萄抗寒性", "山葡萄 抗寒性!", None, ""],
        "year": [2015] * 6,
    })
    # W4 duplicates W3 after normalisation; untitled records can't be matched by title, so both stay.
    assert list(dedupe(df)["openalex_id"]) == ["W1", "W2", "W3", "W5", "W6"]


def test_score_needs_design_and_outcome():
    t = {"design": ["deficit irrigation"], "measure": ["stem water potential"],
         "outcome": ["anthocyanin"], "exclude": ["review"]}
    hi = score_record("Deficit irrigation raises anthocyanin", "stem water potential", t)
    lo = score_record("A review of anthocyanin", "", t)
    assert hi["priority"] > lo["priority"]


class FakeResp:
    def __init__(self, data, code=200): self._d, self.status_code = data, code
    def json(self): return self._d
    def raise_for_status(self): pass


class FakeSession:
    """Two pages, then next_cursor=None."""
    def __init__(self): self.calls = 0
    def get(self, url, params, timeout):
        self.calls += 1
        if params["cursor"] == "*":
            return FakeResp({"results": [{"id": "W1"}], "meta": {"next_cursor": "c2"}})
        return FakeResp({"results": [{"id": "W2"}], "meta": {"next_cursor": None}})


def test_cursor_paging():
    cfg = {"from_year": 2000, "to_year": 2001, "mailto": "a@b.c"}
    s = FakeSession()
    assert [r["id"] for r in fetch_query("q", cfg, s)] == ["W1", "W2"] and s.calls == 2
