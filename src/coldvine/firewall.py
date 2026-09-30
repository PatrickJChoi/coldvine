"""The preregistered firewall (PREREGISTRATION sections 3 and 11) as a code-level guard.

No false-spring outcome, including midwinter kill, may be computed on study-region weather until the Phase 4
amendment is registered. Scripts that would do so call `check("study_region_false_spring")` first; it raises
unless configs/firewall.yaml records the amendment as registered (with its OSF reference). Validation against
observed hardiness or phenology data (error metrics only) and synthetic tests are always allowed.
"""
from __future__ import annotations

from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[2] / "configs" / "firewall.yaml"
ALWAYS_ALLOWED = {"synthetic", "validation_error_metrics"}


class FirewallError(RuntimeError):
    pass


def status(path: Path = CONFIG) -> dict:
    if not Path(path).exists():
        return {"amendment_registered": False}
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {"amendment_registered": False}


def check(context: str, path: Path = CONFIG) -> None:
    if context in ALWAYS_ALLOWED:
        return
    s = status(path)
    if not (s.get("amendment_registered") and s.get("amendment_reference")):
        raise FirewallError(f"'{context}' is blocked until the Phase 4 amendment is registered "
                            f"(set amendment_registered and amendment_reference in {path.name}).")
