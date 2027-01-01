"""Tests of the posters. They draw real plots, so they need scikit-learn, but no GPU or network."""

from __future__ import annotations

import pytest

pytest.importorskip("sklearn")
pytest.importorskip("vega_datasets")

import re
from pathlib import Path

from matplotlib.figure import Figure
from PIL import Image

from ..pictures import posters, real_data
from ..pictures.poster_types import Comparison, Topic

TOPICS = {name: p for name, p in posters.POSTERS.items() if isinstance(p, Topic)}
COMPARISONS = {name: p for name, p in posters.POSTERS.items() if isinstance(p, Comparison)}


# The posters whose numbers are tested below. ``python -m studio draw`` checks that all 50 fit.
TESTED = (
    "lda-qda", "nearest-neighbors", "decision-trees", "logistic-regression", "gaussian-processes",
    "nine-regressors", "nine-tree-depths",
)  # fmt: skip


@pytest.fixture(scope="module")
def drawn(tmp_path_factory):
    """Draw some posters once. A text that does not fit would raise here."""
    out = tmp_path_factory.mktemp("posters")
    return out, {name: posters.draw(name, out / f"{name}.png") for name in TESTED}


def test_every_poster_is_a_tall_picture(drawn):
    out, facts = drawn
    for name in facts:
        with Image.open(out / f"{name}.png") as picture:
            assert picture.size == (2160, 2700)


def test_there_are_50_posters_and_150_plots():
    assert (len(posters.POSTERS), sum(len(t.plots) for t in TOPICS.values())) == (50, 150)


def test_every_poster_has_one_real_case_and_a_source():
    for poster in posters.POSTERS.values():
        assert poster.case.startswith("Real case:") and poster.case.endswith("?")
        assert poster.data and poster.page.endswith(".html")
    assert all(len(t.plots) in (3, 4) for t in TOPICS.values())
    assert all(len(c.plots) == 9 for c in COMPARISONS.values())


def test_every_page_is_an_example_of_scikit_learn():
    """The list has the files of the folder ``examples`` of scikit-learn 1.10."""
    known = (Path(__file__).with_name("examples-1.10.txt")).read_text().split()
    for poster in posters.POSTERS.values():
        name = poster.page.removeprefix("auto_examples/").removesuffix(".html")
        assert f"{name}.py" in known or poster.page == "modules/naive_bayes.html"


def test_the_typed_numbers_are_the_numbers_of_the_data():
    from sklearn import datasets as d

    barley = real_data._table("barley")
    counts = {
        "breast tumors": {len(d.load_breast_cancer().data)},
        "wines": {len(d.load_wine().data)},
        "digits": {len(d.load_digits().data), 600},  # 600: the first ones, and the words say it
        "patients": {len(d.load_diabetes().data)},
        "cars": {406, len(real_data.cars(complete=False)[0]), len(real_data.cars()[0])},
        "days in Seattle": {len(real_data._table("seattle_weather"))},
        "airports": {len(real_data.airports())},
        "men": {len(d.load_linnerud().data)},
        "harvests": {len(barley)},
        "monthly prices": {len(real_data._table("stocks"))},
    }
    for poster in posters.POSTERS.values():
        if found := re.match(r"(?:the first )?(\d+) ", poster.data):
            right = next(n for words, n in counts.items() if words in poster.data)
            assert int(found[1]) in right, poster.data
    target = d.load_diabetes().target
    assert (target.min(), target.max()) == (25, 346)
    assert "written by 13 people" in TOPICS["nearest-neighbors"].data
    assert "by different 13" in d.load_digits().DESCR or "different 13" in d.load_digits().DESCR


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
    for name in ("a.png", "b.png"):
        posters.plot_file(TOPICS["nearest-neighbors"], 0, tmp_path / name)
    assert (tmp_path / "a.png").read_bytes() == (tmp_path / "b.png").read_bytes()
    with Image.open(tmp_path / "a.png") as picture:
        assert picture.size == (1600, 1200)


def test_a_plot_does_not_change_the_style_of_others(drawn):
    import matplotlib

    assert matplotlib.rcParams["mathtext.fontset"] == matplotlib.rcParamsDefault["mathtext.fontset"]
    assert Figure().get_facecolor() == (1, 1, 1, 1)
