import numpy as np
from coldvine.robust import detrended_sd, gamma, product_class, tier


def test_gamma_matches_registered_example():
    p = 0.15
    assert 0.13 <= gamma(np.sqrt(p * (1 - p))) <= 0.17          # section 8: gamma ~ 0.13-0.17 for p = 0.1-0.2


def test_detrended_sd_removes_a_trend():
    y = np.arange(30) * 0.5 + np.tile([1.0, -1.0], 15)
    assert np.isclose(detrended_sd(y), np.std(np.tile([1.0, -1.0], 15), ddof=1), rtol=0.05)


def test_product_classes():
    s = np.full(10, 0.1)
    assert product_class(np.full(10, 0.5), s)["class"] == "robust increase"
    assert product_class(np.r_[np.full(7, 0.5), np.full(3, -0.5)], s)["class"] == "conflicting"
    assert product_class(np.full(10, 0.01), s)["class"] == "no robust change"


def test_tiers():
    up = {"class": "robust increase", "median": 0.2}
    weak = {"class": "robust increase", "median": 0.05}
    none = {"class": "no robust change", "median": 0.03}
    down = {"class": "robust decrease", "median": -0.2}
    assert tier(up, up, +1, 0.1) == "(a) supported"
    assert tier(up, weak, +1, 0.1) == "(b) product-dependent"
    assert tier(up, none, +1, 0.1) == "(b) product-dependent"
    assert tier(none, none, +1, 0.1) == "refuted"                                   # equivalence
    assert tier(none, {"class": "no robust change", "median": 0.3}, +1, 0.1) == "(c) no robust change"
    assert tier(down, down, +1, 0.1) == "refuted"
    assert tier(down, none, +1, 0.1) == "(b) product-dependent, contrary"
