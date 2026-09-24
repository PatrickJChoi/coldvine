"""Read the YAML config (always as UTF-8, so non-English search terms work on Windows)."""
from __future__ import annotations

import yaml


def load_config(path, section: str | None = None) -> dict:
    """Return the whole config, or one top-level section of it."""
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    return cfg[section] if section else cfg
