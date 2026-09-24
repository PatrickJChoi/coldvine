"""Live checks against external services. Skipped unless VITIGAPS_LIVE=1 (they cost API budget).

    $env:VITIGAPS_LIVE = "1"; .venv\Scripts\python -m pytest -m live -v
"""
import os

import pytest
import requests

from vitigaps.doi import doi_resolves
from vitigaps.openalex import fetch_query

pytestmark = [pytest.mark.live,
              pytest.mark.skipif(os.environ.get("VITIGAPS_LIVE") != "1", reason="set VITIGAPS_LIVE=1")]


def test_openalex_live_small_query():
    """One page of 5 records (10 credits). Works with or without OPENALEX_API_KEY."""
    cfg = {"from_year": 2013, "to_year": 2014, "per_page": 5, "max_records_per_query": 5,
           "types": ["article"], "api_key": os.environ.get("OPENALEX_API_KEY")}
    info = {}
    recs = fetch_query("dormant bud cold hardiness grapevine model", cfg, requests.Session(), info=info)
    assert 0 < len(recs) <= 5 and info["count"] >= len(recs)
    assert {"id", "title", "publication_year"} <= set(recs[0])
    assert all(2013 <= r["publication_year"] <= 2014 for r in recs)


def test_doi_live():
    assert doi_resolves("10.5344/ajev.2013.13098")[0] is True
    assert doi_resolves("10.9999/definitely-not-registered-xyz")[0] is False
