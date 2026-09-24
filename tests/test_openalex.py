import pandas as pd
import pytest
from vitigaps import openalex as oa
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
    def get(self, url, params, timeout, headers=None):
        self.calls += 1
        if params["cursor"] == "*":
            return FakeResp({"results": [{"id": "W1"}], "meta": {"next_cursor": "c2"}})
        return FakeResp({"results": [{"id": "W2"}], "meta": {"next_cursor": None}})


def test_cursor_paging():
    cfg = {"from_year": 2000, "to_year": 2001, "mailto": "a@b.c"}
    s = FakeSession()
    assert [r["id"] for r in fetch_query("q", cfg, s)] == ["W1", "W2"] and s.calls == 2


# ---------------------------------------------------------------- 2026 API rules, retries, filters


class HdrResp(FakeResp):
    def __init__(self, data, code=200, headers=None):
        super().__init__(data, code); self.headers = headers or {}


def test_retry_wait_honours_retry_after_and_stops_on_spent_budget():
    assert oa.retry_wait(HdrResp({}, 429, {"Retry-After": "33"}), 0) == 34
    assert oa.retry_wait(None, 3) == 8 and oa.retry_wait(None, 10) == 60   # network error: backoff, capped
    with pytest.raises(RuntimeError, match="budget"):
        oa.retry_wait(HdrResp({}, 429, {"Retry-After": "75000"}), 0)


def test_fetch_waits_out_429_and_reports_count(monkeypatch):
    waits = []
    monkeypatch.setattr(oa.time, "sleep", waits.append)
    pages = [HdrResp({}, 429, {"Retry-After": "3"}),
             HdrResp({"results": [{"id": "W1"}], "meta": {"count": 1, "next_cursor": None}}, 200,
                     {"X-RateLimit-Remaining": "980"})]

    class S:
        def get(self, url, params, timeout, headers=None): return pages.pop(0)
    info = {}
    recs = oa.fetch_query("q", {"from_year": 2000, "to_year": 2001}, S(), info=info)
    assert [r["id"] for r in recs] == ["W1"] and 4 in waits
    assert info == {"count": 1, "budget_remaining": "980"}


def test_fetch_types_filter_and_placeholder_mailto_not_sent():
    seen = {}

    class S:
        def get(self, url, params, timeout, headers=None):
            seen.update(params); return FakeResp({"results": [], "meta": {"next_cursor": None}})
    oa.fetch_query("q", {"from_year": 2000, "to_year": 2001, "types": ["article", "review"],
                         "mailto": "you@example.org"}, S())
    assert seen["filter"].endswith("type:article|review") and "mailto" not in seen


def test_keywords_match_at_word_start_only_for_latin():
    assert oa._any(["RDI"], "Accordingly, cardiac") == 0
    assert oa._any(["RDI"], "RDI-treated vines") == 1
    assert oa._any(["yield"], "higher yields") == 1
    assert oa._any(["抗寒"], "山葡萄抗寒性研究") == 1            # no spaces in Chinese
    assert oa._any(["мороз"], "весенние заморозки") == 1        # Cyrillic still matches anywhere


def test_iter_queries_list_or_topics():
    assert oa.iter_queries(["a", "b"]) == [("", "a"), ("", "b")]
    assert oa.iter_queries({"A": ["x"], "B": ["y", "z"]}) == [("A", "x"), ("B", "y"), ("B", "z")]


def test_to_rows_keeps_topic_type_language():
    rows = oa.to_rows([{"id": "W1", "title": "t", "_topic": "A", "type": "review", "language": "ru"}], {})
    assert rows.loc[0, ["topic", "type", "language"]].tolist() == ["A", "review", "ru"]


def test_api_key_sent_as_header_not_in_url():
    seen = {}

    class S:
        def get(self, url, params, timeout, headers=None):
            seen["params"], seen["headers"] = dict(params), dict(headers or {})
            return FakeResp({"results": [], "meta": {"next_cursor": None}})
    oa.fetch_query("q", {"from_year": 2000, "to_year": 2001, "api_key": "SECRET"}, S())
    assert "SECRET" not in str(seen["params"]) and seen["headers"] == {"Authorization": "Bearer SECRET"}
    oa.fetch_query("q", {"from_year": 2000, "to_year": 2001}, S())
    assert seen["headers"] == {}
