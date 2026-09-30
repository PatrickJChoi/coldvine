import json

from coldvine.vivc import ancestry, has_species, parse_search, parse_tree, tree_url

SEARCH = """<table><tr data-key="1"><td>CONCORD</td><td>CONCORD</td><td>2801</td>
<td>VITIS INTERSPECIFIC CROSSING</td><td>NOIR</td><td>UNITED STATES OF AMERICA</td></tr></table>"""


def page(items):
    return "<script>function setItems(a){ var myitems=" + json.dumps(items) + "; }</script>"


def item(title, gen, vivc, p1=None, p2=None):
    return {"title": title, "gen": gen, "kenn_nr": vivc, "parents": [None, None, p1, p2], "abstg_marker": None}


# Hybrid X = A x B; B = C x D; the page for X stops at gen 2, so D's parents need a second page.
PAGES = {
    tree_url("1"): page([item("X", 0, "1", "2", "3"), item("A", 1, "2", "70433", "70433"),
                         item("B", 1, "3", "4", "5"), item("C", 2, "4"), item("D", 2, "5", "6", "7")]),
    tree_url("5"): page([item("D", 0, "5", "6", "7"), item("Vitis Amurensis", 1, "6"), item("E", 1, "7")]),
}


def test_parse_search_and_tree():
    r = parse_search(SEARCH).iloc[0]
    assert (r["name"], r["vivc"], r["species"]) == ("CONCORD", "2801", "VITIS INTERSPECIFIC CROSSING")
    t = parse_tree(PAGES[tree_url("1")])
    assert [i["title"] for i in t] == ["X", "A", "B", "C", "D"] and t[2]["parents"] == ["4", "5"]


def test_ancestry_follows_truncated_branches_and_finds_amurensis():
    anc = ancestry("1", PAGES.__getitem__)
    assert {a["title"] for a in anc} == {"A", "B", "C", "D", "Vitis Amurensis", "E"}
    assert has_species(anc) == ["Vitis Amurensis"] and has_species(anc, "riparia") == []
