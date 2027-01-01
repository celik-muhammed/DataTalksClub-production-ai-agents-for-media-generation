"""Tests of the posters. They draw real plots, so they need scikit-learn, but no GPU or network."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("sklearn")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import posters
from matplotlib.figure import Figure
from PIL import Image
from topics import COMPARISONS, TOPICS


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """Draw every poster once. A text that does not fit would raise here."""
    out = tmp_path_factory.mktemp("posters")
    return out, {name: posters.draw(name, out / f"{name}.png") for name in posters.POSTERS}


def test_every_poster_is_a_tall_picture(drawn):
    out, facts = drawn
    assert len(facts) == len(TOPICS) + len(COMPARISONS)
    for name in facts:
        with Image.open(out / f"{name}.png") as picture:
            assert picture.size == (2160, 2700)


def test_every_poster_has_one_real_case_and_a_source():
    for poster in posters.POSTERS.values():
        assert poster.case.startswith("Real case:") and poster.case.endswith("?")
        assert poster.data and poster.page.endswith(".html")
    assert all(len(t.plots) == 4 for t in TOPICS.values())
    assert all(len(c.plots) == 9 for c in COMPARISONS.values())


def test_the_typed_numbers_are_the_numbers_of_the_data():
    from sklearn import datasets as d

    words = {name: poster.data for name, poster in posters.POSTERS.items()}
    assert words["support-vector-machines"].startswith(f"{len(d.load_breast_cancer().data)} ")
    assert words["lda-qda"].startswith(f"{len(d.load_wine().data)} ")
    assert words["nearest-neighbors"].startswith(f"{len(d.load_digits().data)} ")
    target = d.load_diabetes().target
    assert words["lasso"].startswith(f"{len(target)} ")
    assert (target.min(), target.max()) == (25, 346)


def test_lda_shares_one_shape_and_qda_does_not(drawn):
    _, lda, qda, _ = drawn[1]["lda-qda"]
    assert lda["same"] and not qda["same"]


def test_neighbors_show_one_right_and_one_wrong_digit(drawn):
    main, by_k, hard, _ = drawn[1]["nearest-neighbors"]
    assert main["shown"] == [1, 0]
    assert by_k["score"] >= main["score"] > by_k["at_50"]
    assert hard["times"] <= main["wrong"]


def test_a_deep_tree_knows_its_data_by_heart_but_not_new_tumors(drawn):
    boxes, sketch, depth, _ = drawn[1]["decision-trees"]
    assert depth["known_end"] == 1 > depth["score"] >= depth["new_end"]
    assert sketch["tumors"] == boxes["tumors"]


def test_more_values_help_the_logistic_model(drawn):
    roc = drawn[1]["logistic-regression"][2]
    assert 0.5 < roc["radius only"] < roc["all 30"] < 1


def test_the_best_length_explains_the_patients_best(drawn):
    best, short, long, curve = drawn[1]["gaussian-processes"]
    assert best["fit"] > max(short["fit"], long["fit"])
    assert curve["best"] == pytest.approx(best["length"], rel=0.1)
    assert best["edge"] > best["middle"]


def test_the_lesson_of_the_nine_regressors_is_true(drawn):
    forest = drawn[1]["nine-regressors"][5]
    assert forest["score"] < forest["right"] / 2


def test_a_text_that_does_not_fit_is_a_fault():
    page = posters.Canvas()
    room = (0.1, 0.1, 0.3, 0.2)
    page.text(0.1, 0.15, "short", 10, room)
    assert page.faults() == []
    page.text(0.1, 0.15, "a text that is much too long for this room", 20, room)
    assert len(page.faults()) == 2  # it leaves the room, and it touches the first text


def test_an_unknown_name_is_refused(tmp_path):
    with pytest.raises(KeyError, match="no poster"):
        posters.draw("nothing", tmp_path / "x.png")


def test_the_same_plot_gives_the_same_file(tmp_path):
    plot = TOPICS["nearest-neighbors"].plots[0]
    for name in ("a.png", "b.png"):
        posters.plot_file(plot, tmp_path / name)
    assert (tmp_path / "a.png").read_bytes() == (tmp_path / "b.png").read_bytes()
    with Image.open(tmp_path / "a.png") as picture:
        assert picture.size == (1600, 1200)


def test_a_plot_does_not_change_the_style_of_others(drawn):
    import matplotlib

    assert matplotlib.rcParams["mathtext.fontset"] == matplotlib.rcParamsDefault["mathtext.fontset"]
    assert Figure().get_facecolor() == (1, 1, 1, 1)
