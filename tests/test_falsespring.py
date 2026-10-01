import numpy as np
import pytest
from coldvine.falsespring import GREEN_CAP, HYBRID_LABEL, WAUS2_BUDBREAK_HC, season_events
from coldvine.firewall import FirewallError, check


def synthetic():
    """Hardening to -25 at day 100, then losing hardiness to +12 by day 250 (a projected curve)."""
    d = np.arange(260)
    ch50 = np.where(d <= 100, -6 - 19 * d / 100, -25 + 37 * (d - 100) / 150)
    tmin = np.full(260, 2.0)
    return d, ch50, tmin


def test_onset_budbreak_and_events():
    d, ch50, tmin = synthetic()
    tmin[[130, 131, 132]] = -30.0          # one 3-day frost after onset, below LT50  -> 1 event, 3 days
    tmin[200] = -5.0                        # later frost below the capped threshold  -> 1 event
    r = season_events(tmin, ch50, ch50, 50, budbreak_ch=10.0)
    assert r["onset"] == 101
    assert r["budbreak"] == int(np.argmax((d >= 101) & (ch50 >= 10)))
    assert r["events"] == 2 and r["event_days"] == 4 and r["false_spring"]


def test_green_tissue_cap_and_post_budbreak_window():
    d, ch50, tmin = synthetic()
    bb = int(np.argmax((d >= 101) & (ch50 >= 10)))
    tmin[bb + 5] = -1.5                     # after budbreak CH is positive, capped at -1.2: -1.5 counts
    tmin[bb + 8] = -1.0                     # -1.0 is above the cap: no damage
    r = season_events(tmin, ch50, ch50, 50, 10.0)
    assert r["events"] == 1 and r["event_days"] == 1
    assert season_events(tmin, ch50, ch50, 50, 10.0, post_days=3)["events"] == 0   # outside the window
    assert GREEN_CAP[50] == -1.2


def test_midwinter_kill_and_uncovering_date():
    d, ch50, tmin = synthetic()
    tmin[50] = -30.0                        # before onset, below LT50 -> midwinter kill, not a false spring
    tmin[120] = -30.0
    r = season_events(tmin, ch50, ch50, 50, 10.0)
    assert r["midwinter_kill"] and r["midwinter_kill_days"] == 1 and r["events"] == 1
    assert season_events(tmin, ch50, ch50, 50, 10.0, from_day=121)["events"] == 0   # vine still covered


def test_cells_axis_matches_single_runs():
    d, ch50, tmin = synthetic()
    t2 = tmin.copy(); t2[130] = -30.0
    r = season_events(np.c_[tmin, t2], np.c_[ch50, ch50], np.c_[ch50, ch50], 50, 10.0)
    assert r["events"].tolist() == [0, 1]


def test_firewall_blocks_study_region_until_registered(tmp_path):
    cfg = tmp_path / "firewall.yaml"
    cfg.write_text("amendment_registered: false\namendment_reference: null\n")
    with pytest.raises(FirewallError):
        check("study_region_false_spring", cfg)
    check("synthetic", cfg); check("validation_error_metrics", cfg)          # always allowed
    cfg.write_text("amendment_registered: true\namendment_reference: https://osf.io/xxxx\n")
    check("study_region_false_spring", cfg)


def test_no_budbreak_rule_counts_dormant_bud_frosts_to_season_end():
    d = np.arange(260)                                   # hybrid-like curve: capped at -10 (least-hardy observed)
    hc = np.where(d <= 100, -10 - 18 * d / 100, np.minimum(-28 + 18 * (d - 100) / 60, -10.0))
    tmin = np.full(260, 2.0)
    tmin[[165, 240]] = -12.0                             # both below the capped hardiness (-10), one very late
    r = season_events(tmin, hc, hc, 50, budbreak_ch=None)
    assert r["budbreak"] == -1 and r["events"] == 2 and r["event_days"] == 2
    assert season_events(tmin, hc, hc, 50, budbreak_ch=WAUS2_BUDBREAK_HC["Concord"])["budbreak"] == -1   # never reached
    assert HYBRID_LABEL == "dormant-bud false springs (lower bound)"
