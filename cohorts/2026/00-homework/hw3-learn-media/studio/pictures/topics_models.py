"""Thirteen posters about stronger models, and about checking a model before you trust it.

See Also
--------
poster_types.py : What a topic is.
real_data.py : The data.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Any

import numpy as np

from . import real_data as real
from .poster_types import Plot, Topic, percent
from .topic_plots import (
    TUMORS,
    _bars,
    _cells,
    _folds,
    _points,
    _scaled,
    _score,
    _tumors,
    _two_values,
    _wines,
    tumor_map,
)
from .topics import DIGITS, WINES
from .topics import TUMORS as TUMOR_DATA
from .topics_groups import PALE, _pictures
from .true_plots import BLUE, GREEN, GREY, ORANGE, Facts

type Draw = Callable[[Any], Facts]


def _strata() -> Any:
    from sklearn.model_selection import StratifiedKFold

    return StratifiedKFold(5, shuffle=True, random_state=0)


def _blues(ax: Any, table: np.ndarray, form: str, size: float, low: float | None = None) -> None:
    """Draw a table as blue cells with numbers."""
    from matplotlib.colors import LinearSegmentedColormap

    blues = LinearSegmentedColormap.from_list("blues", ["#ffffff", BLUE])
    low = float(table.min()) if low is None else low
    ax.imshow(table, cmap=blues, aspect="auto", vmin=low, vmax=table.max())
    for (row, column), n in np.ndenumerate(table):
        dark = n > (low + table.max()) / 2
        ax.text(column, row, form.format(n), ha="center", va="center", fontsize=size,
                color="white" if dark else "black")  # fmt: skip
    ax.tick_params(length=0)


# Feature selection


@lru_cache
def _by_count() -> tuple[np.ndarray, np.ndarray]:
    from sklearn.feature_selection import SelectKBest, f_classif
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    x, y, _ = _tumors()
    counts = np.array([1, 2, 3, 4, 5, 7, 10, 14, 18, 22, 26, 30])
    score = [
        _score(
            make_pipeline(StandardScaler(), SelectKBest(f_classif, k=int(k)), LogisticRegression()),
            x,
            y,
        )
        for k in counts
    ]
    return counts, np.array(score)


def tumor_scores(ax: Any) -> Facts:
    """Score all 30 values and four columns of pure chance."""
    from sklearn.feature_selection import f_classif

    x, y, names = _tumors()
    chance = np.random.default_rng(0).normal(size=(len(x), 4))
    score = f_classif(np.c_[x, chance], y)[0]
    order = np.argsort(score)[::-1]
    colors = [ORANGE if i >= x.shape[1] else BLUE for i in order]
    ax.bar(range(len(score)), score[order], 0.7, color=colors)
    ax.bar([0], [0], color=BLUE, label="a value of the tumor")
    ax.bar([0], [0], color=ORANGE, label="a column of pure chance")
    ax.set(
        yscale="log", ylabel="score", xlabel="30 values and 4 columns of chance, sorted", xticks=[]
    )
    ax.legend(loc="upper right")
    beaten = int((score[: x.shape[1]] < score[x.shape[1] :].max()).sum())
    return {"first": names[order[0]], "beaten": beaten, "score": float(score[order[0]])}


def count_scores(ax: Any) -> Facts:
    """Keep more and more of the best values."""
    counts, score = _by_count()
    ax.plot(counts, 100 * score, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="values kept", ylabel="right (%)")
    return {"one": float(score[0]), "all": float(score[-1]), "ten": float(score[counts == 10][0])}


def best_tumor_values(ax: Any) -> Facts:
    """Name the four best values."""
    from sklearn.feature_selection import f_classif

    x, y, names = _tumors()
    score = f_classif(x, y)[0]
    top = np.argsort(score)[::-1][:4]
    _bars(ax, [names[i] for i in top], score[top], "{:.0f}")
    return {}


def tumor_links(ax: Any) -> Facts:
    """Show that many values say nearly the same."""
    x, _, _ = _tumors()
    links = np.abs(np.corrcoef(x.T))
    from matplotlib.colors import LinearSegmentedColormap

    ax.imshow(links, cmap=LinearSegmentedColormap.from_list("b", ["#ffffff", BLUE]), vmin=0, vmax=1)
    ax.axis("off")
    pairs = links[np.triu_indices(len(links), 1)]
    return {"twins": int((pairs > 0.9).sum())}


# Random forest


def _forest(trees: int = 200) -> Any:
    from sklearn.ensemble import RandomForestClassifier

    return RandomForestClassifier(trees, random_state=0)


def forest_map(ax: Any) -> Facts:
    """Color the plane by the share of the trees."""
    x, y = _two_values()
    a, b, cells = _cells(x)
    share = _forest().fit(x, y).predict_proba(cells)[:, 1].reshape(a.shape)
    from matplotlib.colors import LinearSegmentedColormap

    colors = LinearSegmentedColormap.from_list("vote", ["#9cc8e6", "#ffffff", "#f2b38f"])
    shade = ax.pcolormesh(a, b, 100 * share, cmap=colors, rasterized=True)
    ax.figure.colorbar(shade, ax=ax, label="trees for malignant (%)", ticks=[0, 50, 100])
    _points(ax, x, y, TUMORS)
    ax.set(xlabel="worst radius", ylabel="worst concave points")
    ax.legend(loc="lower right")
    return {"score": _score(_forest(), x, y)}


def tumors_by_trees(ax: Any) -> Facts:
    """Add more trees, with all 30 values."""
    from sklearn.model_selection import cross_val_predict

    x, y, _ = _tumors()
    counts = [1, 3, 10, 30, 100, 200]
    score = [float((cross_val_predict(_forest(n), x, y, cv=_strata()) == y).mean()) for n in counts]
    ax.plot(counts, [100 * s for s in score], "o-", color=BLUE, lw=2, ms=5)
    ax.set(xscale="log", xlabel="trees", ylabel="right (%)")
    ax.set_xticks([1, 10, 100], ["1", "10", "100"])
    return {"one": score[0], "many": score[-1]}


def forest_values(ax: Any) -> Facts:
    """Show what the forest looks at."""
    x, y, names = _tumors()
    weight = _forest().fit(x, y).feature_importances_
    top = np.argsort(weight)[::-1][:4]
    _bars(ax, [names[i] for i in top], weight[top])
    return {"used": int((weight > 0).sum())}


def one_tree(ax: Any) -> Facts:
    """Map one full tree."""
    from sklearn.tree import DecisionTreeClassifier

    return tumor_map(lambda: DecisionTreeClassifier(random_state=0))(ax)


# Gradient boosting


@lru_cache
def _boost_errors() -> tuple[np.ndarray, np.ndarray]:
    """Return the error for known and for new cars after each tree."""
    from sklearn.ensemble import GradientBoostingRegressor

    x, y, _ = real.cars()
    known, new = [], []
    for learn, test in _folds().split(x):
        model = GradientBoostingRegressor(n_estimators=400, learning_rate=0.1, random_state=0)
        model.fit(x[learn], y[learn])
        for rows, out in ((learn, known), (test, new)):
            out.append([((g - y[rows]) ** 2).mean() for g in model.staged_predict(x[rows])])
    return np.sqrt(np.mean(known, 0)), np.sqrt(np.mean(new, 0))


def boost_errors(ax: Any) -> Facts:
    """Compare known and new cars while trees are added."""
    known, new = _boost_errors()
    trees = np.arange(1, len(new) + 1)
    ax.plot(trees, known, color=GREY, lw=2, label="known cars")
    ax.plot(trees, new, color=BLUE, lw=2, label="new cars")
    best = int(new.argmin())
    ax.axvline(trees[best], color=GREY, ls="--", lw=1)
    ax.set(xlabel="number of trees", ylabel="typical error (mpg)", ylim=(0, None))
    ax.legend(loc="upper right")
    return {"best": int(trees[best]), "error": float(new[best]), "first": float(new[0]),
            "known_end": float(known[-1]), "new_end": float(new[-1])}  # fmt: skip


def boosted(trees: int) -> Draw:
    """Draw the model after this many trees, from the weight alone."""

    def draw(ax: Any) -> Facts:
        from sklearn.ensemble import GradientBoostingRegressor

        x, y, _ = real.cars(complete=False)
        x = x[:, [real.CAR_VALUES.index("weight")]] / 1000
        model = GradientBoostingRegressor(n_estimators=trees, max_depth=2, random_state=0).fit(x, y)
        line = np.linspace(x.min(), x.max(), 500)[:, None]
        ax.scatter(x, y, s=5, c=BLUE, alpha=0.4, lw=0)
        ax.plot(line, model.predict(line), color="black", lw=2)
        ax.set(xlabel="weight (tonnes)", ylabel="mpg")
        return {"trees": trees}

    return draw


# Neural network


@lru_cache
def _network(units: int) -> tuple[Any, float]:
    """Return a network with this many hidden units, and its score for new digits."""
    from sklearn.model_selection import train_test_split
    from sklearn.neural_network import MLPClassifier

    x, y = real.digits()
    learn, test, learn_y, test_y = train_test_split(
        x / 16, y, test_size=0.3, random_state=0, stratify=y
    )
    model = MLPClassifier((units,), max_iter=150, learning_rate_init=0.005, tol=0, n_iter_no_change=999,
                          random_state=0)  # fmt: skip
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # it says that 150 rounds may be too few; the plot shows it
        model.fit(learn, learn_y)
    return model, float(model.score(test, test_y))


def unit_pictures(ax: Any) -> Facts:
    """Show what 16 hidden units look for."""
    model, score = _network(32)
    weights = model.coefs_[0].T
    top = np.argsort(np.linalg.norm(weights, axis=1))[::-1][:16]
    big = np.abs(weights[top]).max()
    rows = [list(weights[top[:8]]), list(weights[top[8:]])]
    _pictures(ax, rows, [""] * 8, cmap="RdBu_r")
    for image in ax.images:
        image.set_clim(-big, big)
    count = sum(w.size for w in model.coefs_) + sum(b.size for b in model.intercepts_)
    return {"score": score, "weights": int(count), "units": 32}


def network_loss(ax: Any) -> Facts:
    """Draw the error while it learns."""
    model, _ = _network(32)
    ax.plot(np.arange(1, len(model.loss_curve_) + 1), model.loss_curve_, color=BLUE, lw=2)
    ax.set(xlabel="rounds", ylabel="loss", yscale="log")
    return {"rounds": len(model.loss_curve_)}


def network_size(ax: Any) -> Facts:
    """Compare networks of different size."""
    sizes = [2, 4, 8, 16, 32, 64]
    score = [_network(n)[1] for n in sizes]
    ax.plot(sizes, [100 * s for s in score], "o-", color=BLUE, lw=2, ms=5)
    ax.set(xscale="log", xlabel="hidden units", ylabel="right (%)")
    ax.set_xticks(sizes, [str(n) for n in sizes])
    ax.minorticks_off()
    return {"two": score[0], "last": score[-1]}


def network_doubt(ax: Any) -> Facts:
    """Show the new digits about which it is least sure."""
    from sklearn.model_selection import train_test_split

    x, y = real.digits()
    _, test, _, truth = train_test_split(x / 16, y, test_size=0.3, random_state=0, stratify=y)
    chance = _network(32)[0].predict_proba(test)
    low = np.argsort(chance.max(1))[:6]
    names = [f"{truth[i]}, says {chance[i].argmax()}" for i in low]
    _pictures(ax, [[test[i] for i in low[:3]], [test[i] for i in low[3:]]], [""] * 3)
    for place, name in enumerate(names):
        ax.text(place % 3 * 9 + 4, 8.2 - place // 3 * 11, name, ha="center", fontsize=8.5)
    for place, image in enumerate(ax.images):
        left, bottom = place % 3 * 9, -(place // 3) * 11
        image.set_extent((left, left + 8, bottom, bottom + 8))
    ax.set(ylim=(-11.5, 10.5))
    return {"wrong": int((chance[low].argmax(1) != truth[low]).sum())}


# Grid search

COSTS, GAMMAS = (
    np.array([0.01, 0.1, 1, 10, 100]),
    np.array([1e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 1e-1]),
)


@lru_cache
def _grid() -> tuple[np.ndarray, np.ndarray]:
    """Return the score for known and for new digits, for each pair of settings."""
    from sklearn.model_selection import GridSearchCV, StratifiedKFold
    from sklearn.svm import SVC

    x, y = real.digits()
    folds = StratifiedKFold(3, shuffle=True, random_state=0)
    search = GridSearchCV(SVC(), {"C": COSTS, "gamma": GAMMAS}, cv=folds, return_train_score=True)
    found = search.fit(x[:600], y[:600]).cv_results_
    shape = (len(COSTS), len(GAMMAS))
    return found["mean_train_score"].reshape(shape), found["mean_test_score"].reshape(shape)


def grid_map(ax: Any) -> Facts:
    """Show the score of each pair."""
    new = _grid()[1]
    _blues(ax, 100 * new, "{:.0f}", 11, low=0)
    ax.set_xticks(range(len(GAMMAS)), [f"{g:g}" for g in GAMMAS])
    ax.set_yticks(range(len(COSTS)), [f"{c:g}" for c in COSTS])
    ax.set(xlabel="gamma", ylabel="C")
    row, column = np.unravel_index(new.argmax(), new.shape)
    from matplotlib.patches import Rectangle

    ax.add_patch(Rectangle((column - 0.5, row - 0.5), 1, 1, fill=False, ec=ORANGE, lw=3))
    return {"pairs": new.size, "score": float(new.max()), "C": float(COSTS[row]),
            "gamma": float(GAMMAS[column]), "worst": float(new.min())}  # fmt: skip


def gamma_curve(ax: Any) -> Facts:
    """Follow one row of the table."""
    known, new = (100 * part[list(COSTS).index(10)] for part in _grid())
    ax.plot(GAMMAS, known, color=GREY, lw=2, label="known digits")
    ax.plot(GAMMAS, new, color=BLUE, lw=2, label="new digits")
    ax.set(xscale="log", xlabel="gamma", ylabel="right (%)", ylim=(0, 105))
    ax.legend(loc="lower left")
    return {"gap": float(known[-1] - new[-1])}


def cost_curve(ax: Any) -> Facts:
    """Follow one column of the table."""
    known, new = (100 * part[:, list(GAMMAS).index(1e-3)] for part in _grid())
    ax.plot(COSTS, known, color=GREY, lw=2, label="known digits")
    ax.plot(COSTS, new, color=BLUE, lw=2, label="new digits")
    ax.set(xscale="log", xlabel="C", ylabel="right (%)", ylim=(0, 105))
    ax.legend(loc="lower right")
    return {}


def few_tries(ax: Any) -> Facts:
    """Compute the best score to expect after a few random tries."""
    score = np.sort(_grid()[1].ravel())
    size = len(score)
    tries = np.arange(1, size + 1)
    from scipy.special import comb

    # The chance that the best of k tries is the i-th pair: choose the other k - 1 below it.
    ranks = np.arange(size)
    mean = [float((score * comb(ranks, k - 1)).sum() / comb(size, k)) for k in tries]
    ax.plot(tries, 100 * np.array(mean), color=BLUE, lw=2)
    ax.axhline(100 * score[-1], color=GREY, ls="--", lw=1)
    ax.set(xlabel="random pairs tried", ylabel="best so far (%)")
    return {"ten": mean[9]}


# Scaling


def _wine_models() -> dict[str, Any]:
    from sklearn.linear_model import LogisticRegression
    from sklearn.naive_bayes import GaussianNB
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.neural_network import MLPClassifier
    from sklearn.svm import SVC
    from sklearn.tree import DecisionTreeClassifier

    return {
        "neighbors": KNeighborsClassifier(5), "SVM": SVC(),
        "neural net": MLPClassifier((20,), max_iter=600, random_state=0),
        "logistic": LogisticRegression(max_iter=10_000),
        "naive Bayes": GaussianNB(), "tree": DecisionTreeClassifier(random_state=0),
    }  # fmt: skip


@lru_cache
def _scaling_scores() -> tuple[np.ndarray, np.ndarray]:
    x, y = _wines()
    models = _wine_models().values()
    return np.array([_score(m, x, y) for m in models]), np.array(
        [_score(_scaled(m), x, y) for m in models]
    )


def scaling_models(ax: Any) -> Facts:
    """Compare six models with and without scaling."""
    raw, scaled = _scaling_scores()
    names = list(_wine_models())
    for shift, score, color, name in ((-0.19, raw, PALE, "raw"), (0.19, scaled, BLUE, "scaled")):
        ax.bar(np.arange(6) + shift, 100 * score, 0.34, color=color, label=name)
        for place, n in enumerate(score):
            ax.text(place + shift, 100 * n + 1, f"{n:.0%}", ha="center", fontsize=10)
    ax.set_xticks(range(6), names)
    ax.set(ylabel="right (%)", ylim=(0, 125), yticks=[0, 50, 100])
    ax.legend(loc="upper center", ncols=2)
    return {
        "raw": float(raw[0]),
        "scaled": float(scaled[0]),
        "tree_change": float(abs(raw[-1] - scaled[-1])),
    }


def wine_cloud(scaled: bool) -> Draw:
    """Draw two values of the wines with equal units on both axes."""

    def draw(ax: Any) -> Facts:
        from .topic_plots import GROWERS

        x, y = _wines("proline", "flavanoids")
        if scaled:
            x = (x - x.mean(0)) / x.std(0)
        _points(ax, x, y, GROWERS)
        for dots in ax.collections:
            dots.set_sizes([8])
        ax.set(xlabel="proline", ylabel="flavanoids")
        ax.set_aspect("equal", adjustable="datalim")
        return {"ratio": float(np.ptp(x[:, 0]) / np.ptp(x[:, 1]))}

    return draw


def wine_ranges(ax: Any) -> Facts:
    """Compare how far the 13 values spread."""
    spread = np.sort(_wines()[0].std(0))[::-1]
    ax.bar(range(len(spread)), spread, 0.7, color=[ORANGE] + [PALE] * (len(spread) - 1))
    ax.set(yscale="log", xlabel="the 13 values of a wine", ylabel="spread", xticks=[])
    return {"times": float(spread[0] / spread[-1])}


# Time series


@lru_cache
def _tomorrow() -> dict[str, np.ndarray]:
    """Guess the warmest temperature of tomorrow for the last year, from the first three years."""
    from sklearn.linear_model import RidgeCV

    days = real.weather()
    high, low, rain, wind, date = (days[k] for k in ("high", "low", "rain", "wind", "date"))
    year = (date - date.astype("datetime64[Y]")).astype(int) / 365.25 * 2 * np.pi
    rows = np.arange(6, len(high) - 1)  # today; tomorrow is the next row
    x = np.c_[
        high[rows], high[rows - 1], high[rows - 2], high[rows - 6], low[rows], rain[rows], wind[rows],
        np.sin(year[rows + 1]), np.cos(year[rows + 1]),
    ]  # fmt: skip
    y = high[rows + 1]
    test = date[rows + 1] >= np.datetime64("2015-01-01")
    season = x[:, -2:]
    alphas = np.logspace(-2, 3, 11)
    return {
        "date": date[rows + 1][test], "real": y[test],
        "same as today": high[rows][test],
        "season only": _scaled(RidgeCV(alphas)).fit(season[~test], y[~test]).predict(season[test]),
        "model": _scaled(RidgeCV(alphas)).fit(x[~test], y[~test]).predict(x[test]),
    }  # fmt: skip


def forecast(ax: Any) -> Facts:
    """Draw the truth and the guess for the last 120 days."""
    found = _tomorrow()
    last = slice(-120, None)
    ax.plot(found["date"][last], found["real"][last], color=PALE, lw=2.5, label="real")
    ax.plot(
        found["date"][last],
        found["model"][last],
        color=BLUE,
        lw=1.8,
        label="guess from the day before",
    )
    import matplotlib.dates as mdates

    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%B %Y"))
    ax.set(ylabel="warmest temperature (°C)")
    ax.legend(loc="upper right")
    return {
        "error": float(np.abs(found["model"] - found["real"]).mean()),
        "days": len(found["real"]),
    }


def time_folds(ax: Any) -> Facts:
    """Show that the test always lies after the known days."""
    from sklearn.model_selection import TimeSeriesSplit

    folds = list(TimeSeriesSplit(5).split(np.arange(1461)))
    for row, (learn, test) in enumerate(folds):
        ax.barh(-row, len(learn), 0.6, left=learn[0], color=PALE)
        ax.barh(-row, len(test), 0.6, left=test[0], color=BLUE)
    ax.set(xlabel="day", yticks=[])
    ax.spines["left"].set_visible(False)
    return {"ordered": bool(all(learn.max() < test.min() for learn, test in folds))}


def forecast_errors(ax: Any) -> Facts:
    """Compare with two simple guesses."""
    found = _tomorrow()
    names = ["season only", "same as today", "model"]
    error = np.array([np.abs(found[n] - found["real"]).mean() for n in names])
    _bars(ax, names, error, "{:.2f} °C")
    return dict(zip(names, error.tolist(), strict=True))


def memory(ax: Any) -> Facts:
    """Show how long a warm day helps to guess, without the season."""
    days = real.weather()
    high = days["high"]
    month = days["date"].astype("datetime64[M]").astype(int) % 12
    left = high - np.array([high[month == m].mean() for m in range(12)])[month]
    lags = np.arange(1, 15)
    link = [float(np.corrcoef(left[:-n], left[n:])[0, 1]) for n in lags]
    ax.bar(lags, link, 0.7, color=BLUE)
    ax.set(xlabel="days later", ylabel="link", ylim=(0, 1))
    return {"one": link[0], "seven": link[6]}


# Explain a model


@lru_cache
def _car_forest() -> tuple[Any, np.ndarray, np.ndarray]:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.model_selection import train_test_split

    x, y, _ = real.cars()
    learn, test, learn_y, test_y = train_test_split(x, y, test_size=0.3, random_state=0)
    return RandomForestRegressor(200, random_state=0).fit(learn, learn_y), test, test_y


def shuffled(ax: Any) -> Facts:
    """Mix up one value at a time and see how much worse the guesses become."""
    from sklearn.inspection import permutation_importance

    model, x, y = _car_forest()
    found = permutation_importance(model, x, y, n_repeats=15, random_state=0)
    order = np.argsort(found.importances_mean)
    for place, i in enumerate(order):
        ax.barh(place, found.importances_mean[i], 0.55, color=BLUE)
        ax.plot(found.importances[i], [place] * 15, "o", ms=3, color="black", alpha=0.4)
    ax.set_yticks(range(len(order)), [real.CAR_VALUES[i] for i in order])
    ax.set(xlabel="loss of R² if this value is mixed up (dots: 15 tries)")
    return {"first": real.CAR_VALUES[order[-1]], "loss": float(found.importances_mean[order[-1]]),
            "score": float(model.score(x, y))}  # fmt: skip


def dependence(value: str, each: bool = False) -> Draw:
    """Change only this value for all cars and draw the mean guess."""

    def draw(ax: Any) -> Facts:
        from sklearn.inspection import partial_dependence

        model, x, _ = _car_forest()
        found = partial_dependence(
            model, x, [real.CAR_VALUES.index(value)], kind="both", grid_resolution=40
        )
        places, lines = found["grid_values"][0], found["individual"][0]
        if each:
            ax.plot(places, lines[::3].T, color=PALE, lw=0.6)
        ax.plot(places, found["average"][0], color=BLUE, lw=2.5)
        ax.set(
            xlabel={"weight": "weight (kg)", "year": "year"}.get(value, value), ylabel="guess (mpg)"
        )
        if value == "year":
            ax.set_xticks([1972, 1976, 1980])
        mean = found["average"][0]
        return {"change": float(mean[-1] - mean[0])}

    return draw


# Missing values


@lru_cache
def _hidden() -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Hide 20 % of the known horsepower values, and let four methods guess them."""
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # needed before scikit-learn 1.10, and a warning since then
        from sklearn.experimental import enable_iterative_imputer  # noqa: F401
    from sklearn.impute import IterativeImputer, KNNImputer, SimpleImputer

    x = real.cars()[0].copy()
    column = real.CAR_VALUES.index("horsepower")
    rows = np.random.default_rng(0).choice(len(x), len(x) // 5, replace=False)
    truth = x[rows, column].copy()
    x[rows, column] = np.nan
    methods = {
        "mean": SimpleImputer(), "median": SimpleImputer(strategy="median"),
        "5 similar cars": _scaled(KNNImputer(n_neighbors=5)),
        "a model of the others": _scaled(IterativeImputer(random_state=0)),
    }  # fmt: skip
    size, middle = np.nanstd(x[:, column]), np.nanmean(x[:, column])
    guess = {}
    for name, method in methods.items():
        filled = method.fit_transform(x)[rows, column]
        guess[name] = filled if "m" == name[0] else filled * size + middle
    return truth, guess


def hidden_values(ax: Any) -> Facts:
    """Compare guesses with the truth that was hidden."""
    truth, guess = _hidden()
    ax.plot([45, 230], [45, 230], color=GREY, ls="--", lw=1)
    ax.scatter(truth, guess["mean"], s=18, c=ORANGE, lw=0, label="the mean")
    ax.scatter(truth, guess["5 similar cars"], s=24, c=BLUE, lw=0, label="5 similar cars")
    ax.set(xlabel="real horsepower, hidden from the model", ylabel="guess")
    ax.legend(loc="upper left")
    return {"hidden": len(truth)}


def fill_errors(ax: Any) -> Facts:
    """Compare four methods."""
    truth, guess = _hidden()
    error = np.array([np.abs(g - truth).mean() for g in guess.values()])
    _bars(ax, list(guess), error, "{:.0f} hp")
    return dict(zip(guess, error.tolist(), strict=True))


def missing_cars(ax: Any) -> Facts:
    """Guess the six values that are really missing."""
    from sklearn.impute import KNNImputer

    x, _, names = real.cars(complete=False)
    column = real.CAR_VALUES.index("horsepower")
    rows = np.flatnonzero(np.isnan(x[:, column]))
    size, middle = np.nanstd(x[:, column]), np.nanmean(x[:, column])
    guess = _scaled(KNNImputer(n_neighbors=5)).fit_transform(x)[rows, column] * size + middle
    ax.barh(range(len(rows)), guess[::-1], 0.6, color=BLUE)
    for place, g in enumerate(guess[::-1]):
        ax.text(g + 2, place, f"{g:.0f}", va="center", fontsize=9.5)
    ax.set_yticks(range(len(rows)), [names[i] for i in rows[::-1]])
    ax.set(xlabel="guessed horsepower", xlim=(0, guess.max() * 1.15))
    return {"cars": len(rows)}


# Rare cases


@lru_cache
def _snow() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return the days, if it snowed, and the answers of a plain and of a balanced model."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_predict

    days = real.weather()
    x = np.c_[days["high"], days["low"], days["rain"], days["wind"]]
    y = (days["word"] == "snow").astype(int)
    plain, fair = (
        cross_val_predict(
            _scaled(LogisticRegression(class_weight=w)), x, y, cv=_strata(), method="predict_proba"
        )[:, 1]
        for w in (None, "balanced")
    )
    return x, y, plain, fair


def snow_days(ax: Any) -> Facts:
    """Show how few days have snow."""
    x, y, _, _ = _snow()
    ax.scatter(x[y == 0, 1], x[y == 0, 2], s=9, c=PALE, lw=0, label="no snow")
    ax.scatter(x[y == 1, 1], x[y == 1, 2], s=34, c=BLUE, lw=0, label="snow")
    ax.set(xlabel="coldest temperature of the day (°C)", ylabel="rain or snow (mm)")
    ax.legend(loc="upper right")
    return {"snow": int(y.sum()), "days": len(y), "never": float(1 - y.mean())}


def snow_scores(kind: str) -> Draw:
    """Compare three answers by the share that is right, or by the snow days that are found."""

    def draw(ax: Any) -> Facts:
        _, y, plain, fair = _snow()
        answers = {
            "always no": np.zeros(len(y)),
            "plain model": plain >= 0.5,
            "balanced model": fair >= 0.5,
        }
        if kind == "right":
            score = np.array([(a == y).mean() for a in answers.values()])
        else:
            score = np.array([(a[y == 1] == 1).mean() for a in answers.values()])
        _bars(ax, list(answers), 100 * score, "{:.0f}%")
        return dict(zip(answers, score.tolist(), strict=True))

    return draw


def snow_alarms(ax: Any) -> Facts:
    """Draw precision against recall for the balanced model."""
    from sklearn.metrics import average_precision_score, precision_recall_curve

    _, y, _, fair = _snow()
    precision, recall, _ = precision_recall_curve(y, fair)
    ax.plot(100 * recall, 100 * precision, color=BLUE, lw=2)
    ax.axhline(100 * y.mean(), color=GREY, ls="--", lw=1)
    ax.set(xlabel="snow days found (%)", ylabel="alarms that are right (%)", ylim=(0, 105))
    return {"average": float(average_precision_score(y, fair)), "alarms": int((fair >= 0.5).sum())}


# Cross-validation


def _field_model() -> Any:
    from sklearn.linear_model import Ridge

    return Ridge(1.0)


def fold_picture(ax: Any) -> Facts:
    """Draw the five rounds and the score of each."""
    x, y = real.fields()
    scores = []
    for row, (learn, test) in enumerate(_folds(shuffled=False).split(x)):
        score = float(_field_model().fit(x[learn], y[learn]).score(x[test], y[test]))
        ax.barh(-row, len(x), 0.62, color="#dfe3ea")
        ax.barh(-row, len(test), 0.62, left=test[0], color=BLUE)
        ax.text(len(x) + 2, -row, f"R² = {score:.2f}".replace("-", "−"), va="center", fontsize=13)
        ax.text(-2, -row, f"round {row + 1}", va="center", ha="right", fontsize=12)
        scores.append(score)
    ax.text(len(x) / 2, 0.55, "blue: tested now, grey: learned from", ha="center", fontsize=11)
    ax.set(xlim=(-15, len(x) + 20), ylim=(-4.5, 1))
    ax.axis("off")
    return {
        "scores": scores,
        "mean": float(np.mean(scores)),
        "low": min(scores),
        "high": max(scores),
    }


def lucky_splits(ax: Any) -> Facts:
    """Show how much one split can lie."""
    from sklearn.model_selection import ShuffleSplit, cross_val_score

    x, y = real.fields()
    scores = cross_val_score(
        _field_model(), x, y, cv=ShuffleSplit(200, test_size=0.2, random_state=0)
    )
    ax.hist(scores, 20, color=BLUE)
    ax.set(xlabel="R² for new harvests", ylabel="splits")
    return {"low": float(scores.min()), "high": float(scores.max())}


def more_folds(ax: Any) -> Facts:
    """Compare different numbers of folds, each with 20 random orders."""
    from sklearn.model_selection import KFold, cross_val_score

    x, y = real.fields()
    counts = [2, 3, 5, 10, 20]
    error = [
        np.mean([
            -cross_val_score(_field_model(), x, y, cv=KFold(n, shuffle=True, random_state=s),
                             scoring="neg_mean_absolute_error").mean()
            for s in range(20)
        ])
        for n in counts
    ]  # fmt: skip
    ax.plot(counts, error, "o-", color=BLUE, lw=2, ms=5)
    ax.set(xlabel="number of folds", ylabel="mean error (bushels)", xticks=counts)
    return {"two": float(error[0]), "ten": float(error[3])}


def known_or_new(ax: Any) -> Facts:
    """Compare the score for known and for new harvests."""
    from sklearn.neighbors import KNeighborsRegressor
    from sklearn.tree import DecisionTreeRegressor

    x, y = real.fields()
    models = {"ridge": _field_model(), "tree": DecisionTreeRegressor(random_state=0),
              "5 neighbors": KNeighborsRegressor(5)}  # fmt: skip
    known = [float(m.fit(x, y).score(x, y)) for m in models.values()]
    new = [_score(m, x, y) for m in models.values()]
    ax.bar(np.arange(3) - 0.19, known, 0.34, color=PALE, label="known")
    ax.bar(np.arange(3) + 0.19, new, 0.34, color=BLUE, label="new")
    ax.set_xticks(range(3), list(models))
    ax.set(ylabel="R²", ylim=(0, 1.3), yticks=[0, 0.5, 1])
    ax.legend(loc="upper center", ncols=2)
    return {"tree_known": known[1], "tree_new": new[1]}


# Confusion matrix


@lru_cache
def _digit_guess() -> tuple[np.ndarray, np.ndarray]:
    from sklearn.model_selection import cross_val_predict
    from sklearn.naive_bayes import GaussianNB

    x, y = real.digits()
    return y, cross_val_predict(GaussianNB(var_smoothing=1e-3), x, y, cv=_strata())


def digit_table(ax: Any) -> Facts:
    """Count each pair of a real digit and an answer."""
    from sklearn.metrics import confusion_matrix

    y, guess = _digit_guess()
    table = confusion_matrix(y, guess)
    _blues(ax, table, "{}", 10)
    ax.set_xticks(range(10))
    ax.set_yticks(range(10))
    ax.set(xlabel="answer of the model", ylabel="real digit")
    wrong = table - np.diag(np.diag(table))
    real_digit, answer = np.unravel_index(wrong.argmax(), wrong.shape)
    return {"score": float((y == guess).mean()), "real": int(real_digit), "answer": int(answer),
            "times": int(wrong.max())}  # fmt: skip


def digit_measures(kind: str) -> Draw:
    """Draw precision or recall for each digit."""

    def draw(ax: Any) -> Facts:
        from sklearn.metrics import precision_score, recall_score

        y, guess = _digit_guess()
        score = (precision_score if kind == "precision" else recall_score)(y, guess, average=None)
        low = int(score.argmin())
        ax.bar(range(10), 100 * score, 0.7, color=[ORANGE if i == low else PALE for i in range(10)])
        ax.set(
            xlabel="answer" if kind == "precision" else "real digit",
            xticks=range(10),
            ylabel="%",
            ylim=(0, 105),
        )
        return {"lowest": low, "value": float(score[low])}

    return draw


def mixed_up(ax: Any) -> Facts:
    """Show examples of the most frequent mistake."""
    from sklearn.metrics import confusion_matrix

    y, guess = _digit_guess()
    table = confusion_matrix(y, guess)
    np.fill_diagonal(table, 0)
    a, b = np.unravel_index(table.argmax(), table.shape)
    found = np.flatnonzero((y == a) & (guess == b))[:6]
    x = real.digits()[0]
    _pictures(ax, [[x[i] for i in found[:3]], [x[i] for i in found[3:]]], [""] * 3)
    return {"real": int(a), "answer": int(b)}


# ROC and cost


@lru_cache
def _umbrella() -> tuple[np.ndarray, np.ndarray]:
    """Return if it rained on each day of 2015, and the chance that was given the day before.

    The model learns from 2012 to 2014 only.
    """
    from sklearn.linear_model import LogisticRegression

    x, y, date, _ = real.rain_tomorrow()
    season = 2 * np.pi * (date - date.astype("datetime64[Y]")).astype(int) / 365.25
    x = np.c_[x, x[:, 0] > 0, np.sin(season), np.cos(season)]
    past = date < np.datetime64("2015-01-01")
    model = _scaled(LogisticRegression(max_iter=1000)).fit(x[past], y[past])
    return y[~past].astype(int), model.predict_proba(x[~past])[:, 1]


def roc_points(ax: Any) -> Facts:
    """Mark three thresholds on the curve."""
    from sklearn.metrics import roc_auc_score, roc_curve

    y, chance = _umbrella()
    wrong, found, _ = roc_curve(y, chance)
    ax.plot(100 * wrong, 100 * found, color=BLUE, lw=2)
    ax.plot([0, 100], [0, 100], color=GREY, ls="--", lw=1)
    ax.text(70, 62, "a coin", color=GREY, fontsize=11)
    points = {}
    for t, color in ((0.7, GREEN), (0.5, ORANGE), (0.2, "black")):
        alarm, hit = ((chance >= t)[y == g].mean() for g in (0, 1))
        ax.scatter(100 * alarm, 100 * hit, s=70, c=color, zorder=4)
        ax.annotate(f"threshold {t}: finds {hit:.0%}", (100 * alarm, 100 * hit), xytext=(10, -14),
                    textcoords="offset points", fontsize=11)  # fmt: skip
        points[t] = (float(alarm), float(hit))
    ax.set(xlabel="dry days with an umbrella (%)", ylabel="rainy days found (%)")
    return {"area": float(roc_auc_score(y, chance)), "half": points[0.5][1], "low": points[0.2][1],
            "low_alarm": points[0.2][0], "days": len(y), "rainy": int(y.sum())}  # fmt: skip


def chance_groups(ax: Any) -> Facts:
    """Show the chances of both groups."""
    y, chance = _umbrella()
    bins = np.linspace(0, 1, 21)
    ax.hist(chance[y == 0], bins, color=ORANGE, alpha=0.6, label="it stayed dry")
    ax.hist(chance[y == 1], bins, color=BLUE, alpha=0.6, label="it rained")
    ax.set(xlabel="chance of rain that the model gave", ylabel="days")
    ax.legend(loc="upper right")
    return {}


def precision_recall(ax: Any) -> Facts:
    """Draw the second curve for the same model."""
    from sklearn.metrics import average_precision_score, precision_recall_curve

    y, chance = _umbrella()
    precision, recall, _ = precision_recall_curve(y, chance)
    ax.plot(100 * recall, 100 * precision, color=BLUE, lw=2)
    ax.axhline(100 * y.mean(), color=GREY, ls="--", lw=1)
    ax.set(xlabel="rainy days found (%)", ylabel="alarms right (%)", ylim=(0, 105))
    return {"average": float(average_precision_score(y, chance))}


WET = 3  # getting wet once is as bad as carrying the umbrella three times for nothing


def mistake_cost(ax: Any) -> Facts:
    """Find the cheapest threshold."""
    y, chance = _umbrella()
    line = np.linspace(0.01, 0.99, 99)
    cost = [WET * ((chance < t) & (y == 1)).sum() + ((chance >= t) & (y == 0)).sum() for t in line]
    best = int(np.argmin(cost))
    ax.plot(line, cost, color=BLUE, lw=2)
    ax.axvline(line[best], color=GREY, ls="--", lw=1)
    ax.set(xlabel="threshold", ylabel="cost", ylim=(0, None))
    return {"best": float(line[best])}


MODELS: dict[str, Topic] = {
    "feature-selection": Topic(
        "Feature Selection",
        "Keep the values that help and drop the rest.",
        "Real case: which measurements tell that a breast tumor is malignant?",
        ("F score", r"$F=\frac{\mathrm{spread\ between\ the\ groups}}{\mathrm{spread\ inside\ the\ groups}}$"),
        (Plot("Can a real value lose against pure chance?", tumor_scores),
         Plot("How many do we need?", count_scores, lambda f: f"10 values: {f['ten']:.0%}, all 30: {f['all']:.0%}"),
         Plot("The four best", best_tumor_values, "F score"),
         Plot("Many say the same", tumor_links, lambda f: f"{f['twins']} pairs with a link above 0.9")),
        lambda f: ((f"{f[1]['one']:.0%}", "right with the best value alone"),
                   (f"{f[1]['all']:.0%}", "right with all 30"),
                   (f"{f[0]['beaten']}", "real values are not better than chance")),
        ("Each value is scored on its own.",),
        ("Select inside the cross-validation, never before it.", "Fewer values: faster and easier to read."),
        ("Two twins both get a high score.", "A value can help only together with another."),
        TUMOR_DATA, "auto_examples/feature_selection/plot_feature_selection.html",
    ),
    "random-forest": Topic(
        "Random Forest",
        "Grow many different trees and let them vote.",
        "Real case: is this breast tumor benign or malignant?",
        ("Vote", r"$\hat{p}(x)=\frac{1}{B}\ \sum_{b=1}^{B}\hat{p}_b(x)$"),
        (Plot("200 trees vote", forest_map),
         Plot("One tree alone", one_tree, percent()),
         Plot("More trees are steadier", tumors_by_trees,
              lambda f: f"from {f['one']:.0%} to {f['many']:.0%}, all 30 values"),
         Plot("What the forest looks at", forest_values, lambda f: f"it uses {f['used']} of 30 values")),
        lambda f: ((f"{f[1]['score']:.0%}", "one tree, two values"),
                   (f"{f[0]['score']:.0%}", "200 trees, two values"),
                   (f"{f[2]['many']:.0%}", "200 trees, all 30 values")),
        ("The trees make different mistakes.",),
        ("A good first choice for tables.", "No scaling needed.", "More trees never hurt, they only cost time."),
        ("It cannot guess beyond the known range.", "Importance is shared between linked values."),
        TUMOR_DATA, "auto_examples/ensemble/plot_forest_iris.html",
    ),
    "gradient-boosting": Topic(
        "Gradient Boosting",
        "Each small tree repairs the mistakes of all trees before it.",
        "Real case: how far does this car go with one gallon?",
        ("Step", r"$F_m(x)=F_{m-1}(x)+\nu\,h_m(x)$"),
        (Plot("Error while trees are added, six values", boost_errors),
         Plot("After 1 tree", boosted(1), "only a hint"),
         Plot("After 20 trees", boosted(20), "the shape is there"),
         Plot("After 400 trees", boosted(400), "it starts to follow the noise")),
        lambda f: ((f"{f[0]['first']:.1f}", "error for new cars after 1 tree"),
                   (f"{f[0]['error']:.1f}", f"after {f[0]['best']} trees, the best"),
                   (f"{f[0]['known_end']:.1f}", "for known cars after 400 trees")),
        ("Many weak models make a strong one.",),
        ("Small steps, more trees.", "Stop early: n_iter_no_change.",
         "Many rows: HistGradientBoosting."),
        ("Too many trees learn the noise.", "It needs more tuning than a forest."),
        real.CARS, "auto_examples/ensemble/plot_gradient_boosting_regression.html",
    ),
    "neural-network": Topic(
        "Neural Network",
        "Many small units in layers. Each one learns to see a pattern.",
        "Real case: which digit did this person write?",
        ("Layer", r"$h=\max(0,\,W_1x+b_1)\qquad \hat{p}=\mathrm{softmax}(W_2h+b_2)$"),
        (Plot("What 16 of its 32 units look for", unit_pictures),
         Plot("It learns in rounds", network_loss, lambda f: f"{f['rounds']} rounds"),
         Plot("How many units?", network_size,
              lambda f: f"2 units: {f['two']:.0%}, 64 units: {f['last']:.0%}"),
         Plot("Where it is least sure", network_doubt, lambda f: f"{f['wrong']} of these 6 are wrong")),
        lambda f: ((f"{f[0]['score']:.1%}", "right for 540 new digits"),
                   (f"{f[0]['units']}", "hidden units"),
                   (f"{f[0]['weights']:,}", "numbers that it learned")),
        ("There are enough examples to learn from.",),
        ("Scale the inputs.", "Try early_stopping=True.", "Pictures and text: use a deep learning library."),
        ("Another start gives another network.", "Hard to explain."),
        DIGITS, "auto_examples/neural_networks/plot_mnist_filters.html",
    ),
    "grid-search": Topic(
        "Grid Search",
        "Try all pairs of settings and keep the one that is best for new data.",
        "Real case: which settings read handwritten digits best?",
        ("Goal", r"$(C,\gamma)^{*}=\mathrm{arg\,max}\ \ \mathrm{score}_{\mathrm{CV}}(C,\gamma)$"),
        (Plot("Right answers in percent for 35 pairs", grid_map),
         Plot("Gamma, with C = 10", gamma_curve, "too large: it learns by heart"),
         Plot("C, with gamma = 0.001", cost_curve, "too small: it learns nothing"),
         Plot("Random pairs work too", few_tries, lambda f: f"10 tries: {f['ten']:.0%} on average")),
        lambda f: ((f"{f[0]['score']:.1%}", "right with the best pair"),
                   (f"{f[0]['worst']:.0%}", "right with the worst pair"),
                   (f"{f[0]['C']:g} and {f[0]['gamma']:g}", "best C and gamma")),
        ("The best pair lies inside the grid.",),
        ("Steps of 10 first, then finer.", "Many settings: RandomizedSearchCV.",
         "Put the scaling into the search: Pipeline."),
        ("Best at the edge? Make the grid larger.", "Test the winner once with fresh data."),
        "the first 600 of 1797 handwritten digits", "auto_examples/model_selection/plot_grid_search_digits.html",
    ),
    "feature-scaling": Topic(
        "Feature Scaling",
        "Bring all values to the same size, so that no value is loud only because of its unit.",
        "Real case: which of three growers made this wine?",
        ("Standard", r"$z=\frac{x-\mathrm{mean}(x)}{\mathrm{std}(x)}$"),
        (Plot("Some models need it, some do not", scaling_models),
         Plot("Raw: only proline counts", wine_cloud(scaled=False), "both axes in the same unit"),
         Plot("Scaled: both count", wine_cloud(scaled=True), "both axes in the same unit"),
         Plot("13 very different values", wine_ranges, "orange: proline")),
        lambda f: ((f"{f[0]['raw']:.0%} to {f[0]['scaled']:.0%}", "right, nearest neighbors"),
                   (f"{f[3]['times']:,.0f} times", "largest against smallest spread"),
                   (f"{f[0]['tree_change'] * 100:.0f}", "points of change for the tree")),
        ("No value is more important from the start.",),
        ("Learn the scale from the known data only.", "Use a Pipeline, then it cannot go wrong.",
         "Wild values: RobustScaler."),
        ("Trees do not need it.", "Values with real meaning in their size can lose it."),
        WINES, "auto_examples/preprocessing/plot_scaling_importance.html",
    ),
    "time-series": Topic(
        "Forecasting with Time Series",
        "Turn the past into features, and test only on days that come later.",
        "Real case: how warm will it be tomorrow in Seattle?",
        ("Model", r"$\hat{y}_{t+1}=f(y_t,\,y_{t-1},\,\dots,\ \mathrm{season}_{t+1})$"),
        (Plot("The last 120 days of 2015", forecast),
         Plot("Never test on the past", time_folds, "grey: known days, blue: tested days"),
         Plot("Is it better than no model?", forecast_errors, "mean error in 2015"),
         Plot("A warm day echoes", memory, "link after the season is taken out")),
        lambda f: ((f"{f[0]['error']:.1f} °C", "mean error for tomorrow"),
                   (f"{f[2]['same as today']:.1f} °C", "error of saying: same as today"),
                   (f"{f[3]['one']:.2f}", "link to the next day, without season")),
        ("Tomorrow follows the same rules as before.",),
        ("Always compare with: the same as today.", "Show the season as sine and cosine.",
         "Test with TimeSeriesSplit."),
        ("Shuffled folds look into the future.", "Errors grow with each day further."),
        real.WEATHER, "auto_examples/applications/plot_cyclical_feature_engineering.html",
    ),
    "explain-a-model": Topic(
        "Explain a Model",
        "Change one value, keep the rest, and see what the model does.",
        "Real case: what decides how far a car goes with one gallon?",
        ("Importance", r"$i_j=s-\frac{1}{K}\ \sum_{k=1}^{K}s_{k,j}$"),
        (Plot("Mix up one value and see what breaks", shuffled),
         Plot("Weight", dependence("weight", each=True), "grey: single cars, blue: the mean"),
         Plot("Year", dependence("year", each=True), "grey: single cars, blue: the mean"),
         Plot("Horsepower", dependence("horsepower", each=True), "grey: single cars, blue: the mean")),
        lambda f: ((f[0]["first"], "the most important value"),
                   (f"{f[0]['loss']:.2f}", "R² lost without it"),
                   (f"{f[2]['change']:+.1f} mpg", "from the first to the last year")),
        ("The model is good. A bad model explains nothing.",),
        ("Use data that the model has not seen.", "Draw single cars, not only the mean."),
        ("Linked values hide each other.", "It explains the model, not the world."),
        real.CARS, "auto_examples/inspection/plot_partial_dependence.html",
    ),
    "missing-values": Topic(
        "Missing Values",
        "Do not throw the row away. Guess the hole from what you know.",
        "Real case: how many horsepower has a car if nobody wrote it down?",
        ("Neighbors", r"$\hat{x}_{ij}=\mathrm{mean}\ \{\,x_{kj}:\ k\in\mathrm{5\ most\ similar\ cars}\,\}$"),
        (Plot("We hide known values and compare the guess", hidden_values),
         Plot("Mean error of four methods", fill_errors, "less is better"),
         Plot("Six cars without a value", missing_cars, "guessed from 5 similar cars")),
        lambda f: ((f"{f[0]['hidden']}", "known values hidden for the test"),
                   (f"{f[1]['mean']:.0f} hp", "error of the mean"),
                   (f"{f[1]['5 similar cars']:.0f} hp", "error with 5 similar cars")),
        ("A hole has no secret reason.",),
        ("Test a method: hide values that you know.", "Mark the holes: add_indicator=True.",
         "HistGradientBoosting accepts holes."),
        ("A guess is not a measurement.", "Learn the guess from the known data only."),
        "406 cars from 1970 to 1982", "auto_examples/impute/plot_missing_values.html",
    ),
    "rare-cases": Topic(
        "Rare Cases",
        "If something is rare, a useless model can look excellent.",
        "Real case: did it snow on this day in Seattle?",
        ("Recall", r"$\mathrm{recall}=\frac{\mathrm{snow\ days\ found}}{\mathrm{all\ snow\ days}}$"),
        (Plot("Snow is rare", snow_days),
         Plot("Right answers", snow_scores("right"), "always no looks excellent"),
         Plot("Snow days found", snow_scores("found"), "always no finds nothing"),
         Plot("The price of finding more", snow_alarms, lambda f: f"balanced: {f['alarms']} alarms")),
        lambda f: ((f"{f[0]['snow']} of {f[0]['days']}", "days with snow"),
                   (f"{f[0]['never']:.0%}", "right if you always say no"),
                   (f"{f[2]['balanced model']:.0%}", "of the snow days found, balanced")),
        ("Missing a rare case is worse than a false alarm.",),
        ("Use class_weight='balanced'.", "Report precision and recall.",
         "Compare with DummyClassifier."),
        ("Accuracy hides the rare group.", "With few cases each number is shaky."),
        real.WEATHER, "auto_examples/model_selection/plot_precision_recall.html",
    ),
    "cross-validation": Topic(
        "Cross-Validation",
        "Test on each part of the data once, and learn from the rest.",
        "Real case: how well can we guess the harvest of a field?",
        ("Score", r"$\mathrm{CV}=\frac{1}{K}\ \sum_{k=1}^{K}\mathrm{score}(\mathrm{model}_{-k},\ \mathrm{fold}_k)$"),
        (Plot("Five rounds, and every harvest is tested once", fold_picture),
         Plot("One split can lie", lucky_splits, lambda f: f"200 splits: from {f['low']:.2f} to {f['high']:.2f}".replace("-", "−")),
         Plot("How many folds?", more_folds, "after 5 or 10 little changes"),
         Plot("Known is not new", known_or_new,
              lambda f: f"tree: {f['tree_known']:.2f} known, {f['tree_new']:.2f} new")),
        lambda f: ((f"{f[0]['mean']:.2f}", "R², mean of the five rounds"),
                   (f"{f[0]['low']:.2f}".replace("-", "−"), "R² in the worst round"),
                   (f"{f[0]['high']:.2f}", "R² in the best round")),
        ("The rows do not depend on each other.",),
        ("Groups of unequal size: StratifiedKFold.", "Same patient twice: GroupKFold.",
         "Days in order: TimeSeriesSplit."),
        ("Scaling outside of the folds leaks answers.", "Keep a last test for the end."),
        real.FIELDS, "auto_examples/model_selection/plot_cv_indices.html",
    ),
    "confusion-matrix": Topic(
        "Confusion Matrix",
        "One number hides the mistakes. This table shows them.",
        "Real case: which handwritten digits does the model mix up?",
        ("Measures", r"$\mathrm{precision}=\frac{TP}{TP+FP}\qquad\mathrm{recall}=\frac{TP}{TP+FN}$"),
        (Plot("Rows: the truth. Columns: the answer.", digit_table),
         Plot("Can I trust an answer?", digit_measures("precision"),
              lambda f: f"lowest precision: answer {f['lowest']}, {f['value']:.0%}"),
         Plot("Is each digit found?", digit_measures("recall"),
              lambda f: f"lowest recall: digit {f['lowest']}, {f['value']:.0%}"),
         Plot("The most frequent mistake", mixed_up,
              lambda f: f"a real {f['real']}, but the answer was {f['answer']}")),
        lambda f: ((f"{f[0]['score']:.0%}", "right, naive Bayes"),
                   (f"{f[0]['times']} times", f"a {f[0]['real']} was read as {f[0]['answer']}"),
                   (f"{f[2]['value']:.0%}", f"of the digit {f[2]['lowest']} were found")),
        ("The truth in the table is right.",),
        ("Look at the largest wrong cell first.", "Divide by the row for recall.",
         "classification_report prints it all."),
        ("Accuracy looks fine while one group fails.", "Look at the examples, not only at the counts."),
        DIGITS, "auto_examples/model_selection/plot_confusion_matrix.html",
    ),
    "roc-and-threshold": Topic(
        "ROC Curve and Threshold",
        "A model gives a chance. You decide from which chance on you act.",
        "Real case: should I take an umbrella tomorrow?",
        ("Curve", r"$\mathrm{TPR}=\frac{TP}{TP+FN}\qquad\mathrm{FPR}=\frac{FP}{FP+TN}$"),
        (Plot("Each threshold is one point", roc_points),
         Plot("Two groups overlap", chance_groups, lambda f: "all days of 2015, guessed the day before"),
         Plot("Precision and recall", precision_recall, lambda f: f"average precision {f['average']:.2f}"),
         Plot("The cheapest threshold", mistake_cost,
              lambda f: f"{f['best']:.2f}, if wet is {WET} times worse")),
        lambda f: ((f"{f[0]['area']:.2f}", "area under the curve, 1 is perfect"),
                   (f"{f[0]['half']:.0%}", "of the rain found with threshold 0.5"),
                   (f"{f[0]['low']:.0%}", f"with 0.2, but {f[0]['low_alarm']:.0%} false alarms")),
        ("You know which mistake is worse.",),
        ("Choose the threshold by the cost.", "TunedThresholdClassifierCV does it for you.",
         "Rare cases: look at precision and recall."),
        ("0.5 is only a habit.", "A new climate needs a new threshold."),
        real.WEATHER, "auto_examples/model_selection/plot_cost_sensitive_learning.html",
    ),
}  # fmt: skip
