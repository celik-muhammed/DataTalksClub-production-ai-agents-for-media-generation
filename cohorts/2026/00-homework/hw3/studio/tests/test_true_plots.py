"""Tests of true_plots.py. They check the numbers behind each plot. No GPU and no download."""

from __future__ import annotations

import pytest

pytest.importorskip("sklearn")

import numpy as np
from matplotlib.figure import Figure

from ..pictures import true_plots as tp

PLOTS = (
    tp.logistic_regression, tp.lasso, tp.elastic_net,
    tp.probability_calibration, tp.stochastic_gradient_descent, tp.cross_decomposition,
)  # fmt: skip


@pytest.fixture(scope="module")
def facts():
    return {draw.__name__.replace("_", "-"): draw(Figure().subplots()) for draw in PLOTS}


def test_the_curve_is_a_probability(facts):
    curve = facts["logistic-regression"]
    assert curve["goes_up"] and curve["at_half"] == pytest.approx(0.5)
    assert 0 < curve["range"][0] < 0.01 and 0.99 < curve["range"][1] < 1


def test_a_strong_penalty_drops_all_weights(facts):
    lasso = facts["lasso"]
    assert lasso["features"] == 10 and lasso["used"][0] == 0 and lasso["used"][-1] >= 9


def test_lasso_drops_a_twin_and_elastic_net_keeps_both(facts):
    net = facts["elastic-net"]
    assert net["Lasso"][0] != 0 and net["Lasso"][1] == 0
    assert all(net["Elastic-Net"]) and abs(net["correlation"]) > 0.7


def test_calibration_makes_the_error_smaller(facts):
    assert (
        facts["probability-calibration"]["after"] < facts["probability-calibration"]["before"] / 2
    )


def test_the_steps_are_noisy_and_end_near_the_best_place(facts):
    sgd = facts["stochastic-gradient-descent"]
    assert sgd["some_steps_go_up"] and sgd["best"] <= sgd["end"] < 1.05 * sgd["best"] < sgd["start"]


def test_together_is_better_than_the_best_single_pair(facts):
    both = facts["cross-decomposition"]
    assert both["together"] > both["best_single"]


def test_a_plot_never_changes_by_itself():
    first, second = (tp.stochastic_gradient_descent(Figure().subplots()) for _ in range(2))
    assert first == second and np.isfinite(first["end"])
