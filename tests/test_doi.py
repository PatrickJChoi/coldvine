import requests
from coldvine.doi import check_dois, doi_resolves, find_dois, normalize_doi


class R:
    def __init__(self, code, data=None): self.status_code, self._d = code, data or {}
    def json(self): return self._d
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(str(self.status_code))


class S:
    """Fake doi.org Handle API: one registered DOI, everything else 404, one that errors."""
    def get(self, url, timeout):
        if url.endswith("10.1/ok"):
            return R(200, {"responseCode": 1, "values": [{"type": "URL", "data": {"value": "https://x.org/a"}}]})
        if url.endswith("10.1/boom"):
            raise requests.ConnectionError("down")
        return R(404, {"responseCode": 100})


def test_normalize_doi():
    assert normalize_doi("https://doi.org/10.5344/AJEV.2013.13098.") == "10.5344/ajev.2013.13098"
    assert normalize_doi("doi: 10.1/X") == "10.1/x"


def test_find_dois_in_markdown():
    md = "| a | https://doi.org/10.1093/aob/mcr242 |\n(doi:10.5344/ajev.2013.13098), again 10.1093/AOB/mcr242."
    assert find_dois(md) == ["10.1093/aob/mcr242", "10.5344/ajev.2013.13098"]
    assert find_dois("see (doi:10.1016/S0022-1694(97)00125-X).") == ["10.1016/s0022-1694(97)00125-x"]
    assert find_dois("registration **doi:10.17605/OSF.IO/J2R4T** (registered)") == ["10.17605/osf.io/j2r4t"]
    assert find_dois("(Mastrandrea et al. 2011, doi:10.1007/s10584-011-0178-6):") == ["10.1007/s10584-011-0178-6"]


def test_doi_resolves():
    assert doi_resolves("10.1/ok", S()) == (True, "https://x.org/a")
    assert doi_resolves("10.1/missing", S()) == (False, None)


def test_check_dois_network_error_is_not_reported_as_missing(monkeypatch):
    monkeypatch.setattr("coldvine.doi.time.sleep", lambda s: None)
    res = check_dois(["10.1/ok", "10.1/missing", "10.1/boom"], S())
    assert res.status.tolist() == ["resolves", "NOT FOUND", "error: ConnectionError"]


def test_check_dois_empty_list_has_columns():
    res = check_dois([], S())
    assert list(res.columns) == ["doi", "status", "target", "checked_utc"] and len(res) == 0
