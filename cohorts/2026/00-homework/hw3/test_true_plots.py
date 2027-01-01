"""Tests of true_plots.py. They check the numbers behind each plot. No GPU and no download."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("sklearn")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np
import true_plots as tp
from matplotlib.figure import Figure


@pytest.fixture(scope="module")
def facts():
    return {name: draw(Figure().subplots()) for name, draw in tp.PLOTS.items()}


def test_every_plot_names_its_data_and_its_example():
    assert list(tp.PLOTS) == list(tp.SOURCES) and len(tp.PLOTS) == 16
    assert all(data and page.endswith(".html") for data, page in tp.SOURCES.values())


def test_no_flower_stands_inside_the_street(facts):
    svm = facts["support-vector-machines"]
    assert svm["right"] == 1
    assert svm["smallest_distance"] == pytest.approx(1, abs=1e-3)


def test_lda_is_straight_and_qda_is_curved(facts):
    assert facts["lda-qda"]["LDA"] < 1e-9 < 1e-3 < facts["lda-qda"]["QDA"]


def test_the_five_closest_vote_and_the_majority_wins(facts):
    knn = facts["nearest-neighbors"]
    assert len(knn["votes"]) == 5 and set(knn["votes"]) == {0, 1}
    assert knn["answer"] == int(sum(knn["votes"]) > 2)
    assert sorted(knn["distances"])[4] == pytest.approx(knn["farthest_neighbor"])


def test_two_questions_make_three_boxes(facts):
    tree = facts["decision-trees"]
    assert len(tree["cuts"]) == 2 and tree["boxes"] == 3 and tree["right"] > 0.9


def test_the_flowers_are_tilted_and_the_model_ignores_it(facts):
    assert min(facts["naive-bayes"]["real_correlation"]) > 0.3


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


def test_doubt_grows_away_from_the_data(facts):
    assert facts["bayesian-regression"]["far"] > 10 * facts["bayesian-regression"]["near"]
    gauss = facts["gaussian-processes"]
    assert gauss["at_flowers"] > 0.9 and gauss["far_away"] == pytest.approx(0.5, abs=0.01)


def test_the_isotonic_line_never_goes_down(facts):
    line = facts["isotonic-regression"]
    assert line["smallest_step"] >= 0 and line["level_steps"] and line["data_goes_down"]


def test_calibration_makes_the_error_smaller(facts):
    assert (
        facts["probability-calibration"]["after"] < facts["probability-calibration"]["before"] / 2
    )


def test_only_real_measurements_are_kept(facts):
    assert facts["feature-selection"]["kept"] == [
        "sepal length", "sepal width", "petal length", "petal width",
    ]  # fmt: skip


def test_the_steps_are_noisy_and_end_near_the_best_place(facts):
    sgd = facts["stochastic-gradient-descent"]
    assert sgd["some_steps_go_up"] and sgd["best"] <= sgd["end"] < 1.05 * sgd["best"] < sgd["start"]


def test_only_the_straight_line_goes_below_zero(facts):
    assert facts["generalized-linear-models"]["straight_lowest"] < 0
    assert facts["generalized-linear-models"]["curve_lowest"] > 0


def test_together_is_better_than_the_best_single_pair(facts):
    both = facts["cross-decomposition"]
    assert both["together"] > both["best_single"]


def test_a_plot_never_changes_by_itself():
    first, second = (tp.stochastic_gradient_descent(Figure().subplots()) for _ in range(2))
    assert first == second and np.isfinite(first["end"])
