"""Grapevine pedigrees from the Vitis International Variety Catalogue (VIVC, www.vivc.de).

Used to check whether a cultivar has *Vitis amurensis* in its ancestry. VIVC's pedigree-tree page embeds the
ancestors (about three generations) as JSON in `var myitems=[...]`; each item has a title and its VIVC number
(`kenn_nr`), and `parents` holds [index1, index2, vivc1, vivc2]. Trees are followed upward from their oldest
shown ancestors until parents are unknown (VIVC number 70433, shown as "?").
"""
from __future__ import annotations

import html
import json
import re
from typing import Callable

import pandas as pd

BASE = "https://www.vivc.de/index.php"
UNKNOWN = "70433"                       # VIVC's placeholder for an unknown parent


def search_url(name: str) -> str:
    from urllib.parse import quote
    return (f"{BASE}?r=cultivarname%2Findex&CultivarnameSearch%5Bcultivarnames%5D=cultivarn"
            f"&CultivarnameSearch%5Btext%5D={quote(name)}")


def tree_url(vivc: str) -> str:
    return f"{BASE}?r=passport/viewtree&id={vivc}"


def parse_search(page: str) -> pd.DataFrame:
    """Result rows of a cultivar-name search: name, prime_name, vivc, species, colour, country."""
    rows = []
    for tr in re.findall(r"(?s)<tr[^>]*data-key[^>]*>(.*?)</tr>", page):
        cells = [html.unescape(re.sub(r"\s+", " ", re.sub("<[^>]+>", "", c))).strip()
                 for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", tr)]
        if len(cells) >= 6:
            rows.append(dict(zip(["name", "prime_name", "vivc", "species", "colour", "country"], cells[:6])))
    return pd.DataFrame(rows, columns=["name", "prime_name", "vivc", "species", "colour", "country"])


def parse_tree(page: str) -> list[dict]:
    """Ancestor items of a pedigree-tree page (the variety itself is the item with gen 0)."""
    m = re.search(r"var myitems=(\[.*?\]);", page, re.S)
    if not m:
        return []
    items = json.loads(m.group(1))
    return [{"title": html.unescape(i["title"]).strip(), "gen": int(i["gen"]), "vivc": str(i["kenn_nr"]),
             "parents": [None if p is None else str(p) for p in i["parents"][2:4]],
             "note": i.get("abstg_marker")} for i in items]


def ancestry(vivc: str, fetch: Callable[[str], str], max_trees: int = 60) -> list[dict]:
    """All known ancestors of `vivc`, following truncated branches by fetching further tree pages.
    `fetch(url) -> html` is injected so that tests need no network and callers can cache and rate-limit."""
    seen: dict[str, dict] = {}
    todo, fetched = [vivc], set()
    while todo and len(fetched) < max_trees:
        root = todo.pop()
        fetched.add(root)
        items = parse_tree(fetch(tree_url(root)))
        present = {i["vivc"] for i in items}
        for it in items:
            if it["vivc"] != vivc and it["vivc"] != UNKNOWN:
                seen.setdefault(it["vivc"], it)
            cut = [p for p in it["parents"] if p and p != UNKNOWN and p not in present and p not in seen]
            if cut and it["vivc"] not in fetched and it["vivc"] not in todo:
                todo.append(it["vivc"])                   # branch cut off by the page's depth limit: open its own tree
    return list(seen.values())


def has_species(ancestors: list[dict], word: str = "AMUR") -> list[str]:
    """Titles of ancestors whose name contains `word` (case-insensitive), e.g. 'Vitis Amurensis'."""
    return sorted({a["title"] for a in ancestors if word.upper() in a["title"].upper()})
