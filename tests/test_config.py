from coldvine.config import load_config


def test_load_config_reads_non_ascii_as_utf8(tmp_path):
    # Russian and Chinese search terms must survive on Windows, where open() defaults to cp1252.
    p = tmp_path / "c.yaml"
    p.write_text('openalex:\n  queries: ["виноград морозостойкость", "山葡萄 抗寒"]\nmeta: {k: 1}\n',
                 encoding="utf-8")
    assert load_config(p, "openalex")["queries"] == ["виноград морозостойкость", "山葡萄 抗寒"]
    assert load_config(p) == {"openalex": {"queries": ["виноград морозостойкость", "山葡萄 抗寒"]},
                              "meta": {"k": 1}}
